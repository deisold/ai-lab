"""Load project configuration and validate local inference settings.

Read the project-root .env without overriding shell variables. Keep endpoint,
model identifier, API key and timeout explicit before constructing clients."""

from pathlib import Path
import os
from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseModel):
    base_url: str = "http://localhost:1235/v1"
    model: str = Field(min_length=1)
    api_key: SecretStr = SecretStr("lm-studio")
    timeout: float = Field(default=120, gt=0)

    @field_validator("base_url")
    @classmethod
    def explicit_endpoint(cls, value: str) -> str:
        from urllib.parse import urlparse
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("Model base URL must be an explicit HTTP(S) URL")
        return value

    @field_validator("model")
    @classmethod
    def nonblank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Model identifier must not be blank")
        return value


def load_settings() -> Settings:
    load_dotenv(PROJECT_ROOT / ".env", override=False)
    return Settings(
        base_url=os.getenv("LM_STUDIO_BASE_URL", "http://localhost:1235/v1"),
        model=os.getenv("LM_STUDIO_MODEL", ""),
        api_key=SecretStr(os.getenv("LM_STUDIO_API_KEY", "lm-studio")),
        timeout=float(os.getenv("LM_STUDIO_TIMEOUT", "120")),
    )


class EmbeddingSettings(Settings):
    model_config = ConfigDict(frozen=True)

    model: str = "text-embedding-nomic-embed-text-v1.5"
    dimensions: int = Field(default=768, gt=0)
    batch_size: int = Field(default=32, gt=0)
    document_prefix: str = "search_document: "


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
    )
