"""Define the normalized input to the Training workflow."""

from typing import TypedDict

from ....models.knowledge_input import KnowledgeInput


class TrainingInput(TypedDict):
    knowledge: KnowledgeInput
