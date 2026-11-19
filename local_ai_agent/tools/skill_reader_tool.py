"""Responsibility: Expose supported skill instructions through a chat-callable tool."""

from langchain_core.tools import tool

from ..repositories.skill_repository import load_skill


@tool
def read_skill(name: str) -> str:
    """Load instructions for an available skill. Available: create_post, assess_post."""
    try:
        return load_skill(name)
    except ValueError as error:
        return str(error)
