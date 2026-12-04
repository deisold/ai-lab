"""Represent the answer to a conversation turn."""

from pydantic import Field

from .contract import Contract


class ChatResponse(Contract):
    conversation_id: str
    answer: str = Field(min_length=1)
