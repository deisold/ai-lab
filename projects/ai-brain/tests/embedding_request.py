"""Decode outgoing embedding requests in HTTP adapter tests."""

from pydantic import BaseModel


class EmbeddingRequest(BaseModel):
    model: str
    input: list[str]
    encoding_format: str
