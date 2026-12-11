"""Coordinate document versions in SQLite with their indexed vectors in Qdrant."""

from collections.abc import Sequence
import json
from uuid import NAMESPACE_URL, UUID, uuid5

from ..errors.knowledge_storage_error import KnowledgeStorageError
from ..integrations.qdrant_vector_store import QdrantVectorStore
from ..models.deletion_response import DeletionResponse
from ..models.ingestion_response import IngestionResponse
from ..models.knowledge_input import KnowledgeInput
from ..persistence.models.index_status import IndexStatus
from ..ports.knowledge_repository_protocol import KnowledgeRepositoryProtocol
from .document_repository import DocumentRepository
from .version_ref import VersionRef


class KnowledgeRepository(KnowledgeRepositoryProtocol):
    def __init__(self, documents: DocumentRepository, vectors: QdrantVectorStore) -> None:
        self._documents = documents
        self._vectors = vectors

    def save(
        self, knowledge: KnowledgeInput, chunks: Sequence[str], vectors: Sequence[list[float]],
    ) -> IngestionResponse:
        self._vectors.validate(chunks, vectors)
        identity = json.dumps([
            knowledge.project_context, knowledge.source_type, knowledge.source_identifier,
        ])
        document_id = str(uuid5(NAMESPACE_URL, identity))

        with self._documents.write_operation():
            version = self._documents.stage_version(
                document_id, knowledge, chunks, self._vectors.collection,
                self._vectors.embedding_model, self._vectors.dimensions,
            )
            try:
                self._vectors.write(document_id, version.number, knowledge, chunks, vectors)
            except KnowledgeStorageError:
                self._documents.set_status(version, IndexStatus.FAILED)
                raise

            self._documents.set_status(version, IndexStatus.READY)
            cleanup_pending = self._retire_previous_versions(version)

        message = f"Stored {len(chunks)} chunks. Document: {document_id}, version {version.number}."
        if cleanup_pending:
            message += " Previous vector cleanup is pending; repeat ingestion with the same source to retry."
        return IngestionResponse(
            status="stored",
            persisted=True,
            document_id=document_id,
            source_identifier=knowledge.source_identifier,
            version=version.number,
            chunk_count=len(chunks),
            message=message,
        )

    def _retire_previous_versions(self, current: VersionRef) -> bool:
        try:
            previous_versions = self._documents.versions_to_retire(current)
        except KnowledgeStorageError:
            return True

        cleanup_pending = False
        for previous in previous_versions:
            try:
                self._vectors.delete(previous.collection, previous.document_id, previous.number)
                self._documents.set_status(previous, IndexStatus.SUPERSEDED)
            except KnowledgeStorageError:
                cleanup_pending = True
        return cleanup_pending

    def list_documents(self) -> dict[str, str]:
        return self._documents.list_documents()

    def delete(self, document_id: str) -> DeletionResponse:
        document_id = str(UUID(document_id))
        with self._documents.write_operation():
            versions = self._documents.begin_deletion(document_id)
            if not versions:
                return DeletionResponse(document_id=document_id, deleted=False, message="Document not found.")

            try:
                for version in versions:
                    self._vectors.delete(version.collection, document_id, version.number)
                self._documents.delete_versions(versions)
            except KnowledgeStorageError as exc:
                raise KnowledgeStorageError(
                    f"Deletion incomplete. {exc} Retry /forget with the same document ID."
                ) from exc

        return DeletionResponse(
            document_id=document_id,
            deleted=True,
            message=f"Deleted document {document_id}, all versions and indexed chunks.",
        )
