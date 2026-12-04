"""Validate a single embedding vector and its response index."""

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat


class EmbeddingItem(BaseModel):
    model_config = ConfigDict(strict=True)

    index: int = Field(ge=0)
    embedding: list[FiniteFloat] = Field(min_length=1)
