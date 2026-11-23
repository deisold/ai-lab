"""Responsibility: Define validated review findings with references and revision instructions."""

from typing import Literal

from pydantic import BaseModel, Field

from .linkedin_post import NonEmptyText


class PostImprovement(BaseModel):
    field: Literal["headline", "subheadline", "body", "closing_question", "hashtags"]
    reference_text: NonEmptyText = Field(description="Exact passage from the current post")
    improvement: NonEmptyText = Field(description="Specific, actionable revision instruction")


class PostAssessment(BaseModel):
    improvements: list[PostImprovement] = Field(description="Useful improvements, or an empty list")
