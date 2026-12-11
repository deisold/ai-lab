"""Represent the dependencies assembled for the CLI."""

from dataclasses import dataclass
from collections.abc import Callable

from .ports.brain_service_protocol import BrainServiceProtocol
from .ports.embedding_provider import EmbeddingProvider
from .ports.llm_provider import LLMProvider
from .repositories.skill_registry import SkillRegistry


@dataclass(frozen=True)
class Application:
    service: BrainServiceProtocol
    provider: LLMProvider
    skills: SkillRegistry
    embeddings: EmbeddingProvider
    qdrant_version: Callable[[], str]
