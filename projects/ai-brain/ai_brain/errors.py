"""Define provider-independent failures that application callers can handle.

Adapters translate transport and response failures into these exceptions without
including server response bodies or credentials in their public messages.
"""


class EmbeddingError(RuntimeError):
    """Embedding generation failed; the caller receives no partial result."""


class EmbeddingResponseError(EmbeddingError):
    """The provider response cannot safely be associated with the input chunks."""
