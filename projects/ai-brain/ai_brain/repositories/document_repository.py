"""Manage document versions in SQLite and return references for vector storage."""

from collections.abc import Sequence
from contextlib import AbstractContextManager
from datetime import datetime, timezone
from hashlib import sha256
import json

from sqlalchemy import func, select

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
