"""Store, search, and remove versioned document vectors in local Qdrant."""

from collections.abc import Generator, Sequence
from contextlib import contextmanager
from hashlib import sha256
import json
from math import isfinite
from uuid import UUID, uuid5

from qdrant_client import QdrantClient, models
from qdrant_client.http.exceptions import ResponseHandlingException, UnexpectedResponse
from pydantic import ValidationError

from ..config.embedding_settings import EmbeddingSettings
from ..config.knowledge_settings import KnowledgeSettings
from ..errors.knowledge_storage_error import KnowledgeStorageError
from ..models.knowledge_input import KnowledgeInput
from ..models.retrieved_passage import RetrievedPassage

_BATCH_SIZE = 64


class QdrantVectorStore:
    def __init__(self, settings: KnowledgeSettings, embeddings: EmbeddingSettings) -> None:
        self._settings = settings
        self.embedding_model = embeddings.model
        self.dimensions = embeddings.dimensions
        embedding_space = json.dumps([
            embeddings.model, embeddings.dimensions, embeddings.document_prefix,
        ])
        fingerprint = sha256(embedding_space.encode()).hexdigest()[:12]
        self.collection = f"{settings.qdrant_collection}_{fingerprint}"

    def server_version(self) -> str:
        """Check that the configured Qdrant endpoint returns server information."""
        with self._client(check_compatibility=False) as client:
            return client.info().version

    def validate(self, chunks: Sequence[str], vectors: Sequence[list[float]]) -> None:
        if not chunks or len(chunks) != len(vectors) or any(not chunk.strip() for chunk in chunks):
            raise KnowledgeStorageError("Expected one valid embedding per nonblank document chunk")
        for vector in vectors:
            if len(vector) != self.dimensions or not all(isfinite(value) for value in vector):
                raise KnowledgeStorageError("Expected finite embeddings with the configured dimensions")

    def write(
        self,
        document_id: str,
        version: int,
        knowledge: KnowledgeInput,
        chunks: Sequence[str],
        vectors: Sequence[list[float]],
    ) -> None:
        namespace = UUID(document_id)
        source_payload = {
            "document_id": document_id,
            "version": version,
            "source_type": knowledge.source_type,
            "source_identifier": knowledge.source_identifier,
            "project_context": knowledge.project_context,
            "metadata": knowledge.metadata,
            "embedding_model": self.embedding_model,
        }

        with self._client() as client:
            self._ensure_collection(client)
            for start in range(0, len(chunks), _BATCH_SIZE):
                stop = min(start + _BATCH_SIZE, len(chunks))
                points: list[models.PointStruct] = []
                for index in range(start, stop):
                    points.append(models.PointStruct(
                        id=str(uuid5(namespace, f"{version}:{index}")),
                        vector=vectors[index],
                        payload={**source_payload, "chunk_index": index, "text": chunks[index]},
                    ))
                result = client.upsert(self.collection, points=points, wait=True)
                if result.status != models.UpdateStatus.COMPLETED:
                    raise KnowledgeStorageError("Qdrant did not confirm indexing; retry ingestion")

    def search(self, vector: list[float], versions: dict[str, int], limit: int) -> list[RetrievedPassage]:
        if not versions:
            return []
        version_filters: list[models.Condition] = [
            self._version_filter(document_id, version) for document_id, version in versions.items()
        ]
        with self._client() as client:
            points = client.query_points(
                collection_name=self.collection,
                query=vector,
                query_filter=models.Filter(should=version_filters),
                with_payload=["document_id", "source_identifier", "version", "chunk_index", "text"],
                limit=limit,
            ).points
        try:
            return [RetrievedPassage.model_validate(point.payload) for point in points]
        except ValidationError as exc:
            raise KnowledgeStorageError("Qdrant returned a passage without valid source metadata.") from exc

    @staticmethod
    def _version_filter(document_id: str, version: int) -> models.Filter:
        document_match = models.FieldCondition(
            key="document_id", match=models.MatchValue(value=document_id),
        )
        version_match = models.FieldCondition(
            key="version", match=models.MatchValue(value=version),
        )
        return models.Filter(must=[document_match, version_match])

    def delete(self, collection: str, document_id: str, version: int) -> None:
        selector = models.FilterSelector(filter=self._version_filter(document_id, version))
        with self._client() as client:
            if not client.collection_exists(collection):
                return
            result = client.delete(collection, points_selector=selector, wait=True)
            if result.status != models.UpdateStatus.COMPLETED:
                raise KnowledgeStorageError("Qdrant did not confirm vector deletion; retry the operation")

    def _ensure_collection(self, client: QdrantClient) -> None:
        if not client.collection_exists(self.collection):
            client.create_collection(
                self.collection,
                vectors_config=models.VectorParams(size=self.dimensions, distance=models.Distance.COSINE),
            )

        vectors = client.get_collection(self.collection).config.params.vectors
        if not isinstance(vectors, models.VectorParams):
            raise KnowledgeStorageError("Qdrant collection must have a single unnamed vector")
        if vectors.size != self.dimensions or vectors.distance != models.Distance.COSINE:
            raise KnowledgeStorageError("Qdrant collection has incompatible vector settings")

    @contextmanager
    def _client(self, *, check_compatibility: bool = True) -> Generator[QdrantClient, None, None]:
        try:
            client = QdrantClient(
                url=self._settings.qdrant_url,
                api_key=self._settings.qdrant_api_key.get_secret_value() or None,
                timeout=self._settings.qdrant_timeout,
                check_compatibility=check_compatibility,
            )
            try:
                yield client
            finally:
                client.close()
        except (UnexpectedResponse, ResponseHandlingException) as exc:
            detail = (
                f"HTTP {exc.status_code}" if isinstance(exc, UnexpectedResponse)
                else type(exc.source).__name__
            )
            raise KnowledgeStorageError(
                f"Qdrant request failed ({detail}). Check QDRANT_URL and the local Qdrant server."
            ) from exc
