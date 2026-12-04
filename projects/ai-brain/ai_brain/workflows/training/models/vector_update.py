"""Define the state update from the embedding node."""

from typing import TypedDict


class VectorUpdate(TypedDict):
    vectors: list[list[float]]
