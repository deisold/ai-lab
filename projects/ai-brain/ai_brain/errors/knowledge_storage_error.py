"""Report a knowledge storage or deletion failure."""


class KnowledgeStorageError(RuntimeError):
    """Knowledge could not be stored or deleted; retry after checking local storage."""
