"""Verify tracing opt-in, lifecycle, and nested revision traces without servers."""

from functools import partial
import json
import os
import unittest
from unittest.mock import MagicMock, patch

import httpx
from langchain_core.runnables import RunnableLambda
from langchain_core.callbacks import BaseCallbackHandler
from langchain_openai import ChatOpenAI
from langfuse import Langfuse
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from pydantic import SecretStr

from local_ai_agent.integrations.langfuse_tracing import Tracing
from local_ai_agent.interfaces.post_review_console import run_post_workflow
from local_ai_agent.interfaces import chat_cli
from local_ai_agent.models.linkedin_post import LinkedInPost
from local_ai_agent.models.post_assessment import PostAssessment, PostImprovement
from local_ai_agent.services.post_writer import create_post
from local_ai_agent.services.post_reviewer import assess_post


class TracingTests(unittest.TestCase):
    def test_cli_passes_same_tracing_object_to_chat_and_post_runner(self):
        with patch("local_ai_agent.interfaces.chat_cli.Tracing.from_environment") as factory:
            tracing = factory.return_value.__enter__.return_value
            with patch.object(chat_cli, "connect") as connect:
                with patch.object(chat_cli, "build_agent") as build_agent:
                    with patch.object(chat_cli, "run_cli") as run_cli:
                        with patch("sys.argv", ["agent"]):
                            self.assertEqual(chat_cli.main(), 0)
            post_runner = build_agent.call_args.args[2]
            self.assertIs(post_runner.keywords["tracing"], tracing)
            self.assertIs(post_runner.args[0], connect.return_value)
            run_cli.assert_called_once_with(build_agent.return_value, tracing)
            factory.return_value.__exit__.assert_called_once()

    def test_structured_model_generations_have_role_names(self):
        names = []

        class Recorder(BaseCallbackHandler):
            def on_chat_model_start(self, serialized, messages, **kwargs):
                names.append(kwargs.get("name"))

        post = LinkedInPost(headline="Headline", subheadline="Subheadline", body="Body",
                            closing_question="Question?", hashtags=["#Demo"])

        def respond(request):
            schema = json.loads(request.content)["response_format"]["json_schema"]["name"]
            content = post.model_dump_json() if schema == "LinkedInPost" else '{"improvements": []}'
            return httpx.Response(200, json={
                "id": "test-completion", "object": "chat.completion", "created": 0,
                "model": "gemma-4-e4b-it-heretic", "choices": [{"index": 0,
                    "message": {"role": "assistant", "content": content},
                    "finish_reason": "stop"}],
            })

        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            llm = ChatOpenAI(api_key=SecretStr("test-key"), model="gemma-4-e4b-it-heretic", http_client=client)

            def run(_):
                draft = create_post(llm, "", "Write a post")
                revised = create_post(llm, "", "Write a post", draft, [])
                return assess_post(llm, "Write a post", revised)

            RunnableLambda(run).invoke(None, config={"callbacks": [Recorder()]})
        self.assertEqual(names, ["draft-post", "revise-post", "assess-post"])

    def setUp(self):
        check = patch("local_ai_agent.integrations.langfuse_tracing.httpx.get")
        self.check = check.start()
        self.addCleanup(check.stop)
        self.check.return_value = httpx.Response(
            200, json={"data": [{"id": "test-project"}]},
            request=httpx.Request("GET", "http://localhost:3000/api/public/projects"),
        )

    def test_disabled_does_not_initialize_client(self):
        with patch.dict(os.environ, {"LANGFUSE_TRACING_ENABLED": "false"}):
            with patch("langfuse.Langfuse") as client:
                with Tracing.from_environment() as tracing, tracing.selection() as span:
                    self.assertEqual(tracing.callbacks, [])
                    self.assertIsNone(span)
                client.assert_not_called()
                self.check.assert_not_called()

    def test_failed_startup_check_disables_tracing_without_initializing_sdk(self):
        env = {"LANGFUSE_TRACING_ENABLED": "true", "LANGFUSE_PUBLIC_KEY": "pk-test",
               "LANGFUSE_SECRET_KEY": "sk-test"}
        request = httpx.Request("GET", "http://localhost:3000/api/public/projects")
        failures = [
            httpx.ConnectError("Connection refused"),
            httpx.ReadTimeout("Server timed out"),
            httpx.Response(401, request=request),
            httpx.Response(503, request=request),
            httpx.Response(200, text="Not JSON", request=request),
            httpx.Response(200, json={"data": []}, request=request),
        ]
        for failure in failures:
            with self.subTest(failure=failure), patch.dict(os.environ, env):
                self.check.side_effect = [failure]
                with patch("langfuse.Langfuse") as client:
                    with patch("langfuse.langchain.CallbackHandler") as handler:
                        with patch("builtins.print") as notice:
                            with Tracing.from_environment() as tracing, tracing.selection() as span:
                                self.assertEqual(tracing.callbacks, [])
                                self.assertIsNone(span)
                            notice.assert_called_once()
                        client.assert_not_called()
                        handler.assert_not_called()

    def test_enabled_requires_keys(self):
        with patch.dict(os.environ, {"LANGFUSE_TRACING_ENABLED": "true"}, clear=True):
            with self.assertRaisesRegex(ValueError, "LANGFUSE_PUBLIC_KEY"):
                with Tracing.from_environment():
                    self.fail("Missing keys must be rejected")

    def test_shutdown_on_interrupt(self):
        env = {"LANGFUSE_TRACING_ENABLED": "true", "LANGFUSE_PUBLIC_KEY": "pk-test",
               "LANGFUSE_SECRET_KEY": "sk-test"}
        with patch.dict(os.environ, env):
            with patch("langfuse.Langfuse") as client:
                with patch("langfuse.langchain.CallbackHandler"):
                    with self.assertRaises(KeyboardInterrupt):
                        with Tracing.from_environment():
                            raise KeyboardInterrupt
                client.return_value.shutdown.assert_called_once()

    def test_turns_capture_readable_io_sessions_errors_and_redact_secrets(self):
        exporter = InMemorySpanExporter()
        env = {"LANGFUSE_TRACING_ENABLED": "true", "LANGFUSE_PUBLIC_KEY": "pk-root-test",
               "LANGFUSE_SECRET_KEY": "sk-root-test-secret"}
        with patch.dict(os.environ, env):
            with patch("langfuse.Langfuse", partial(Langfuse, span_exporter=exporter)):
                with Tracing.from_environment() as tracing:
                    with tracing.turn("First question", "test-session") as span:
                        assert span is not None
                        result = RunnableLambda(lambda _: "Answer sk-root-test-secret").invoke(
                            "First question", config={"callbacks": tracing.callbacks})
                        span.update(output=result)
                    with self.assertRaisesRegex(ValueError, "failed"):
                        with tracing.turn("Second question", "test-session"):
                            raise ValueError("failed")
        spans = exporter.get_finished_spans()
        roots = [span for span in spans if span.parent is None]
        self.assertEqual(len(roots), 2)
        trace_ids = []
        for span in roots:
            assert span.context is not None
            assert span.attributes is not None
            trace_ids.append(span.context.trace_id)
            self.assertEqual(span.attributes["session.id"], "test-session")
        self.assertEqual(len(set(trace_ids)), 2)
        successful = next(span for span in roots if span.status.status_code.name != "ERROR")
        assert successful.attributes is not None
        recorded_input = successful.attributes["langfuse.observation.input"]
        recorded_output = successful.attributes["langfuse.observation.output"]
        assert isinstance(recorded_input, str)
        assert isinstance(recorded_output, str)
        self.assertIn("First question", recorded_input)
        self.assertIn("[REDACTED]", recorded_output)
        self.assertNotIn("sk-root-test-secret", str([dict(span.attributes or {}) for span in spans]))
        self.assertTrue(any(span.status.status_code.name == "ERROR" for span in roots))

    def test_revisions_and_selections_share_parent_trace(self):
        exporter = InMemorySpanExporter()
        env = {"LANGFUSE_TRACING_ENABLED": "true", "LANGFUSE_PUBLIC_KEY": "pk-offline-test",
               "LANGFUSE_SECRET_KEY": "sk-offline-test"}
        post = LinkedInPost(headline="Headline", subheadline="Subheadline", body="Body",
                            closing_question="Question?", hashtags=["#Demo"])
        assessment = PostAssessment(improvements=[PostImprovement(
            field="body", reference_text="Body", improvement="Add an example")])

        with patch.dict(os.environ, env):
            with patch("langfuse.Langfuse",
                       partial(Langfuse, span_exporter=exporter)):
                with Tracing.from_environment() as tracing:
                    with patch("local_ai_agent.workflows.post_revision_workflow.create_post",
                               return_value=post) as writer:
                        with patch("local_ai_agent.workflows.post_revision_workflow.assess_post",
                                   return_value=assessment):
                            with patch("builtins.input", side_effect=["1", "n"]):
                                with patch("builtins.print"):
                                    def run_post(request: str) -> LinkedInPost:
                                        return run_post_workflow(
                                            MagicMock(spec=ChatOpenAI), "", request, tracing=tracing
                                        )

                                    parent = RunnableLambda(run_post)
                                    result = parent.invoke("Write a post", config={
                                        "callbacks": tracing.callbacks, "run_name": "chat-turn",
                                        "metadata": {"langfuse_session_id": "offline-session"}})
                    self.assertEqual(result, post)
                    self.assertEqual(writer.call_count, 2)

        spans = exporter.get_finished_spans()
        self.assertTrue(spans)
        trace_ids = []
        for span in spans:
            assert span.context is not None
            trace_ids.append(span.context.trace_id)
        self.assertEqual(len(set(trace_ids)), 1)
        names = [span.name for span in spans]
        self.assertIn("chat-turn", names)
        self.assertEqual(names.count("writer"), 2)
        self.assertEqual(names.count("reviewer"), 2)
        self.assertEqual(names.count("human-selection"), 2)


if __name__ == "__main__":
    unittest.main()
