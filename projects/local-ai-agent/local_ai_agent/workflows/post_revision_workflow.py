"""Responsibility: Orchestrate writing, assessment, and checkpointed human revision selection."""

from typing import TypedDict

from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import interrupt

from ..models.post_assessment import PostAssessment, PostImprovement
from ..models.linkedin_post import LinkedInPost
from ..services.post_reviewer import assess_post
from ..services.post_writer import create_post


class PostUpdate(TypedDict, total=False):
    """Partial values returned by graph nodes as the workflow progresses."""

    post: LinkedInPost
    assessment: PostAssessment
    selected: list[PostImprovement]


class PostState(PostUpdate):
    """The request is required; later nodes populate the remaining fields."""

    request: str


def build_post_workflow(llm: ChatOpenAI, system_prompt: str) -> CompiledStateGraph:
    def writer(state: PostState) -> PostUpdate:
        post = create_post(
            llm, system_prompt, state["request"], state.get("post"), state.get("selected")
        )
        return {"post": post, "selected": []}

    def reviewer(state: PostState) -> PostUpdate:
        post = state.get("post")
        if post is None:
            raise RuntimeError("Cannot assess a post before the writer creates it.")
        return {"assessment": assess_post(llm, state["request"], post)}

    def select(state: PostState) -> PostUpdate:
        assessment = state.get("assessment")
        if assessment is None:
            raise RuntimeError("Cannot select improvements before the reviewer assesses the post.")
        improvements = assessment.improvements
        if not improvements:
            return {"selected": []}
        # Resume values are zero-based indices validated by the CLI.
        indices = interrupt(assessment.model_dump())
        return {"selected": [improvements[index] for index in indices]}

    def after_selection(state: PostState) -> str:
        return "writer" if state.get("selected") else END

    graph = StateGraph(PostState)
    graph.add_node("writer", writer)
    graph.add_node("reviewer", reviewer)
    graph.add_node("select", select)
    graph.add_edge(START, "writer")
    graph.add_edge("writer", "reviewer")
    graph.add_edge("reviewer", "select")
    graph.add_conditional_edges("select", after_selection, ["writer", END])
    serializer = JsonPlusSerializer(allowed_msgpack_modules=[
        (LinkedInPost.__module__, LinkedInPost.__name__),
        (PostAssessment.__module__, PostAssessment.__name__),
        (PostImprovement.__module__, PostImprovement.__name__),
    ])
    return graph.compile(checkpointer=InMemorySaver(serde=serializer))
