"""Expose post generation as a LangChain tool."""

from langchain_core.tools import BaseTool, tool
from langchain_openai import ChatOpenAI

from ..services.posts import create_post


def build_post_tool(llm: ChatOpenAI, system_prompt: str) -> BaseTool:
    @tool("create_post")
    def write_post(request: str) -> str:
        """Write a structured LinkedIn post. Include the topic and all user constraints in request."""
        return create_post(llm, system_prompt, request).model_dump_json(indent=2)

    return write_post
