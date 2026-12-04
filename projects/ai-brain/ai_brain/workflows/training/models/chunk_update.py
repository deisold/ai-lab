"""Define the state update from the chunking node."""

from typing import TypedDict


class ChunkUpdate(TypedDict):
    chunks: list[str]
