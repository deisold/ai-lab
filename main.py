"""Run the connection test, then start an interactive conversation."""

import argparse
import os

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langgraph.graph.state import CompiledStateGraph

from agent import DEFAULT_SYSTEM_PROMPT, build_agent
from lm_studio import connect


def print_message(message: BaseMessage) -> None:
    if isinstance(message, ToolMessage):
        print(f"Tool result [{message.name}]: {message.content}")
    elif isinstance(message, AIMessage):
        if message.tool_calls:
            print("Tool calls:", message.tool_calls)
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
        result = agent.invoke({"messages": messages})
        for message in result["messages"][len(messages):]:
            print_message(message)
        history = result["messages"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Run only the connection test.")
    args = parser.parse_args()

    llm = connect()
    if args.check:
        return

    prompt = os.getenv("AGENT_SYSTEM_PROMPT", DEFAULT_SYSTEM_PROMPT)
    run_cli(build_agent(llm, prompt))


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print()
