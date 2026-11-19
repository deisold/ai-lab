"""Tools the local model can call."""

from datetime import date
from pathlib import Path

from langchain_core.tools import tool


@tool
def get_current_date() -> str:
    """Return today's date in the computer's local timezone."""
    return date.today().isoformat()


@tool
def multiply(a: int, b: int) -> int:
    """Multiply two integers."""
    return a * b


@tool
def read_skill(name: str) -> str:
    """Load instructions for an available skill by name. Available: create_post."""
    if name != "create_post":
        return f"Unknown skill: {name}. Available: create_post."
    path = Path(__file__).parent / "skills" / name / "SKILL.md"
    return path.read_text(encoding="utf-8")
