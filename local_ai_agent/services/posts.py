"""Generate and validate a LinkedIn post using the local model."""

from langchain_core.messages import SystemMessage
from langchain_openai import ChatOpenAI

from ..models.post import LinkedInPost
from ..repositories.skills import load_skill


def create_post(llm: ChatOpenAI, system_prompt: str, request: str) -> LinkedInPost:
    skill = load_skill("create_post")
    writer = llm.with_structured_output(LinkedInPost, method="json_schema")
    return writer.invoke([
        SystemMessage(content=f"{system_prompt}\n\n{skill}"),
        ("user", request),
    ])
