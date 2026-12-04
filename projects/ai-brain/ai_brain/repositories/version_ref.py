"""Identify a stored document version and its vector collection."""

from dataclasses import dataclass


@dataclass(frozen=True)
class VersionRef:
    document_id: str
    number: int
    collection: str
