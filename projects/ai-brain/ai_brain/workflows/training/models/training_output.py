"""Define the persisted result returned by the Training workflow."""

from typing import TypedDict

from ....models.ingestion_response import IngestionResponse


class TrainingOutput(TypedDict):
    response: IngestionResponse
