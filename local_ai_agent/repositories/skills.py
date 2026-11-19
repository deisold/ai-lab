"""Read skill instructions from the packaged Markdown files."""

from pathlib import Path


def load_skill(name: str) -> str:
    if name != "create_post":
        raise ValueError(f"Unknown skill: {name}. Available: create_post.")
    path = Path(__file__).resolve().parents[1] / "skills" / name / "SKILL.md"
    return path.read_text(encoding="utf-8")
