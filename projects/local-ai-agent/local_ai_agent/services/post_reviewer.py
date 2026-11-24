"""Responsibility: Assess a draft using the reviewer skill and return structured improvements."""

from langchain_core.messages import SystemMessage
from langchain_core.runnables import RunnableSequence
from langchain_openai import ChatOpenAI

from ..models.post_assessment import PostAssessment
from ..models.linkedin_post import LinkedInPost
from ..repositories.skill_repository import load_skill


def assess_post(llm: ChatOpenAI, request: str, post: LinkedInPost) -> PostAssessment:
    reviewer = llm.with_structured_output(PostAssessment, method="json_schema")
    if not isinstance(reviewer, RunnableSequence):
        raise TypeError("Expected a model-and-parser sequence for structured assessment output.")
    reviewer.first = reviewer.first.with_config(run_name="assess-post")
    return PostAssessment.model_validate(reviewer.invoke([
        SystemMessage(content=load_skill("assess_post")),
        ("user", f"Original request:\n{request}\n\nCurrent post:\n{post.model_dump_json()}"),
    ], config={"run_name": "generate-structured-assessment"}))
