"""Assemble the application dependencies at startup (the composition root).

Build the LM Studio provider, orchestrator and skill registry, then inject the
graph into BrainService. Return the assembled components for the CLI to use."""

from dataclasses import dataclass
from pathlib import Path
from .ports import BrainServiceProtocol, LLMProvider
from .config import load_settings
from .integrations.lm_studio import LMStudioProvider
from .repositories.skills import SkillRegistry
from .services.brain import BrainService
from .system_prompt import load_conversation_instructions
from .workflows.orchestrator import build_orchestrator


@dataclass(frozen=True)
class Application:
    service: BrainServiceProtocol
    provider: LLMProvider
    skills: SkillRegistry


def create_application() -> Application:
    provider = LMStudioProvider(load_settings())
    graph = build_orchestrator(provider, load_conversation_instructions())
    service = BrainService(graph)
    registry = SkillRegistry(Path(__file__).resolve().parent / "skills")
    return Application(service=service, provider=provider, skills=registry)
