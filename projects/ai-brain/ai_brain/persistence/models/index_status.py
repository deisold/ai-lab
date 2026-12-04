"""Define the stored indexing states for a document version."""

from enum import StrEnum


class IndexStatus(StrEnum):
    INDEXING = "indexing"
    READY = "ready"
    FAILED = "failed"
    SUPERSEDED = "superseded"
    DELETING = "deleting"
