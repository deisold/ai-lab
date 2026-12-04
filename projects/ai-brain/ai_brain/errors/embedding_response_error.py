"""Report an invalid response from an embedding provider."""

from .embedding_error import EmbeddingError


class EmbeddingResponseError(EmbeddingError):
    """The provider response cannot safely be associated with the input chunks."""
