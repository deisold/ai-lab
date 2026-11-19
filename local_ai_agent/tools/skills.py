"""Expose skill loading as a LangChain tool."""

from langchain_core.tools import tool

from ..repositories.skills import load_skill


@tool
def read_skill(name: str) -> str:
    """Load instructions for an available skill by name. Available: create_post."""
    try:
        return load_skill(name)
    except ValueError as error:
        return str(error)
