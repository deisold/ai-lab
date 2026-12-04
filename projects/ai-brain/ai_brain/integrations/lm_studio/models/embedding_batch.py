"""Validate the embedding items returned for a batch."""

from pydantic import BaseModel, ConfigDict

from .embedding_item import EmbeddingItem


class EmbeddingBatch(BaseModel):
    model_config = ConfigDict(strict=True)

    data: list[EmbeddingItem]
