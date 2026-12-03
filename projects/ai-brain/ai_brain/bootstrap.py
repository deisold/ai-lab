"""Assemble the application dependencies at startup (the composition root).

Build the chat and embedding providers, orchestrator and skill registry. Inject
the graph into BrainService; expose embeddings for the upcoming Training workflow."""

from dataclasses import dataclass
from pathlib import Path
from .ports import BrainServiceProtocol, EmbeddingProvider, LLMProvider
from .config import load_embedding_settings, load_settings
from .integrations.lm_studio import LMStudioProvider
from .integrations.lm_studio_embeddings import LMStudioEmbeddingProvider
from .repositories.skills import SkillRegistry
from .services.brain import BrainService
from .system_prompt import load_conversation_instructions
from .workflows.orchestrator import build_orchestrator


@dataclass(frozen=True)
class Application:
    service: BrainServiceProtocol
    provider: LLMProvider
    skills: SkillRegistry
    embeddings: EmbeddingProvider


def create_application() -> Application:
    provider = LMStudioProvider(load_settings())
    graph = build_orchestrator(provider, load_conversation_instructions())
    service = BrainService(graph)
    registry = SkillRegistry(Path(__file__).resolve().parent / "skills")
    embeddings = LMStudioEmbeddingProvider(load_embedding_settings())
    return Application(service=service, provider=provider, skills=registry, embeddings=embeddings)
