"""Expose application operations through the concrete BrainService.

Invoke the injected orchestrator with a conversation ID and turn its output
into a chat response. Ingestion remains an explicit Step 2 placeholder."""

from threading import Lock
from ..models.contracts import ChatRequest, ChatResponse, IngestionResponse, KnowledgeInput
from ..workflows.orchestrator import BrainGraph
from ..workflows.state import BrainInput, final_answer


class BrainService:
    def __init__(self, graph: BrainGraph) -> None:
        self._graph = graph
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
            return ChatResponse(
                conversation_id=request.conversation_id,
                answer=final_answer(result.value["messages"]).text,
            )

    def ingest(self, knowledge: KnowledgeInput) -> IngestionResponse:
        # No training workflow or persistence exists in the foundation.
        return IngestionResponse()
