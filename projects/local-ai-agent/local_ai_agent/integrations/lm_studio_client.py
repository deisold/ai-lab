"""Responsibility: Configure the local LM Studio model and verify its chat connection."""

import os

from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from pydantic import SecretStr


def connect() -> ChatOpenAI:
    llm = ChatOpenAI(
        base_url="http://localhost:1235/v1",
        api_key=SecretStr(os.getenv("LM_STUDIO_API_KEY", "lm-studio")),
        # model="google/gemma-4-12b",
        model="gemma-4-e4b-it-heretic",
        timeout=120,
        max_retries=0,
    )
    reply = llm.invoke([HumanMessage(content="What is your name?")])
    if not reply.content:
        raise ValueError("The connection test returned an empty response.")
    print(f"Connection test: {reply.content}")
    return llm
