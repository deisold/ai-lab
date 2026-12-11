"""Define the application operations available to clients."""

from typing import Protocol

from ..models.chat_request import ChatRequest
from ..models.chat_response import ChatResponse
from ..models.deletion_response import DeletionResponse
from ..models.ingestion_response import IngestionResponse
from ..models.knowledge_input import KnowledgeInput


class BrainServiceProtocol(Protocol):
    def chat(self, request: ChatRequest) -> ChatResponse: ...
    def ingest(self, knowledge: KnowledgeInput) -> IngestionResponse: ...

    def delete_knowledge(self, document_id: str) -> DeletionResponse: ...
    def list_documents(self) -> dict[str, str]: ...
