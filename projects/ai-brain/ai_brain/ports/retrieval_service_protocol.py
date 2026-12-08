"""Define the knowledge search operation exposed to the Conversation Agent."""

from typing import Protocol

from ..models.knowledge_search_request import KnowledgeSearchRequest
from ..models.retrieved_passage import RetrievedPassage


class RetrievalServiceProtocol(Protocol):
    def search(self, request: KnowledgeSearchRequest) -> list[RetrievedPassage]: ...
