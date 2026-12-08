"""Build the Conversation Agent graph around the model-provider interface.

Allow one model-directed search per turn and return only the checked final
answer. The parent graph owns conversation memory."""

import json
import re
from collections.abc import Sequence

from langchain_core.messages import AIMessage, BaseMessage, SystemMessage, ToolMessage
# LangGraph ships inline annotations but no py.typed marker for this namespace.
from langgraph.graph import END, START, MessagesState  # pyright: ignore[reportMissingTypeStubs]
from langgraph.graph.state import CompiledStateGraph, StateGraph  # pyright: ignore[reportMissingTypeStubs]
from ..models.knowledge_search_request import KNOWLEDGE_SEARCH_TOOL, KnowledgeSearchRequest
from ..models.retrieved_passage import RetrievedPassage
from ..ports.llm_provider import LLMProvider
from ..ports.retrieval_service_protocol import RetrievalServiceProtocol
from .message_update import MessageUpdate
from .state import final_answer

ConversationGraph = CompiledStateGraph[MessagesState, None, MessagesState, MessagesState]

_CITATION = re.compile(r"\[([0-9]+)\]")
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
    answer = final_answer([provider.reply([*messages, decision, tool_result])])
    return _cite_answer(answer=answer, passages=passages)


def _cite_answer(answer: AIMessage, passages: Sequence[RetrievedPassage]) -> AIMessage:
    references = dict.fromkeys(_CITATION.findall(answer.text))
    available = {str(number): passage for number, passage in enumerate(passages, start=1)}
    if not references or any(number not in available for number in references):
        return AIMessage(content=_INSUFFICIENT_EVIDENCE)

    sources: list[str] = []
    for number in references:
        passage = available[number]
        sources.append(
            f"[{number}] {passage.source_identifier} "
            f"(version {passage.version}, chunk {passage.chunk_index + 1})"
        )
    return AIMessage(content=answer.text.rstrip(), response_metadata={
        "knowledge_sources": "\n".join(sources),
    })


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
