"""Provide deterministic conversation replies for offline tests."""

from collections.abc import Sequence

from langchain_core.messages import AIMessage, BaseMessage


class FakeProvider:
    def __init__(self) -> None:
        self.calls: list[list[BaseMessage]] = []
        self.fail = False

    def reply(
        self, messages: Sequence[BaseMessage], *, allow_knowledge_search: bool = False,
    ) -> AIMessage:
        self.calls.append(list(messages))
        if self.fail:
            raise RuntimeError("Offline failure")
        return AIMessage(content="Reply " + str(len(self.calls)))
