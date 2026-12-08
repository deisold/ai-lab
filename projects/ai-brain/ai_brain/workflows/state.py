"""Check graph output before returning a conversation answer."""

from collections.abc import Sequence
from langchain_core.messages import AIMessage, AnyMessage


def final_answer(messages: Sequence[AnyMessage]) -> AIMessage:
    """Check the graph boundary before consuming its final message."""
    if not messages or not isinstance(messages[-1], AIMessage):
        raise ValueError("Conversation must finish with an assistant message")
    answer = messages[-1]
    if not answer.text.strip() or answer.tool_calls or answer.invalid_tool_calls:
        raise ValueError("Expected a nonempty conversational answer without tool calls")
    return answer
