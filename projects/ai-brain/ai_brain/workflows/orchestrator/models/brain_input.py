"""Define the input to the conversation orchestrator."""

from typing import TypedDict


class BrainInput(TypedDict):
    user_input: str
