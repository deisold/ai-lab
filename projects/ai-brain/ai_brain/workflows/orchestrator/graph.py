"""Build the parent graph that coordinates conversation turns.

Pass history and new input to the separate Conversation Agent, then append
only completed turns. In-memory checkpoints isolate conversations by thread ID."""

from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
# LangGraph ships inline annotations but no py.typed marker for this namespace.
from langgraph.graph import END, START, MessagesState  # pyright: ignore[reportMissingTypeStubs]
from langgraph.graph.state import CompiledStateGraph, StateGraph  # pyright: ignore[reportMissingTypeStubs]
from ...ports.llm_provider import LLMProvider
from ...ports.retrieval_service_protocol import RetrievalServiceProtocol
from ..conversation import build_conversation_graph
from .models.brain_input import BrainInput
from .models.brain_state import BrainState
from ..message_update import MessageUpdate
from ..state import final_answer

BrainGraph = CompiledStateGraph[BrainState, None, BrainInput, MessagesState]


def build_orchestrator(
    provider: LLMProvider, instructions: str, retrieval: RetrievalServiceProtocol | None = None,
) -> BrainGraph:
    conversation = build_conversation_graph(
        provider=provider, instructions=instructions, retrieval=retrieval,
    )

    def converse(state: BrainState) -> MessageUpdate:
        user = HumanMessage(content=state["user_input"])
        graph_input: MessagesState = {"messages": [*state["messages"], user]}
        # The unused upstream Command overload has an unspecified generic.
        result = conversation.invoke(graph_input, version="v2")  # pyright: ignore[reportUnknownMemberType]
        answer = final_answer(result.value["messages"])
        # Commit the complete turn together only after the model succeeds.
        return {"messages": [user, answer]}

    graph = StateGraph[BrainState, None, BrainInput, MessagesState](
        BrainState, input_schema=BrainInput, output_schema=MessagesState,
    )
    # Upstream optional cache/error-handler generics are incomplete; node types are checked.
    graph.add_node("conversation", converse)  # pyright: ignore[reportUnknownMemberType]
    graph.add_edge(START, "conversation")
    graph.add_edge("conversation", END)
    # Upstream optional cache/checkpointer generics are incomplete.
    return graph.compile(checkpointer=InMemorySaver())  # pyright: ignore[reportUnknownMemberType]
