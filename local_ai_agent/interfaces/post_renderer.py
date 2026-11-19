"""Responsibility: Render validated posts with terminal colors and readable paragraphs."""

import os
import sys

from ..models.linkedin_post import LinkedInPost


def print_post(post: LinkedInPost) -> None:
    use_color = sys.stdout.isatty() and "NO_COLOR" not in os.environ
    headline = post.headline
    if use_color:
        headline = f"\033[1;34m{headline}\033[0m"
    sections = [headline, post.subheadline, post.body, post.closing_question]
    if post.hashtags:
        hashtags = " ".join(post.hashtags)
        if use_color:
            hashtags = f"\033[33m{hashtags}\033[0m"
        sections.append(hashtags)
    print("\nAgent:\n" + "\n\n".join(sections))
