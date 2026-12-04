"""Build the Conversation Agent graph around the model-provider interface.

Prepend Markdown instructions to conversation history, call the model and
return a checked assistant message. The parent graph owns conversation memory."""

from langchain_core.messages import SystemMessage
# LangGraph ships inline annotations but no py.typed marker for this namespace.
from langgraph.graph import END, START, MessagesState  # pyright: ignore[reportMissingTypeStubs]
from langgraph.graph.state import CompiledStateGraph, StateGraph  # pyright: ignore[reportMissingTypeStubs]
from ..ports.llm_provider import LLMProvider
from .message_update import MessageUpdate
from .state import final_answer

ConversationGraph = CompiledStateGraph[MessagesState, None, MessagesState, MessagesState]


def build_conversation_graph(provider: LLMProvider, instructions: str) -> ConversationGraph:
    def respond(state: MessagesState) -> MessageUpdate:
        answer = provider.reply([SystemMessage(content=instructions), *state["messages"]])
        return {"messages": [final_answer([answer])]}

    graph = StateGraph[MessagesState, None, MessagesState, MessagesState](MessagesState)
    # Upstream optional cache/error-handler generics are incomplete; node types are checked.
    graph.add_node("respond", respond)  # pyright: ignore[reportUnknownMemberType]
    graph.add_edge(START, "respond")
    graph.add_edge("respond", END)
    # Upstream optional cache/checkpointer generics are incomplete.
    return graph.compile(checkpointer=False)  # pyright: ignore[reportUnknownMemberType]
