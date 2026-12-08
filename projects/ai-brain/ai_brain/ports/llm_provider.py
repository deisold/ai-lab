"""Define the interface for generating conversation replies."""

from collections.abc import Sequence
from typing import Protocol

from langchain_core.messages import AIMessage, BaseMessage


class LLMProvider(Protocol):
    def reply(
        self, messages: Sequence[BaseMessage], *, allow_knowledge_search: bool = False,
    ) -> AIMessage: ...
