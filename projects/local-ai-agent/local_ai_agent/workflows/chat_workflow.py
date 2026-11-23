"""Responsibility: Route chat responses and tool calls and return structured post results."""

from collections.abc import Callable

from langchain_core.messages import AIMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from ..tools.utility_tools import get_current_date, multiply
from ..tools.skill_reader_tool import read_skill
from ..tools.post_creation_tool import build_post_tool
from ..models.linkedin_post import LinkedInPost

def build_agent(
    llm: ChatOpenAI,
    system_prompt: str,
    post_runner: Callable[[str], LinkedInPost] | None = None,
) -> CompiledStateGraph:
    tools = [get_current_date, multiply, read_skill, build_post_tool(llm, system_prompt, post_runner)]
    llm_with_tools = llm.bind_tools(tools)
    instructions = SystemMessage(content=f"""{system_prompt}

# Available skills

- create_post: Write entertaining LinkedIn posts with a critical, ironic, or sarcastic tone.

For LinkedIn post requests, call create_post with the topic and all relevant constraints
from the conversation. This tool loads the skill on demand and validates its output.
If the topic is missing, ask the user for it before calling create_post.
Call create_post by itself, without other tool calls in the same response.
Use read_skill when asked to inspect the skill instructions.
If its instructions are already in the conversation, reuse them.
""")

    # MessagesState merges each node's message updates into the conversation.
    def chatbot(state: MessagesState) -> MessagesState:
        reply = llm_with_tools.invoke(
            [instructions, *state["messages"]], config={"run_name": "generate-chat-response"}
        )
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
