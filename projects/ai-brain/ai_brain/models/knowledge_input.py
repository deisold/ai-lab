"""Validate source-independent text and metadata for ingestion."""

from pydantic import Field, JsonValue, field_validator

from .contract import Contract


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
