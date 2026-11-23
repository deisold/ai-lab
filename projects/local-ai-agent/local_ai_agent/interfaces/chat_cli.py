"""Responsibility: Check connectivity, run chat, retain history, and dispatch console output."""

import argparse
from functools import partial
import os
import sys

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.exceptions import OutputParserException
from langgraph.errors import GraphRecursionError
from langgraph.graph.state import CompiledStateGraph
from openai import APIError
from pydantic import ValidationError

from ..system_prompt import DEFAULT_SYSTEM_PROMPT
from ..workflows.chat_workflow import build_agent
from ..integrations.lm_studio_client import connect
from ..models.linkedin_post import LinkedInPost
from .post_renderer import print_post
from .post_review_console import run_post_workflow


def print_message(message: BaseMessage) -> None:
    if isinstance(message, ToolMessage):
        print(f"Tool result [{message.name}]: {message.content}")
    elif isinstance(message, AIMessage):
        if message.tool_calls:
            print("Tool calls:", message.tool_calls)
        elif message.additional_kwargs.get("output_type") == "linkedin_post":
            print_post(LinkedInPost.model_validate_json(message.content))
        else:
            print("Agent:", message.content)


def run_cli(agent: CompiledStateGraph) -> None:
    history: list[BaseMessage] = []
    print("Enter a question, or type quit to exit.")

    while True:
        question = input("\nYou: ").strip()
        if question.lower() in {"quit", "exit"}:
            return
        if not question:
            continue

        messages = [*history, HumanMessage(content=question)]
        try:
            result = agent.invoke({"messages": messages}, config={"recursion_limit": 20})
        except (APIError, OutputParserException, ValidationError, GraphRecursionError) as error:
            print(f"Request failed: {error}", file=sys.stderr)
            continue
        for message in result["messages"][len(messages):]:
            print_message(message)
        history = result["messages"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Run only the connection test.")
    args = parser.parse_args()

    try:
        llm = connect()
    except (APIError, ValueError) as error:
        print(f"LM Studio connection check failed: {error}", file=sys.stderr)
        return 1
    if args.check:
        return 0

    prompt = os.getenv("AGENT_SYSTEM_PROMPT", DEFAULT_SYSTEM_PROMPT)
    post_runner = partial(run_post_workflow, llm, prompt)
    run_cli(build_agent(llm, prompt, post_runner))
    return 0


