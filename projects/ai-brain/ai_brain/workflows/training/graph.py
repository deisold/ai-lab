"""Build the source-independent chunk, embed, and persist Training workflow.

Graph nodes delegate external operations to provider and storage ports. Training
does not call the chat model or add learned text to conversation history.
"""


# LangGraph ships inline annotations but no py.typed marker for this namespace.
from langgraph.graph import END, START  # pyright: ignore[reportMissingTypeStubs]
from langgraph.graph.state import CompiledStateGraph, StateGraph  # pyright: ignore[reportMissingTypeStubs]

from ...ports.embedding_provider import EmbeddingProvider
from ...ports.knowledge_repository_protocol import KnowledgeRepositoryProtocol
from .models.chunk_update import ChunkUpdate
from .models.training_input import TrainingInput
from .models.training_output import TrainingOutput
from .models.training_state import TrainingState
from .models.vector_update import VectorUpdate


TrainingGraph = CompiledStateGraph[TrainingState, None, TrainingInput, TrainingOutput]


def chunk_text(text: str, size: int, overlap: int) -> list[str]:
    """Create bounded character windows with overlap, preserving document order."""
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError("Chunk size must be positive and overlap smaller than size")
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not normalized:
        raise ValueError("Knowledge text must not be blank")
    chunks: list[str] = []
    for start in range(0, len(normalized), size - overlap):
        chunk = normalized[start:start + size].strip()
        if chunk:
            chunks.append(chunk)
        if start + size >= len(normalized):
            break
    return chunks


def build_training_graph(
    embeddings: EmbeddingProvider,
    store: KnowledgeRepositoryProtocol,
    chunk_size: int,
    chunk_overlap: int,
) -> TrainingGraph:
    def chunk(state: TrainingState) -> ChunkUpdate:
        return {"chunks": chunk_text(state["knowledge"].text, chunk_size, chunk_overlap)}

    def embed(state: TrainingState) -> VectorUpdate:
        if "chunks" not in state:
            raise ValueError("Training requires document chunks before embedding")
        return {"vectors": embeddings.embed_documents(state["chunks"])}

    def persist(state: TrainingState) -> TrainingOutput:
        if "chunks" not in state or "vectors" not in state:
            raise ValueError("Training requires chunks and vectors before storage")
        return {"response": store.save(state["knowledge"], state["chunks"], state["vectors"])}

    graph = StateGraph[TrainingState, None, TrainingInput, TrainingOutput](
        TrainingState, input_schema=TrainingInput, output_schema=TrainingOutput,
    )
    # Upstream optional cache/error-handler generics are incomplete; node types are checked.
    graph.add_node("chunk", chunk)  # pyright: ignore[reportUnknownMemberType]
    # Upstream optional cache/error-handler generics are incomplete; node types are checked.
    graph.add_node("embed", embed)  # pyright: ignore[reportUnknownMemberType]
    # Upstream optional cache/error-handler generics are incomplete; node types are checked.
    graph.add_node("persist", persist)  # pyright: ignore[reportUnknownMemberType]
    graph.add_edge(START, "chunk")
    graph.add_edge("chunk", "embed")
    graph.add_edge("embed", "persist")
    graph.add_edge("persist", END)
    # Upstream optional cache/checkpointer generics are incomplete.
    return graph.compile()  # pyright: ignore[reportUnknownMemberType]
