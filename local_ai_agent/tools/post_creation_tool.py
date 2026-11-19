"""Responsibility: Adapt post generation or an injected post workflow into a chat-callable tool."""

from collections.abc import Callable

from langchain_core.tools import BaseTool, tool
from langchain_openai import ChatOpenAI

from ..services.post_writer import create_post
from ..models.linkedin_post import LinkedInPost


def build_post_tool(
    llm: ChatOpenAI,
    system_prompt: str,
    post_runner: Callable[[str], LinkedInPost] | None = None,
) -> BaseTool:
    @tool("create_post")
    def write_post(request: str) -> str:
        """Write a structured LinkedIn post. Include the topic and all user constraints in request."""
        post = post_runner(request) if post_runner else create_post(llm, system_prompt, request)
        return post.model_dump_json(indent=2)

    return write_post
