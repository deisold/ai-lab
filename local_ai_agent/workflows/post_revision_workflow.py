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


class PostState(TypedDict, total=False):
    request: str
    post: LinkedInPost
    assessment: PostAssessment
    selected: list[PostImprovement]


def build_post_workflow(llm: ChatOpenAI, system_prompt: str) -> CompiledStateGraph:
    def writer(state: PostState) -> PostState:
        post = create_post(
            llm, system_prompt, state["request"], state.get("post"), state.get("selected")
        )
        return {"post": post, "selected": []}

    def reviewer(state: PostState) -> PostState:
        return {"assessment": assess_post(llm, state["request"], state["post"])}

    def select(state: PostState) -> PostState:
        improvements = state["assessment"].improvements
        if not improvements:
            return {"selected": []}
        # Resume values are zero-based indices validated by the CLI.
        indices = interrupt(state["assessment"].model_dump())
        return {"selected": [improvements[index] for index in indices]}

    def after_selection(state: PostState) -> str:
        return "writer" if state["selected"] else END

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
