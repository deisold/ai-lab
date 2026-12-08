"""Coordinate question embedding and dense search through existing adapters."""

from ..integrations.qdrant_vector_store import QdrantVectorStore
from ..models.knowledge_search_request import KnowledgeSearchRequest
from ..models.retrieved_passage import RetrievedPassage
from ..ports.embedding_provider import EmbeddingProvider
from ..ports.retrieval_service_protocol import RetrievalServiceProtocol
from ..repositories.document_repository import DocumentRepository


class RetrievalService(RetrievalServiceProtocol):
    def __init__(
        self, embeddings: EmbeddingProvider, documents: DocumentRepository, vectors: QdrantVectorStore,
    ) -> None:
        self._embeddings = embeddings
        self._documents = documents
        self._vectors = vectors

    def search(self, request: KnowledgeSearchRequest) -> list[RetrievedPassage]:
        collection = self._vectors.collection
        versions = self._documents.latest_ready_versions(collection)
        if not versions:
            return []

        vector = self._embeddings.embed_query(request.query)
        passages = self._vectors.search(vector=vector, versions=versions, limit=5)

        # A concurrent update or deletion can invalidate a result during the search.
        current = self._documents.latest_ready_versions(collection)
        return [passage for passage in passages if current.get(passage.document_id) == passage.version]
