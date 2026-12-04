"""Adapt the model-provider interface to LM Studio chat completions.

Construct ChatOpenAI with the configured endpoint and credentials, and return
assistant messages to workflows. Keep terminal interaction outside this adapter."""

from collections.abc import Sequence
from langchain_core.messages import AIMessage, BaseMessage
from langchain_openai import ChatOpenAI
from ...config.settings import Settings


class LMStudioProvider:
    def __init__(self, settings: Settings) -> None:
        self._client = ChatOpenAI(
            model=settings.model, base_url=settings.base_url,
            api_key=settings.api_key, timeout=settings.timeout,
            max_retries=0, temperature=0.2,
        )

    def reply(self, messages: Sequence[BaseMessage]) -> AIMessage:
        return self._client.invoke(list(messages))
