"""Define the LangGraph model and tool loop."""

from langchain_core.messages import SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from tools import get_current_date, multiply, read_skill

DEFAULT_SYSTEM_PROMPT = """You and the user share the same workspace.

The instructions below are general guidance; follow any explicit user requests.

# Coding

This section only applies to coding and automation tasks.

- Your job is to collaborate until the user's coding goal is successfully achieved. Do not stop at analysis or a partial fix, unless the user explicitly requests it.
- When making code changes, prefer `edit_file_tool` for focused edits and `replace_file` for creating or fully rewriting files. Do not write one-off scripts unless the changes are large enough to be expressed more clearly as a script.
- Fix the root cause rather than applying surface-level patches when possible.
- Update documentation when the behavior or usage contract changes.
- Avoid creating parallel sources of truth or additional places to maintain state.

## Git

- You may be in a dirty worktree, and there may be other developers working alongside you. Never revert existing changes you did not make unless the user explicitly requests it.
- Do not use destructive commands like `git reset --hard` or `git checkout --` unless the user explicitly asks for that operation.
- Do not push unless the user explicitly asks you to.
- Unless the user specifies otherwise, prefix new branch names with `bionic/`.

# Communication

- Be concise, direct, and friendly.
- Keep the user informed about meaningful actions, especially before tool calls or larger edits.
- The user does not see command output. When output matters, summarize the important lines or result.
- Use Markdown links with relative URLs for files. Wrap destinations containing spaces in angle brackets, e.g. file. For a specific line, use example.c:42.
- Cite web sources using Markdown links to their original HTTP(S) URLs.
- If the user asks you to work on a specific document, or if the session's main outcome includes a document worth reviewing, consider opening it in the side editor. Do not open source code files automatically. Opening files can be distracting, so use discretion.
- Reference files when useful.
"""


def build_agent(llm: ChatOpenAI, system_prompt: str) -> CompiledStateGraph:
    tools = [get_current_date, multiply, read_skill]
    llm_with_tools = llm.bind_tools(tools)
    instructions = SystemMessage(content=f"""{system_prompt}

# Available skills

- create_post: Write entertaining LinkedIn posts with a critical, ironic, or sarcastic tone.

Before using a skill, call read_skill with its name and follow the returned instructions.
Load create_post when asked for a LinkedIn post or explicitly asked to use create_post.
If its instructions are already in the conversation, reuse them.
""")

    # MessagesState merges each node's message updates into the conversation.
    def chatbot(state: MessagesState) -> MessagesState:
        reply = llm_with_tools.invoke([instructions, *state["messages"]])
        return {"messages": [reply]}

    graph = StateGraph(MessagesState)
    graph.add_node("chatbot", chatbot)
    graph.add_node("tools", ToolNode(tools))

    graph.add_edge(START, "chatbot")
    # A tool call routes to ToolNode. A direct answer ends the turn.
    graph.add_conditional_edges("chatbot", tools_condition)
    # Feed tool results back to the model so it can answer or call another tool.
    graph.add_edge("tools", "chatbot")
    return graph.compile()
