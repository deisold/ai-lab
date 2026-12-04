"""Own the SQLite engine, session transactions, and knowledge writer lock."""

from collections.abc import Generator
from contextlib import contextmanager
import fcntl
from pathlib import Path

from sqlalchemy import URL, create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from ..errors.knowledge_storage_error import KnowledgeStorageError
from .models.base import Base


class SQLiteDatabase:
    def __init__(self, path: Path) -> None:
        self._path = path
        self._engine = create_engine(
            URL.create("sqlite", database=str(path)),
            connect_args={"timeout": 60},
            poolclass=NullPool,
        )

    @contextmanager
    def write_operation(self) -> Generator[None, None, None]:
        """Serialize writers across processes without holding a SQLite transaction."""
        path = self._path.resolve()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            # Keep the lock file in place so every process locks the same inode.
            with path.with_name(path.name + ".lock").open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                # Recheck on each operation so recreating a removed DB works.
                Base.metadata.create_all(self._engine)
                yield
        except (OSError, SQLAlchemyError) as exc:
            raise KnowledgeStorageError(
                "Cannot access local knowledge metadata; check KNOWLEDGE_SQLITE_PATH."
            ) from exc

    @contextmanager
    def transaction(self) -> Generator[Session, None, None]:
        try:
            with Session(self._engine) as session, session.begin():
                yield session
        except SQLAlchemyError as exc:
            raise KnowledgeStorageError(
                "Cannot access local knowledge metadata; check KNOWLEDGE_SQLITE_PATH."
            ) from exc
