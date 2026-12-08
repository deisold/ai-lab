"""Validate the query sent to the agent's read-only knowledge search."""

from pydantic import ConfigDict, Field

from .contract import Contract

KNOWLEDGE_SEARCH_TOOL = "search_knowledge"


class KnowledgeSearchRequest(Contract):
    """Search saved documents for facts needed to answer the current question."""

    model_config = ConfigDict(title=KNOWLEDGE_SEARCH_TOOL, str_strip_whitespace=True)

    query: str = Field(min_length=1, max_length=1000, description="A standalone search query.")
