"""Report a document embedding failure."""


class EmbeddingError(RuntimeError):
    """Embedding generation failed; the caller receives no partial result."""
