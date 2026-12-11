"""Verify embedding HTTP requests, response contracts and configuration offline.

Use a simulated HTTP transport through the real SDK to test the adapter boundary
without requiring LM Studio, Qdrant or an embedding model loaded in memory.
"""

from collections.abc import Callable
import os
import unittest
from unittest.mock import patch
import httpx2 as httpx
from openai import OpenAI
from pydantic import ValidationError
from ai_brain.bootstrap import create_application
from ai_brain.config.embedding_settings import EmbeddingSettings, load_embedding_settings
from ai_brain.errors.embedding_error import EmbeddingError
from ai_brain.errors.embedding_response_error import EmbeddingResponseError
from ai_brain.integrations.lm_studio.lm_studio_embedding_provider import LMStudioEmbeddingProvider
from ai_brain.ports.embedding_provider import EmbeddingProvider
from tests.embedding_request import EmbeddingRequest


def response_payload(entries: list[dict[str, object]]) -> dict[str, object]:
    return {
        "object": "list", "model": "text-embedding-nomic-embed-text-v1.5",
        "data": entries, "usage": {"prompt_tokens": 0, "total_tokens": 0},
    }


def entry(index: int, vector: list[float]) -> dict[str, object]:
    return {"object": "embedding", "index": index, "embedding": vector}


