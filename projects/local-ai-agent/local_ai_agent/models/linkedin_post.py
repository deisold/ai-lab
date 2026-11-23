"""Responsibility: Define and validate the structured LinkedIn post output contract."""

from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

NonEmptyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class LinkedInPost(BaseModel):
    """A LinkedIn post with all required sections."""

    headline: NonEmptyText = Field(description="Compelling, attention-catching headline")
    subheadline: NonEmptyText = Field(description="An unresolved question that sparks curiosity")
    body: NonEmptyText = Field(description="Entertaining post text with short paragraphs")
    closing_question: NonEmptyText = Field(description="An invitation to start a conversation")
    hashtags: list[Annotated[str, StringConstraints(pattern=r"^#[^\s#]+$")]] = Field(
        max_length=5, description="Up to five topic-relevant LinkedIn hashtags"
    )
