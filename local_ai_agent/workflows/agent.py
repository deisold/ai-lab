"""Define the LangGraph model and tool loop."""

from langchain_core.messages import AIMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from ..tools.basic import get_current_date, multiply
from ..tools.skills import read_skill
from ..tools.posts import build_post_tool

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
    tools = [get_current_date, multiply, read_skill, build_post_tool(llm, system_prompt)]
    llm_with_tools = llm.bind_tools(tools)
    instructions = SystemMessage(content=f"""{system_prompt}

# Available skills

- create_post: Write entertaining LinkedIn posts with a critical, ironic, or sarcastic tone.

For LinkedIn post requests, call create_post with the topic and all relevant constraints
from the conversation. This tool loads the skill on demand and validates its output.
If the topic is missing, ask the user for it before calling create_post.
Use read_skill when asked to inspect the skill instructions.
If its instructions are already in the conversation, reuse them.
""")

    # MessagesState merges each node's message updates into the conversation.
    def chatbot(state: MessagesState) -> MessagesState:
        reply = llm_with_tools.invoke([instructions, *state["messages"]])
        return {"messages": [reply]}

    def after_tools(state: MessagesState) -> str:
        # Return validated post JSON directly, without another model rewriting it.
        for message in reversed(state["messages"]):
            if message.type != "tool":
                break
            if message.name == "create_post" and message.status == "success":
                return "post_response"
        return "chatbot"

    def post_response(state: MessagesState) -> MessagesState:
        post = next(
            message for message in reversed(state["messages"])
            if message.type == "tool" and message.name == "create_post"
            and message.status == "success"
        )
        return {"messages": [AIMessage(
            content=post.content,
            additional_kwargs={"output_type": "linkedin_post"},
        )]}

    graph = StateGraph(MessagesState)
    graph.add_node("chatbot", chatbot)
    graph.add_node("tools", ToolNode(tools))
    graph.add_node("post_response", post_response)

    graph.add_edge(START, "chatbot")
    # A tool call routes to ToolNode. A direct answer ends the turn.
    graph.add_conditional_edges("chatbot", tools_condition)
    # Feed tool results back to the model so it can answer or call another tool.
    graph.add_conditional_edges("tools", after_tools, ["chatbot", "post_response"])
    graph.add_edge("post_response", END)
    return graph.compile()
