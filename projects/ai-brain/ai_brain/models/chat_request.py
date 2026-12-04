"""Validate a message for an identified conversation."""

from pydantic import Field, field_validator

from .contract import Contract


class ChatRequest(Contract):
    conversation_id: str = Field(min_length=1)
    message: str = Field(min_length=1)

    @field_validator("conversation_id", "message")
    @classmethod
    def nonblank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Must not be blank")
        return value