class TestEmbeddings(unittest.TestCase):
    def run_with_transport(
        self,
        handler: Callable[[httpx.Request], httpx.Response],
        texts: list[str],
        *,
        batch_size: int = 32,
    ) -> list[list[float]]:
        settings = EmbeddingSettings(base_url="http://embedding.invalid/v1", dimensions=2, batch_size=batch_size)
        client = OpenAI(
            base_url=settings.base_url, api_key="test-only", max_retries=0,
            http_client=httpx.Client(transport=httpx.MockTransport(handler)),
        )
        self.addCleanup(client.close)
        with patch("ai_brain.integrations.lm_studio.lm_studio_embedding_provider.OpenAI", return_value=client):
            provider: EmbeddingProvider = LMStudioEmbeddingProvider(settings)
            return provider.embed_documents(texts)

    def test_batches_prefixes_and_restores_response_order(self) -> None:
        requests: list[EmbeddingRequest] = []

        def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.method, "POST")
            self.assertEqual(str(request.url), "http://embedding.invalid/v1/embeddings")
            parsed = EmbeddingRequest.model_validate_json(request.content)
            requests.append(parsed)
            self.assertEqual(parsed.model, "text-embedding-nomic-embed-text-v1.5")
            self.assertEqual(parsed.encoding_format, "float")
            entries = [entry(i, [float(len(requests)), float(i)]) for i in range(len(parsed.input))]
            return httpx.Response(200, json=response_payload(list(reversed(entries))))

        vectors = self.run_with_transport(handler, ["first", "  indented\ntext", "third"], batch_size=2)
        self.assertEqual(vectors, [[1.0, 0.0], [1.0, 1.0], [2.0, 0.0]])
        self.assertEqual(requests[0].input, ["search_document: first", "search_document:   indented\ntext"])
        self.assertEqual(requests[1].input, ["search_document: third"])

    def test_empty_or_blank_input_does_not_contact_server(self) -> None:
        provider = LMStudioEmbeddingProvider(EmbeddingSettings(base_url="http://embedding.invalid/v1"))
        with patch("ai_brain.integrations.lm_studio.lm_studio_embedding_provider.OpenAI") as client:
            self.assertEqual(provider.embed_documents([]), [])
            with self.assertRaises(ValueError):
                provider.embed_documents(["valid", "  "])
            with self.assertRaises(ValueError):
                provider.embed_documents("one string")
            client.assert_not_called()

    def test_rejects_wrong_dimensions_count_and_indices(self) -> None:
        invalid = [
            [],
            [entry(0, [1.0])],
            [entry(1, [1.0, 2.0])],
            [entry(0, [1.0, 2.0]), entry(0, [3.0, 4.0])],
        ]
        for entries in invalid:
            with self.subTest(entries=entries):
                def handler(request: httpx.Request) -> httpx.Response:
                    return httpx.Response(200, json=response_payload(entries))
                with self.assertRaises(EmbeddingResponseError):
                    self.run_with_transport(handler, ["chunk"])

    def test_rejects_duplicate_indices_with_correct_count(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, json=response_payload([
                entry(0, [1.0, 2.0]), entry(0, [3.0, 4.0]),
            ]))
        with self.assertRaises(EmbeddingResponseError):
            self.run_with_transport(handler, ["one", "two"])

    def test_rejects_nonfinite_and_malformed_vectors(self) -> None:
        # Raw JSON deliberately simulates invalid values from a compatible server.
        for vector in ('[NaN, 1.0]', '[Infinity, 1.0]', '["bad", 1.0]', '[]'):
            with self.subTest(vector=vector):
                def handler(request: httpx.Request) -> httpx.Response:
                    body = '{"data":[{"index":0,"embedding":' + vector + '}]}'
                    return httpx.Response(200, content=body, headers={"Content-Type": "application/json"})
                with self.assertRaises(EmbeddingResponseError):
                    self.run_with_transport(handler, ["chunk"])

    def test_rejects_missing_and_unparseable_response(self) -> None:
        for body in ('null', '{}', '{"data":null}', 'not json'):
            with self.subTest(body=body):
                def handler(request: httpx.Request) -> httpx.Response:
                    return httpx.Response(200, content=body, headers={"Content-Type": "application/json"})
                with self.assertRaises(EmbeddingResponseError):
                    self.run_with_transport(handler, ["chunk"])

    def test_connection_error_is_actionable(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ConnectError("private diagnostic", request=request)
        with self.assertRaisesRegex(EmbeddingError, "Cannot connect.*EMBEDDING_BASE_URL") as raised:
            self.run_with_transport(handler, ["chunk"])
        self.assertNotIn("private diagnostic", str(raised.exception))

    def test_timeout_is_actionable(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ReadTimeout("private diagnostic", request=request)
        with self.assertRaisesRegex(EmbeddingError, "timed out"):
            self.run_with_transport(handler, ["chunk"])

    def test_http_error_does_not_expose_server_body(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(401, json={"error": {"message": "private diagnostic"}})
        with self.assertRaisesRegex(EmbeddingError, "HTTP 401") as raised:
            self.run_with_transport(handler, ["chunk"])
        self.assertNotIn("private diagnostic", str(raised.exception))

    def test_later_batch_failure_returns_no_partial_result(self) -> None:
        calls = 0
        def handler(request: httpx.Request) -> httpx.Response:
            nonlocal calls
            calls += 1
            if calls == 2:
                return httpx.Response(503, json={"error": {"message": "unavailable"}})
            return httpx.Response(200, json=response_payload([entry(0, [1.0, 2.0])]))
        with self.assertRaisesRegex(EmbeddingError, "HTTP 503"):
            self.run_with_transport(handler, ["first", "second"], batch_size=1)
        self.assertEqual(calls, 2)

    def test_settings_and_provider_identity(self) -> None:
        provider: EmbeddingProvider = LMStudioEmbeddingProvider(EmbeddingSettings(base_url="http://embedding.invalid/v1"))
        self.assertEqual(provider.model_id, "text-embedding-nomic-embed-text-v1.5")
        self.assertEqual(provider.dimensions, 768)
        for invalid in (0, -1):
            with self.assertRaises(ValidationError):
                EmbeddingSettings(base_url="http://embedding.invalid/v1", dimensions=invalid)
            with self.assertRaises(ValidationError):
                EmbeddingSettings(base_url="http://embedding.invalid/v1", batch_size=invalid)
        with self.assertRaises(ValidationError):
            EmbeddingSettings(base_url="http://embedding.invalid/v1", model=" ")
        with self.assertRaises(ValidationError):
            EmbeddingSettings(base_url="")

    def test_embedding_configuration_is_separate_and_shell_wins(self) -> None:
        with patch.dict(os.environ, {
            "LLM_MODEL": "chat-model", "LLM_BASE_URL": "http://chat.invalid/v1",
            "EMBEDDING_MODEL": "embedding-test", "EMBEDDING_BASE_URL": "http://embedding.invalid/v1",
            "EMBEDDING_DIMENSIONS": "2", "EMBEDDING_BATCH_SIZE": "3",
        }):
            settings = load_embedding_settings()
        self.assertEqual(settings.model, "embedding-test")
        self.assertEqual(settings.base_url, "http://embedding.invalid/v1")
        self.assertEqual(settings.dimensions, 2)
        self.assertEqual(settings.batch_size, 3)

    def test_bootstrap_constructs_embedding_adapter_without_network(self) -> None:
        with patch.dict(os.environ, {"LLM_MODEL": "chat-test", "LLM_BASE_URL": "http://chat.invalid/v1",
                                     "EMBEDDING_BASE_URL": "http://embedding.invalid/v1"}):
            with patch("ai_brain.integrations.lm_studio.lm_studio_embedding_provider.OpenAI") as client:
                application = create_application()
        self.assertIsInstance(application.embeddings, LMStudioEmbeddingProvider)
        client.assert_not_called()


if __name__ == "__main__":
    unittest.main()
