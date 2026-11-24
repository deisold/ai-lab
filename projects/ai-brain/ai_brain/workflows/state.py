"""Define typed graph inputs, shared state and partial message updates.

Keep internal graph contracts separate from Pydantic application models and
check that graph output ends with a usable assistant response."""

from collections.abc import Sequence
from typing import TypedDict
from langchain_core.messages import AIMessage, AnyMessage
# LangGraph ships inline annotations but no py.typed marker for this namespace.
from langgraph.graph import MessagesState  # pyright: ignore[reportMissingTypeStubs]


class BrainInput(TypedDict):
    user_input: str


class BrainState(MessagesState):
    user_input: str


class MessageUpdate(TypedDict):
    """Partial update: untouched state channels are merged by LangGraph."""

    messages: list[AnyMessage]


def final_answer(messages: Sequence[AnyMessage]) -> AIMessage:
    """Check the graph boundary before consuming its final message."""
    if not messages or not isinstance(messages[-1], AIMessage):
        raise ValueError("Conversation must finish with an assistant message")
    answer = messages[-1]
    if not answer.text.strip() or answer.tool_calls:
        raise ValueError("Expected a nonempty conversational answer without tool calls")
    return answer
