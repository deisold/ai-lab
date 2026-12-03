"""Define the interfaces used at application and model-provider boundaries.

Python protocols describe the chat/ingestion service and model provider so
clients and workflows depend on contracts rather than concrete implementations."""

from collections.abc import Sequence
from typing import Protocol
from langchain_core.messages import AIMessage, BaseMessage
from .models.contracts import ChatRequest, ChatResponse, KnowledgeInput, IngestionResponse


class LLMProvider(Protocol):
    def reply(self, messages: Sequence[BaseMessage]) -> AIMessage: ...


class EmbeddingProvider(Protocol):
    @property
    def model_id(self) -> str: ...

    @property
    def dimensions(self) -> int: ...

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...


class BrainServiceProtocol(Protocol):
    def chat(self, request: ChatRequest) -> ChatResponse: ...
    def ingest(self, knowledge: KnowledgeInput) -> IngestionResponse: ...
