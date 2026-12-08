"""Carry retrieved text and its source reference across application boundaries."""

from pydantic import BaseModel, ConfigDict, Field


class RetrievedPassage(BaseModel):
    model_config = ConfigDict(strict=True)

    document_id: str = Field(min_length=1)
    source_identifier: str = Field(min_length=1)
    version: int = Field(ge=1)
    chunk_index: int = Field(ge=0)
    text: str = Field(min_length=1)
