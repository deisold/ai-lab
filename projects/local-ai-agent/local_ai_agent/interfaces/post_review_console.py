"""Responsibility: Display drafts and assessments, parse selections, and resume the post workflow."""

from contextlib import ExitStack
from uuid import uuid4

from langchain_openai import ChatOpenAI
from langchain_core.runnables import RunnableConfig
from langgraph.types import Command

from ..models.post_assessment import PostAssessment
from ..models.linkedin_post import LinkedInPost
from ..workflows.post_revision_workflow import build_post_workflow
from ..integrations.langfuse_tracing import Tracing
from .post_renderer import print_post
from .terminal_progress import model_progress


def read_selection(count: int) -> list[int]:
    while True:
        answer = input("\nApply improvements (comma-separated numbers), [n] for done: ").strip()
        if answer.lower() == "n":
            return []
        parts = [part.strip() for part in answer.split(",")]
        if all(part.isascii() and part.isdecimal() for part in parts):
            numbers = list(dict.fromkeys(int(part) for part in parts))
            if all(1 <= number <= count for number in numbers):
                return [number - 1 for number in numbers]
        print(f"Enter numbers from 1 to {count}, such as 1,3, or n to finish.")


def print_assessment(assessment: PostAssessment) -> None:
    if not assessment.improvements:
        print("Assessment complete. No improvements suggested.")
        return
    print("\nSuggested improvements:")
    for number, item in enumerate(assessment.improvements, start=1):
        print(f"\n{number}. {item.field}\n   Reference: {item.reference_text}\n   Improvement: {item.improvement}")


def run_post_workflow(
    llm: ChatOpenAI, system_prompt: str, request: str, *, tracing: Tracing | None = None
) -> LinkedInPost:
    tracing = tracing if tracing is not None else Tracing()
    workflow = build_post_workflow(llm, system_prompt)
    config: RunnableConfig = {"configurable": {"thread_id": uuid4().hex}, "recursion_limit": 100}
    pending = {"request": request}
    drafting = True
    post = None

    while True:
        events = iter(workflow.stream(pending, config=config, stream_mode="updates"))
        interrupted = False
        with ExitStack() as progress:
            if drafting:
                message = (
                    "Drafting the post ..."
                    if post is None
                    else "Applying suggestions to the post ..."
                )
                progress.enter_context(model_progress(message))
            for event in events:
                if "writer" in event:
                    progress.close()
                    post = event["writer"]["post"]
                    print_post(post)
                    progress.enter_context(model_progress("Assessment in progress…"))
                if "reviewer" in event:
                    progress.close()
                    print_assessment(event["reviewer"]["assessment"])
                if "__interrupt__" in event:
                    assessment = PostAssessment.model_validate(event["__interrupt__"][0].value)
                    with tracing.selection() as span:
                        if span is not None:
                            span.update(input=assessment.model_dump())
                        selection = read_selection(len(assessment.improvements))
                        if span is not None:
                            span.update(output={"selected_indices": selection})
                    pending = Command(resume=selection)
                    drafting = bool(selection)
                    interrupted = True
        if interrupted:
            continue
        if post is None:
            raise RuntimeError("Post workflow completed without a draft.")
        return post
