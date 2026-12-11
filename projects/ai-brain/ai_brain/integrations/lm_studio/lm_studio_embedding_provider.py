"""Generate document and query embeddings through LM Studio's embeddings endpoint.

Apply the configured task prefixes, batch requests and validate vector shape and
ordering. This adapter performs no chunking or storage and opens connections
only when embedding is requested; each call closes its client afterward.
"""

from collections.abc import Sequence
from json import JSONDecodeError
from openai import APIConnectionError, APIError, APIStatusError, APITimeoutError, OpenAI
from pydantic import ValidationError
from ...config.embedding_settings import EmbeddingSettings
from ...errors.embedding_error import EmbeddingError
from ...errors.embedding_response_error import EmbeddingResponseError
from .models.embedding_batch import EmbeddingBatch


class LMStudioEmbeddingProvider:
    def __init__(self, settings: EmbeddingSettings) -> None:
        self._settings = settings

    @property
    def model_id(self) -> str:
        return self._settings.model

    @property
    def dimensions(self) -> int:
        return self._settings.dimensions

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        """Return one vector per unprefixed chunk, preserving the caller's order."""
        if isinstance(texts, str):
            raise ValueError("Pass a sequence of document chunks, not a single string")
        return self._embed(texts=list(texts), prefix=self._settings.document_prefix)

    def embed_query(self, query: str) -> list[float]:
        return self._embed(texts=[query], prefix=self._settings.query_prefix)[0]

    def _embed(self, texts: list[str], prefix: str) -> list[list[float]]:
        if any(not text.strip() for text in texts):
            raise ValueError("Embedding inputs must not be blank")
        if not texts:
            return []

        vectors: list[list[float]] = []
        try:
            with OpenAI(
                base_url=self._settings.base_url,
                api_key=self._settings.api_key.get_secret_value(),
                timeout=self._settings.timeout,
                max_retries=0,
            ) as client:
                for start in range(0, len(texts), self._settings.batch_size):
                    batch = texts[start:start + self._settings.batch_size]
                    response = client.embeddings.create(
                        model=self.model_id,
                        input=[prefix + text for text in batch],
                        encoding_format="float",
                    )
                    # SDK responses are typed, but a local compatible server is still
                    # an external boundary: validate its actual data before use.
                    validated = EmbeddingBatch.model_validate(response, from_attributes=True)
                    if len(validated.data) != len(batch) or {
                        item.index for item in validated.data
                    } != set(range(len(batch))):
                        raise EmbeddingResponseError(
                            "Embedding response indices/count do not match the requested chunks"
                        )
                    ordered = sorted(validated.data, key=lambda item: item.index)
                    if any(len(item.embedding) != self.dimensions for item in ordered):
                        raise EmbeddingResponseError(
                            f"Embedding response must contain {self.dimensions}-dimensional vectors"
                        )
                    vectors.extend(item.embedding for item in ordered)
        except APITimeoutError as exc:
            raise EmbeddingError("Embedding request timed out; check the local model and timeout") from exc
        except APIConnectionError as exc:
            raise EmbeddingError(
                "Cannot connect to the embedding server; check EMBEDDING_BASE_URL and the embedding server"
            ) from exc
        except APIStatusError as exc:
            raise EmbeddingError(
                f"Embedding server returned HTTP {exc.status_code}; check the model, input and credentials"
            ) from exc
        except (ValidationError, JSONDecodeError, APIError) as exc:
            raise EmbeddingResponseError("Embedding server returned an invalid response") from exc
        return vectors
