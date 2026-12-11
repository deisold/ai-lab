"""Expose application operations through the concrete BrainService.

Invoke the injected orchestrator with a conversation ID and turn its output
into a chat response. Delegate ingestion to the optional Training workflow and
knowledge deletion to its storage port, without handling storage I/O directly."""

from threading import Lock
from ..models.chat_request import ChatRequest
from ..models.chat_response import ChatResponse
from ..models.deletion_response import DeletionResponse
from ..models.ingestion_response import IngestionResponse
from ..models.knowledge_input import KnowledgeInput
from ..ports.knowledge_repository_protocol import KnowledgeRepositoryProtocol
from ..workflows.orchestrator.graph import BrainGraph
from ..workflows.orchestrator.models.brain_input import BrainInput
from ..workflows.state import final_answer
from ..workflows.training.graph import TrainingGraph
from ..workflows.training.models.training_input import TrainingInput


class BrainService:
    def __init__(
        self, graph: BrainGraph, *, training: TrainingGraph | None = None,
        knowledge_store: KnowledgeRepositoryProtocol | None = None,
    ) -> None:
        if (training is None) != (knowledge_store is None):
            raise ValueError("Training and its knowledge store must be configured together")
        self._graph = graph
        self._training = training
        self._knowledge_store = knowledge_store
        self._lock = Lock()

    def chat(self, request: ChatRequest) -> ChatResponse:
        # Serial execution protects checkpoint updates, including same-thread callers.
        with self._lock:
            graph_input: BrainInput = {"user_input": request.message}
            # The unused upstream Command overload has an unspecified generic.
            result = self._graph.invoke(  # pyright: ignore[reportUnknownMemberType]
                graph_input,
                config={"configurable": {"thread_id": request.conversation_id}},
                version="v2",
            )
            reply = final_answer(result.value["messages"])
            return ChatResponse(
                conversation_id=request.conversation_id,
                answer=reply.text,
            )

    def ingest(self, knowledge: KnowledgeInput) -> IngestionResponse:
        if self._training is None:
            return IngestionResponse()
        with self._lock:
            graph_input: TrainingInput = {"knowledge": knowledge}
            # The unused upstream Command overload has an unspecified generic.
            result = self._training.invoke(  # pyright: ignore[reportUnknownMemberType]
                graph_input, version="v2",
            )
            return result.value["response"]

    def delete_knowledge(self, document_id: str) -> DeletionResponse:
        if self._knowledge_store is None:
            raise ValueError("Knowledge storage is not configured")
        with self._lock:
            return self._knowledge_store.delete(document_id)

    def list_documents(self) -> dict[str, str]:
        if self._knowledge_store is None:
            raise ValueError("Knowledge storage is not configured")
        with self._lock:
            return self._knowledge_store.list_documents()
