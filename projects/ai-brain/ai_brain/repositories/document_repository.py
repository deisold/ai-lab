"""Manage document versions in SQLite and return references for vector storage."""

from collections.abc import Sequence
from contextlib import AbstractContextManager
from datetime import datetime, timezone
from hashlib import sha256
import json

from sqlalchemy import and_, func, select

from ..models.knowledge_input import KnowledgeInput
from ..persistence.sqlite_database import SQLiteDatabase
from ..persistence.models.document_version import DocumentVersion
from ..persistence.models.index_status import IndexStatus
from .version_ref import VersionRef


class DocumentRepository:
    def __init__(self, database: SQLiteDatabase) -> None:
        self._database = database

    def write_operation(self) -> AbstractContextManager[None]:
        return self._database.write_operation()

    def list_documents(self) -> dict[str, str]:
        """Return each stored document ID and the source of its latest version."""
        latest = (
            select(DocumentVersion.document_id, func.max(DocumentVersion.version).label("version"))
            .group_by(DocumentVersion.document_id)
            .subquery()
        )
        statement = (
            select(DocumentVersion.document_id, DocumentVersion.knowledge_json)
            .join(latest, and_(
                DocumentVersion.document_id == latest.c.document_id,
                DocumentVersion.version == latest.c.version,
            ))
            .order_by(DocumentVersion.document_id)
        )
        with self._database.write_operation(), self._database.transaction() as session:
            return {
                document_id: KnowledgeInput.model_validate_json(knowledge_json).source_identifier
                for document_id, knowledge_json in session.execute(statement)
            }

    def latest_ready_versions(self, collection: str) -> dict[str, int]:
        """Find the latest ready version of each source, then restrict by collection."""
        latest = (
            select(DocumentVersion.document_id, func.max(DocumentVersion.version).label("version"))
            .where(DocumentVersion.status == IndexStatus.READY)
            .group_by(DocumentVersion.document_id)
            .subquery()
        )
        statement = (
            select(DocumentVersion.document_id, DocumentVersion.version)
            .join(latest, and_(
                DocumentVersion.document_id == latest.c.document_id,
                DocumentVersion.version == latest.c.version,
            ))
            .where(DocumentVersion.collection == collection)
        )
        with self._database.write_operation(), self._database.transaction() as session:
            return {document_id: version for document_id, version in session.execute(statement)}

    def stage_version(
        self,
        document_id: str,
        knowledge: KnowledgeInput,
        chunks: Sequence[str],
        collection: str,
        embedding_model: str,
        dimensions: int,
    ) -> VersionRef:
        with self._database.transaction() as session:
            latest = session.scalar(
                select(func.max(DocumentVersion.version))
                .where(DocumentVersion.document_id == document_id)
            )
            version = (latest or 0) + 1
            session.add(DocumentVersion(
                document_id=document_id,
                version=version,
                status=IndexStatus.INDEXING,
                knowledge_json=knowledge.model_dump_json(),
                chunks_json=json.dumps(list(chunks)),
                content_hash=sha256(knowledge.text.encode()).hexdigest(),
                embedding_model=embedding_model,
                dimensions=dimensions,
                collection=collection,
                created_at=datetime.now(timezone.utc).isoformat(),
            ))
        return VersionRef(document_id, version, collection)

    def set_status(self, version: VersionRef, status: IndexStatus) -> None:
        with self._database.transaction() as session:
            row = session.get_one(DocumentVersion, (version.document_id, version.number))
            row.status = status

    def versions_to_retire(self, current: VersionRef) -> list[VersionRef]:
        with self._database.transaction() as session:
            rows = session.scalars(
                select(DocumentVersion).where(
                    DocumentVersion.document_id == current.document_id,
                    DocumentVersion.version < current.number,
                    DocumentVersion.status != IndexStatus.SUPERSEDED,
                )
            )
            return [VersionRef(row.document_id, row.version, row.collection) for row in rows]

    def begin_deletion(self, document_id: str) -> list[VersionRef]:
        with self._database.transaction() as session:
            rows = list(session.scalars(
                select(DocumentVersion).where(DocumentVersion.document_id == document_id)
            ))
            for row in rows:
                row.status = IndexStatus.DELETING
            return [VersionRef(row.document_id, row.version, row.collection) for row in rows]

    def delete_versions(self, versions: Sequence[VersionRef]) -> None:
        with self._database.transaction() as session:
            for version in versions:
                row = session.get_one(DocumentVersion, (version.document_id, version.number))
                session.delete(row)
