"""Report the result of a knowledge deletion request."""

from .contract import Contract


class DeletionResponse(Contract):
    document_id: str
    deleted: bool
    message: str
