"""Load and check the Conversation Agent instructions from external Markdown."""

from pathlib import Path

PROMPT_PATH = Path(__file__).resolve().parent / "prompts" / "conversation.md"


def load_conversation_instructions() -> str:
    text = PROMPT_PATH.read_text(encoding="utf-8").strip()
    if not text:
        raise ValueError("Conversation instructions are empty")
    return text
