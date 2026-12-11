"""Define the persistence operations for indexed knowledge."""

from collections.abc import Sequence
from typing import Protocol

from ..models.deletion_response import DeletionResponse
from ..models.ingestion_response import IngestionResponse
from ..models.knowledge_input import KnowledgeInput


class KnowledgeRepositoryProtocol(Protocol):
    def save(
        self, knowledge: KnowledgeInput, chunks: Sequence[str], vectors: Sequence[list[float]],
    ) -> IngestionResponse: ...

    def delete(self, document_id: str) -> DeletionResponse: ...
    def list_documents(self) -> dict[str, str]: ...
