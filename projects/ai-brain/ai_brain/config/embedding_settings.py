"""Load and validate LM Studio document embedding configuration."""

import os

from dotenv import load_dotenv
from pydantic import ConfigDict, Field, SecretStr

from .paths import PROJECT_ROOT
from .settings import Settings


class EmbeddingSettings(Settings):
    model_config = ConfigDict(frozen=True)

    model: str = "text-embedding-nomic-embed-text-v1.5"
    dimensions: int = Field(default=768, gt=0)
    batch_size: int = Field(default=32, gt=0)
    document_prefix: str = "search_document: "
    query_prefix: str = "search_query: "


def load_embedding_settings() -> EmbeddingSettings:
    load_dotenv(PROJECT_ROOT / ".env", override=False)
    return EmbeddingSettings(
        base_url=os.getenv("EMBEDDING_BASE_URL", "http://localhost:1235/v1"),
        model=os.getenv("EMBEDDING_MODEL", "text-embedding-nomic-embed-text-v1.5"),
        api_key=SecretStr(os.getenv("EMBEDDING_API_KEY", "lm-studio")),
        timeout=float(os.getenv("EMBEDDING_TIMEOUT", "120")),
        dimensions=int(os.getenv("EMBEDDING_DIMENSIONS", "768")),
        batch_size=int(os.getenv("EMBEDDING_BATCH_SIZE", "32")),
        document_prefix=os.getenv("EMBEDDING_DOCUMENT_PREFIX", "search_document: "),
        query_prefix=os.getenv("EMBEDDING_QUERY_PREFIX", "search_query: "),
    )
