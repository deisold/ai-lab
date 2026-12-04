"""Define the conversation orchestrator state."""

# LangGraph ships inline annotations but no py.typed marker for this namespace.
from langgraph.graph import MessagesState  # pyright: ignore[reportMissingTypeStubs]


class BrainState(MessagesState):
    user_input: str
