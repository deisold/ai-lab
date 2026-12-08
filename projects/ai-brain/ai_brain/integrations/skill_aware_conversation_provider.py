"""Enrich conversation model calls with the current local skill inventory.

Keep registry I/O at the integration boundary and refresh names on every call
without storing capability context in conversation checkpoints.
"""

from collections.abc import Sequence

from langchain_core.messages import AIMessage, BaseMessage, SystemMessage

from ..ports.llm_provider import LLMProvider
from ..repositories.skill_registry import SkillRegistry


class SkillAwareConversationProvider:
    def __init__(self, provider: LLMProvider, skills: SkillRegistry) -> None:
        self._provider = provider
        self._skills = skills

    def reply(
        self, messages: Sequence[BaseMessage], *, allow_knowledge_search: bool = False,
    ) -> AIMessage:
        names = self._skills.discover()
        inventory = ", ".join(names) if names else "No skills installed."
        context = SystemMessage(content="Current installed Markdown skills: " + inventory)
        # Keep all system context before conversation history; never load skill bodies.
        return self._provider.reply([context, *messages], allow_knowledge_search=allow_knowledge_search)
