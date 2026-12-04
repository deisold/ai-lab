"""Load and validate local knowledge storage and chunking configuration."""

from pathlib import Path
import os

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator, model_validator

from .paths import PROJECT_ROOT
from .settings import Settings


class KnowledgeSettings(BaseModel):
    model_config = ConfigDict(frozen=True)

    sqlite_path: Path = PROJECT_ROOT / "data" / "knowledge.sqlite3"
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: SecretStr = SecretStr("")
    qdrant_collection: str = Field(default="ai_brain_documents", pattern=r"^[a-zA-Z0-9_-]+$")
    qdrant_timeout: int = Field(default=30, gt=0)
    chunk_size: int = Field(default=1200, gt=0)
    chunk_overlap: int = Field(default=150, ge=0)

    @field_validator("qdrant_url")
    @classmethod
    def explicit_url(cls, value: str) -> str:
        return Settings.explicit_endpoint(value)

    @model_validator(mode="after")
    def valid_overlap(self) -> "KnowledgeSettings":
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("CHUNK_OVERLAP must be smaller than CHUNK_SIZE")
        return self


def load_knowledge_settings() -> KnowledgeSettings:
    load_dotenv(PROJECT_ROOT / ".env", override=False)
    path = Path(os.getenv("KNOWLEDGE_SQLITE_PATH", "data/knowledge.sqlite3"))
    return KnowledgeSettings(
        sqlite_path=path if path.is_absolute() else PROJECT_ROOT / path,
        qdrant_url=os.getenv("QDRANT_URL", "http://localhost:6333"),
        qdrant_api_key=SecretStr(os.getenv("QDRANT_API_KEY", "")),
        qdrant_collection=os.getenv("QDRANT_COLLECTION", "ai_brain_documents"),
        qdrant_timeout=int(os.getenv("QDRANT_TIMEOUT", "30")),
        chunk_size=int(os.getenv("CHUNK_SIZE", "1200")),
        chunk_overlap=int(os.getenv("CHUNK_OVERLAP", "150")),
    )
