"""Responsibility: Assess a draft using the reviewer skill and return structured improvements."""

from langchain_core.messages import SystemMessage
from langchain_openai import ChatOpenAI

from ..models.post_assessment import PostAssessment
from ..models.linkedin_post import LinkedInPost
from ..repositories.skill_repository import load_skill


def assess_post(llm: ChatOpenAI, request: str, post: LinkedInPost) -> PostAssessment:
    reviewer = llm.with_structured_output(PostAssessment, method="json_schema")
    reviewer.first = reviewer.first.with_config(run_name="assess-post")
    return reviewer.invoke([
        SystemMessage(content=load_skill("assess_post")),
        ("user", f"Original request:\n{request}\n\nCurrent post:\n{post.model_dump_json()}"),
    ], config={"run_name": "generate-structured-assessment"})
