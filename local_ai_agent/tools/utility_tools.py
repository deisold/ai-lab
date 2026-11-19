"""Responsibility: Expose local date lookup and integer multiplication as tools."""

from datetime import date

from langchain_core.tools import tool


@tool
def get_current_date() -> str:
    """Return today's date in the computer's local timezone."""
    return date.today().isoformat()


@tool
def multiply(a: int, b: int) -> int:
    """Multiply two integers."""
    return a * b

