"""Build the Conversation Agent graph around the model-provider interface.

Allow one model-directed search per turn and return only the checked final
answer. The parent graph owns conversation memory."""

import json
import re
from collections.abc import Sequence

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
# LangGraph ships inline annotations but no py.typed marker for this namespace.
from langgraph.graph import END, START, MessagesState  # pyright: ignore[reportMissingTypeStubs]
from langgraph.graph.state import CompiledStateGraph, StateGraph  # pyright: ignore[reportMissingTypeStubs]
from ..models.knowledge_search_request import KNOWLEDGE_SEARCH_TOOL, KnowledgeSearchRequest
from ..ports.llm_provider import LLMProvider
from ..ports.retrieval_service_protocol import RetrievalServiceProtocol
from .message_update import MessageUpdate
from .state import final_answer

ConversationGraph = CompiledStateGraph[MessagesState, None, MessagesState, MessagesState]

_CITATION = re.compile(r"[ \t]*\[([0-9]+(?:[ \t]*,[ \t]*[0-9]+)*)\]")
_INSUFFICIENT_EVIDENCE = "I couldn't find enough information in the saved documents to answer that."


def _answer_from_knowledge(
    provider: LLMProvider,
    retrieval: RetrievalServiceProtocol,
    messages: Sequence[BaseMessage],
    decision: AIMessage,
) -> AIMessage:
    if decision.invalid_tool_calls or len(decision.tool_calls) != 1:
        raise ValueError("Expected one valid knowledge search call")
    call = decision.tool_calls[0]
    call_id = call["id"]
    if call["name"] != KNOWLEDGE_SEARCH_TOOL or call_id is None:
        raise ValueError("Unexpected conversation tool call")

    request = KnowledgeSearchRequest.model_validate(call["args"])
    passages = retrieval.search(request=request)
    if not passages:
        return AIMessage(content=_INSUFFICIENT_EVIDENCE)

    tool_result = ToolMessage(
        content=json.dumps([
            {"citation": index, "text": passage.text}
            for index, passage in enumerate(passages, start=1)
        ], ensure_ascii=False),
        tool_call_id=call_id,
        name=KNOWLEDGE_SEARCH_TOOL,
    )
    evidence_messages = [*messages, decision, tool_result]
    answer = final_answer([provider.reply(evidence_messages)])
    text = _validated_answer_text(answer.text, len(passages))
    if text:
        return AIMessage(content=text)

    retry = HumanMessage(content=(
        "Answer the original question using the retrieved passages. Keep the answer concise "
        "and support factual claims with the provided passage numbers in brackets, such as [1]."
    ))
    answer = final_answer([provider.reply([*evidence_messages, retry])])
    text = _validated_answer_text(answer.text, len(passages))
    return AIMessage(content=text or "I found saved passages but couldn't verify the generated answer against them.")


def _validated_answer_text(text: str, passage_count: int) -> str:
    references = [
        number.strip()
        for group in _CITATION.findall(text)
        for number in group.split(",")
    ]
    available = {str(number) for number in range(1, passage_count + 1)}
    if not references or any(number not in available for number in references):
        return ""
    return _CITATION.sub("", text).strip()


def build_conversation_graph(
    provider: LLMProvider, instructions: str, retrieval: RetrievalServiceProtocol | None = None,
) -> ConversationGraph:
    def respond(state: MessagesState) -> MessageUpdate:
        messages = [SystemMessage(content=instructions), *state["messages"]]
        if retrieval is None:
            return {"messages": [final_answer([provider.reply(messages)])]}
        answer = provider.reply(messages, allow_knowledge_search=True)
        if answer.tool_calls or answer.invalid_tool_calls:
            answer = _answer_from_knowledge(
                provider=provider, retrieval=retrieval, messages=messages, decision=answer,
            )
        return {"messages": [final_answer([answer])]}

    graph = StateGraph[MessagesState, None, MessagesState, MessagesState](MessagesState)
    # Upstream optional cache/error-handler generics are incomplete; node types are checked.
    graph.add_node("respond", respond)  # pyright: ignore[reportUnknownMemberType]
    graph.add_edge(START, "respond")
    graph.add_edge("respond", END)
    # Upstream optional cache/checkpointer generics are incomplete.
    return graph.compile(checkpointer=False)  # pyright: ignore[reportUnknownMemberType]
