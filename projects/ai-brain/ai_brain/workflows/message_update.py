"""Define the message-channel update returned by conversation nodes."""

from typing import TypedDict

from langchain_core.messages import AnyMessage


class MessageUpdate(TypedDict):
    """Partial update: untouched state channels are merged by LangGraph."""

    messages: list[AnyMessage]
