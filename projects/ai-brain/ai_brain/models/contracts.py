"""Define validated application requests and responses using Pydantic.

Cover chat and source-independent knowledge input, including JSON metadata.
The ingestion response explicitly reports that Step 1 does not store knowledge."""

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, JsonValue, field_validator


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ChatRequest(Contract):
    conversation_id: str = Field(min_length=1)
    message: str = Field(min_length=1)

    @field_validator("conversation_id", "message")
    @classmethod
    def nonblank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Must not be blank")
        return value


class ChatResponse(Contract):
    conversation_id: str
    answer: str = Field(min_length=1)


class KnowledgeInput(Contract):
    text: str = Field(min_length=1)
    source_type: str = Field(min_length=1)
    source_identifier: str = Field(min_length=1)
    metadata: dict[str, JsonValue] = Field(default_factory=dict)
    project_context: str | None = None

    @field_validator("text", "source_type", "source_identifier")
    @classmethod
    def nonblank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Must not be blank")
        return value


class IngestionResponse(Contract):
    status: Literal["not_implemented"] = "not_implemented"
    persisted: Literal[False] = False
    message: str = "Input validated. Training and knowledge storage arrive in Step 2; this text was not saved."
