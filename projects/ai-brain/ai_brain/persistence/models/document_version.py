"""Map stored document versions to the SQLite schema."""


from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class DocumentVersion(Base):
    __tablename__ = "document_versions"

    document_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    version: Mapped[int] = mapped_column(primary_key=True)
    status: Mapped[str] = mapped_column(String(16))
    knowledge_json: Mapped[str] = mapped_column(Text)
    chunks_json: Mapped[str] = mapped_column(Text)
    content_hash: Mapped[str] = mapped_column(String(64))
    embedding_model: Mapped[str] = mapped_column(Text)
    dimensions: Mapped[int]
    collection: Mapped[str] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text)
