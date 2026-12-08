"""Adapt the model-provider interface to LM Studio chat completions.

Construct ChatOpenAI with the configured endpoint and credentials, and return
assistant messages to workflows. Keep terminal interaction outside this adapter."""

from collections.abc import Sequence
from langchain_core.messages import AIMessage, BaseMessage
from langchain_openai import ChatOpenAI
from ...config.settings import Settings
from ...models.knowledge_search_request import KnowledgeSearchRequest


class LMStudioProvider:
    def __init__(self, settings: Settings) -> None:
        self._client = ChatOpenAI(
            model=settings.model, base_url=settings.base_url,
            api_key=settings.api_key, timeout=settings.timeout,
            max_retries=0, temperature=0.2,
        )

    def reply(
        self, messages: Sequence[BaseMessage], *, allow_knowledge_search: bool = False,
    ) -> AIMessage:
        if allow_knowledge_search:
            # LangChain's unused tool_choice dict and response_format type parameters are unspecified.
            with_search = self._client.bind_tools([KnowledgeSearchRequest])  # pyright: ignore[reportUnknownMemberType]
            return with_search.invoke(list(messages))
        return self._client.invoke(list(messages))
