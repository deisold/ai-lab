"""Assemble the application dependencies at startup (the composition root).

Build the chat and embedding providers, orchestrator and skill registry. Inject
the conversation and Training graphs into BrainService. Storage connects lazily
when knowledge is ingested, searched, or deleted."""

from pathlib import Path

from .application import Application
from .config.embedding_settings import load_embedding_settings
from .config.knowledge_settings import load_knowledge_settings
from .config.settings import Settings, load_settings
from .integrations.lm_studio.lm_studio_provider import LMStudioProvider
from .integrations.lm_studio.lm_studio_embedding_provider import LMStudioEmbeddingProvider
from .integrations.skill_aware_conversation_provider import SkillAwareConversationProvider
from .integrations.qdrant_vector_store import QdrantVectorStore
from .persistence.sqlite_database import SQLiteDatabase
from .ports.brain_service_protocol import BrainServiceProtocol
from .ports.embedding_provider import EmbeddingProvider
from .ports.knowledge_repository_protocol import KnowledgeRepositoryProtocol
from .ports.llm_provider import LLMProvider
from .ports.retrieval_service_protocol import RetrievalServiceProtocol
from .repositories.document_repository import DocumentRepository
from .repositories.knowledge_repository import KnowledgeRepository
from .repositories.skill_registry import SkillRegistry
from .services.brain_service import BrainService
from .services.retrieval_service import RetrievalService
from .system_prompt import load_conversation_instructions
from .workflows.orchestrator.graph import build_orchestrator
from .workflows.training.graph import build_training_graph


def create_application(settings: Settings | None = None) -> Application:
    provider: LLMProvider = LMStudioProvider(settings=settings if settings is not None else load_settings())
    registry = SkillRegistry(root=Path(__file__).resolve().parent / "skills")
    conversation_provider: LLMProvider = SkillAwareConversationProvider(
        provider=provider,
        skills=registry,
    )
    embedding_settings = load_embedding_settings()
    embeddings: EmbeddingProvider = LMStudioEmbeddingProvider(settings=embedding_settings)
    knowledge_settings = load_knowledge_settings()
    database = SQLiteDatabase(path=knowledge_settings.sqlite_path)
    documents = DocumentRepository(database=database)
    vectors = QdrantVectorStore(settings=knowledge_settings, embeddings=embedding_settings)
    store: KnowledgeRepositoryProtocol = KnowledgeRepository(
        documents=documents,
        vectors=vectors,
    )
    retrieval: RetrievalServiceProtocol = RetrievalService(
        embeddings=embeddings,
        documents=documents,
        vectors=vectors,
    )
    graph = build_orchestrator(
        provider=conversation_provider,
        instructions=load_conversation_instructions(),
        retrieval=retrieval,
    )
    training = build_training_graph(
        embeddings=embeddings,
        store=store,
        chunk_size=knowledge_settings.chunk_size,
        chunk_overlap=knowledge_settings.chunk_overlap,
    )
    service: BrainServiceProtocol = BrainService(
        graph=graph,
        training=training,
        knowledge_store=store,
    )
    return Application(
        service=service, provider=provider, skills=registry, embeddings=embeddings,
        qdrant_version=vectors.server_version,
    )
