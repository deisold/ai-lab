"""Load the Conversation Agent instructions and optional role briefing."""

import os
from pathlib import Path

from .config.paths import PROJECT_ROOT

PROMPT_PATH = Path(__file__).resolve().parent / "prompts" / "conversation.md"


def load_conversation_instructions() -> str:
    text = PROMPT_PATH.read_text(encoding="utf-8").strip()
    if not text:
        raise ValueError("Conversation instructions are empty")
    briefing_path = os.getenv("CONVERSATION_BRIEFING_PATH", "").strip()
    if not briefing_path:
        return text
    path = PROJECT_ROOT / Path(briefing_path)
    briefing = path.read_text(encoding="utf-8").strip()
    if not briefing:
        raise ValueError("Conversation briefing is empty")
    return text + "\n\n" + briefing
