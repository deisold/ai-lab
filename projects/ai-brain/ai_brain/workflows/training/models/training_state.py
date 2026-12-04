"""Track intermediate chunks, vectors, and results during training."""

from typing import NotRequired

from ....models.ingestion_response import IngestionResponse
from .training_input import TrainingInput


class TrainingState(TrainingInput):
    chunks: NotRequired[list[str]]
    vectors: NotRequired[list[list[float]]]
    response: NotRequired[IngestionResponse]
