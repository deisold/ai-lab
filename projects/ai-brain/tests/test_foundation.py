"""Verify Step 1 behavior offline with a fake model provider.

Cover conversation history, failure handling, skill loading, application
contracts and CLI behavior without requiring a running LM Studio server."""

from collections.abc import Sequence
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from langchain_core.messages import AIMessage, BaseMessage
from pydantic import ValidationError
from ai_brain.models.contracts import ChatRequest, ChatResponse, KnowledgeInput
from ai_brain.bootstrap import Application
from ai_brain.workflows.orchestrator import build_orchestrator
from ai_brain.repositories.skills import SkillRegistry
from ai_brain.services.brain import BrainService
from ai_brain.interfaces.chat_cli import chat_loop, main
from ai_brain.config import EmbeddingSettings, Settings
from ai_brain.integrations.lm_studio_embeddings import LMStudioEmbeddingProvider
from ai_brain.workflows.state import final_answer


class FakeProvider:
    def __init__(self) -> None:
        self.calls: list[list[BaseMessage]] = []
        self.fail = False

    def reply(self, messages: Sequence[BaseMessage]) -> AIMessage:
        self.calls.append(list(messages))
        if self.fail:
            raise RuntimeError("Offline failure")
        return AIMessage(content="Reply " + str(len(self.calls)))


class FoundationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.provider = FakeProvider()
        self.service = BrainService(build_orchestrator(self.provider, "Test instructions"))

    def ask(self, message: str, conversation: str = "a") -> ChatResponse:
        return self.service.chat(ChatRequest(conversation_id=conversation, message=message))

    def test_context_and_isolation(self) -> None:
        self.ask("Remember Ada")
        self.ask("What name?")
        self.assertEqual([m.content for m in self.provider.calls[-1]],
                         ["Test instructions", "Remember Ada", "Reply 1", "What name?"])
        self.ask("Hello", "b")
        self.assertEqual(len(self.provider.calls[-1]), 2)

    def test_failed_turn_is_excluded(self) -> None:
        self.ask("First")
        self.provider.fail = True
        with self.assertRaises(RuntimeError):
            self.ask("Failed turn")
        self.provider.fail = False
        self.ask("Retry")
        self.assertEqual([m.content for m in self.provider.calls[-1]],
                         ["Test instructions", "First", "Reply 1", "Retry"])

    def test_empty_answer_is_not_committed(self) -> None:
        with patch.object(self.provider, "reply", return_value=AIMessage(content="")):
            with self.assertRaises(ValueError):
                self.ask("Bad")
        self.ask("Good")
        self.assertEqual(len(self.provider.calls[-1]), 2)

    def test_tool_call_is_not_committed(self) -> None:
        reply = AIMessage(content="", tool_calls=[{
            "name": "unavailable", "args": {}, "id": "call-1", "type": "tool_call",
        }])
        with patch.object(self.provider, "reply", return_value=reply):
            with self.assertRaises(ValueError):
                self.ask("Call a tool")
        self.ask("Continue")
        self.assertEqual(len(self.provider.calls[-1]), 2)

    def test_graph_output_requires_assistant_message(self) -> None:
        with self.assertRaises(ValueError):
            final_answer([])
        from langchain_core.messages import HumanMessage
        with self.assertRaises(ValueError):
            final_answer([HumanMessage(content="Unanswered")])

    def test_knowledge_metadata_is_json_serializable(self) -> None:
        knowledge = KnowledgeInput(
            text="Text", source_type="pasted_text", source_identifier="test",
            metadata={"tags": ["engineering"], "version": 1, "nested": {"ready": True}},
        )
        restored = KnowledgeInput.model_validate_json(knowledge.model_dump_json())
        self.assertEqual(restored.metadata, knowledge.metadata)

    def test_restart_has_no_memory(self) -> None:
        self.ask("Earlier")
        restarted = BrainService(build_orchestrator(self.provider, "Test instructions"))
        restarted.chat(ChatRequest(conversation_id="a", message="New"))
        self.assertEqual(len(self.provider.calls[-1]), 2)

    def test_ingestion_is_explicitly_unpersisted(self) -> None:
        result = self.service.ingest(KnowledgeInput(
            text="Some knowledge", source_type="pasted_text", source_identifier="test"))
        self.assertFalse(result.persisted)
        self.assertEqual(result.status, "not_implemented")
        self.assertEqual(self.provider.calls, [])
        with self.assertRaises(ValidationError):
            KnowledgeInput(text="  ", source_type="pasted_text", source_identifier="test")

    def test_dynamic_skills_and_path_restriction(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            registry = SkillRegistry(Path(tmp) / "skills")
            self.assertEqual(registry.discover(), [])
            directory = Path(tmp) / "skills" / "sample"
            directory.mkdir(parents=True)
            file = directory / "SKILL.md"
            file.write_text("First")
            self.assertEqual(registry.discover(), ["sample"])
            self.assertEqual(registry.load("sample"), "First")
            file.write_text("Updated")
            self.assertEqual(registry.load("sample"), "Updated")
            with self.assertRaises(ValueError):
                registry.load("../outside")
            outside = Path(tmp) / "outside"
            outside.mkdir()
            (outside / "SKILL.md").write_text("Outside")
            (Path(tmp) / "skills" / "escape").symlink_to(outside, target_is_directory=True)
            self.assertEqual(registry.discover(), ["sample"])
            with self.assertRaises(ValueError):
                registry.load("escape")

    def test_cli_learning_and_new_conversation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with patch("builtins.input", side_effect=["Hello", "/new", "New", "/learn", "text", "/end", "/quit"]):
                with patch("sys.stdout", new_callable=io.StringIO) as output:
                    chat_loop(self.service, SkillRegistry(Path(tmp)))
            self.assertIn("not saved", output.getvalue())
            self.assertEqual(len(self.provider.calls[-1]), 2)

    def test_check_sends_exact_prompt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with patch("ai_brain.interfaces.chat_cli.create_application", return_value=Application(self.service, self.provider, SkillRegistry(Path(tmp)), LMStudioEmbeddingProvider(EmbeddingSettings()))):
                with patch("sys.argv", ["ai_brain", "--check"]), patch("sys.stdout", new_callable=io.StringIO):
                    self.assertEqual(main(), 0)
        self.assertEqual([m.content for m in self.provider.calls[0]], ["What is your name?"])

    def test_config_requires_model(self) -> None:
        with self.assertRaises(ValidationError):
            Settings(model=" ")
        with self.assertRaises(ValidationError):
            Settings(model="local", base_url="")


if __name__ == "__main__":
    unittest.main()
