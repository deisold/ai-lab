"""Responsibility: Own optional Langfuse tracing for one CLI session."""

from __future__ import annotations

from collections.abc import Generator
from contextlib import AbstractContextManager, contextmanager, nullcontext
from dataclasses import dataclass, field
import os
import sys
from types import TracebackType
from typing import TYPE_CHECKING

import httpx
from langchain_core.callbacks import BaseCallbackHandler

from .trace_masking import mask_trace_secrets

if TYPE_CHECKING:
    from langfuse import Langfuse, LangfuseSpan


def _project_available(base_url: str, public_key: str, secret_key: str) -> bool:
    """Check connectivity and credentials before starting any SDK exporters."""
    try:
        response = httpx.get(
            f"{base_url}/api/public/projects", auth=(public_key, secret_key), timeout=3
        )
        response.raise_for_status()
        payload = response.json()
        return (
            isinstance(payload, dict)
            and isinstance(payload.get("data"), list)
            and bool(payload["data"])
        )
    except (httpx.HTTPError, ValueError):
        return False


@dataclass
class Tracing:
    client: Langfuse | None = None
    callbacks: list[BaseCallbackHandler] = field(default_factory=list)

    @classmethod
    def from_environment(cls) -> Tracing:
        if os.getenv("LANGFUSE_TRACING_ENABLED", "false").lower() != "true":
            return cls()

        public_key = os.getenv("LANGFUSE_PUBLIC_KEY")
        secret_key = os.getenv("LANGFUSE_SECRET_KEY")
        if not public_key or not secret_key:
            raise ValueError("Tracing requires LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY.")

        base_url = os.getenv("LANGFUSE_BASE_URL", "http://localhost:3000").rstrip("/")
        if not _project_available(base_url, public_key, secret_key):
            print(
                "Langfuse startup check failed (server unavailable or project keys invalid). "
                "Tracing disabled for this run.", file=sys.stderr,
            )
            return cls()

        # Import after .env loading and a successful probe.
        from langfuse import Langfuse
        from langfuse.langchain import CallbackHandler

        client = Langfuse(
            public_key=public_key, secret_key=secret_key, base_url=base_url,
            timeout=5, mask_otel_spans=mask_trace_secrets,
        )
        return cls(client, [CallbackHandler(public_key=public_key)])

    def __enter__(self) -> Tracing:
        return self

    def __exit__(
        self, exc_type: type[BaseException] | None,
        exc: BaseException | None, traceback: TracebackType | None,
    ) -> None:
        if self.client is not None:
            # Shutdown flushes observations on normal exit, EOF, and Ctrl+C.
            self.client.shutdown()

    @contextmanager
    def turn(self, question: str, session_id: str) -> Generator[LangfuseSpan | None, None, None]:
        if self.client is None:
            yield None
            return
        from langfuse import propagate_attributes

        with propagate_attributes(
            trace_name="chat-turn", session_id=session_id, tags=["local-ai-agent", "cli"]
        ):
            with self.client.start_as_current_observation(
                as_type="span", name="chat-turn", input=question
            ) as span:
                yield span

    def selection(self) -> AbstractContextManager[LangfuseSpan | None]:
        if self.client is None:
            return nullcontext(None)
        return self.client.start_as_current_observation(as_type="span", name="human-selection")
