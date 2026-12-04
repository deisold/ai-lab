"""Report the result of a knowledge ingestion request."""

from typing import Literal

from pydantic import Field

from .contract import Contract


class IngestionResponse(Contract):
    status: Literal["not_implemented", "stored"] = "not_implemented"
    persisted: bool = False
    document_id: str | None = None
    source_identifier: str | None = None
    version: int = Field(default=0, ge=0)
    chunk_count: int = Field(default=0, ge=0)
    message: str = "Input validated, but training is not configured; this text was not saved."
