"""Responsibility: Generate or revise structured posts using the writer skill and selected feedback."""

import json

from langchain_core.messages import SystemMessage
from langchain_core.runnables import RunnableSequence
from langchain_openai import ChatOpenAI

from ..models.linkedin_post import LinkedInPost
from ..models.post_assessment import PostImprovement
from ..repositories.skill_repository import load_skill


def create_post(
    llm: ChatOpenAI,
    system_prompt: str,
    request: str,
    prior_post: LinkedInPost | None = None,
    improvements: list[PostImprovement] | None = None,
) -> LinkedInPost:
    skill = load_skill("create_post")
    operation = "revise-post" if prior_post is not None else "draft-post"
    writer = llm.with_structured_output(LinkedInPost, method="json_schema")
    if not isinstance(writer, RunnableSequence):
        raise TypeError("Expected a model-and-parser sequence for structured post output.")
    # The first step calls the model; naming only the sequence names its parent.
    writer.first = writer.first.with_config(run_name=operation)
    messages = [
        SystemMessage(content=f"{system_prompt}\n\n{skill}"),
        ("user", request),
    ]
    if prior_post is not None:
        selected = [item.model_dump() for item in improvements or []]
        messages.append(("user", (
            "Revise the prior post using only the selected improvements below. "
            "Preserve the other content and original requirements.\n\n"
            f"Prior post:\n{prior_post.model_dump_json()}\n\n"
            f"Selected improvements:\n{json.dumps(selected, ensure_ascii=False)}"
        )))
    return LinkedInPost.model_validate(
        writer.invoke(messages, config={"run_name": "generate-structured-post"})
    )
