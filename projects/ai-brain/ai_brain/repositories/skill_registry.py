"""Discover local Markdown skills and load their instructions on demand.

Each skill is a direct child directory containing SKILL.md. File access stays
within the registry; loading neither executes code nor changes model prompts.
"""

from pathlib import Path
import re


class SkillRegistry:
    def __init__(self, root: Path) -> None:
        self._root = root.resolve()

    def _path(self, name: str) -> Path:
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", name):
            raise ValueError("Invalid skill name")
        path = (self._root / name / "SKILL.md").resolve()
        if not path.is_relative_to(self._root):
            raise ValueError("Skill must remain inside the registry")
        return path

    def discover(self) -> list[str]:
        if not self._root.exists():
            return []
        names: list[str] = []
        for directory in sorted(self._root.iterdir()):
            try:
                if self._path(directory.name).is_file():
                    names.append(directory.name)
            except ValueError:
                continue
        return names

    def load(self, name: str) -> str:
        text = self._path(name).read_text(encoding="utf-8").strip()
        if not text:
            raise ValueError(f"Skill {name} has no instructions")
        return text
