<!-- Responsibility: Document architecture, workflow routing, state, and module responsibilities. -->

# Architecture

## Overview

The application is a local Python CLI using LangChain to call LM Studio and
LangGraph to orchestrate conversation and tool execution. The chat model chooses
whether to answer directly or request a tool. Python and the graph execute that
request and determine the next node.

Post generation uses a dedicated writer/reviewer subworkflow with user-selected
revisions. The CLI displays each draft and collects approval for individual changes.

## Implemented chat workflow

```mermaid
flowchart TD
    Start([Start]) --> Chat[Chat model]
    Chat --> Decision{Tool calls?}
    Decision -->|No| End([End turn])
    Decision -->|Yes| Tools[ToolNode executes Python tools]
    Tools --> Result{Successful create_post result?}
    Result -->|No| Chat
    Result -->|Yes| Post[post_response preserves validated JSON]
    Post --> End
    End --> CLI[CLI displays new messages]
```

At startup, `integrations/lm_studio_client.py` sends exactly `What is your name?` and
prints the reply. After this check succeeds, `interfaces/chat_cli.py` builds the graph
and accepts user questions.

`workflows/chat_workflow.py` defines three nodes.

- `chatbot` sends the system prompt and conversation to the tool-enabled model.
- `tools` uses LangGraph's `ToolNode` to execute requested Python functions.
- `post_response` creates the final assistant message from a successful post
  result and marks it for structured rendering.

`tools_condition` routes a tool request to `tools` or ends a direct-answer turn.
After tool execution, `after_tools` returns ordinary results to `chatbot` or
routes a successful post to `post_response`.

## Tools in place

| Tool | Input | Responsibility |
| --- | --- | --- |
| `get_current_date` | None | Return the computer's current local date. |
| `multiply` | Integers `a`, `b` | Return their product. |
| `read_skill` | Skill `name` | Return an allowed skill's Markdown instructions. |
| `create_post` | A `request` containing topic and constraints | Launch the interactive post workflow and return accepted post JSON. |

`tools/post_creation_tool.py` builds the post tool with the configured model and system prompt.
The chat model supplies its request argument. The CLI injects a post runner that
executes the writer/reviewer graph and handles its human review interrupts.
Programmatic callers can supply a different runner. Without a runner, the tool
retains single-pass post generation.

## Skills and structured posts

The system prompt includes the `create_post` skill name, description, and routing
instructions. `repositories/skill_repository.py` reads
`skills/create_post/SKILL.md` and `skills/assess_post/SKILL.md` on demand and
restricts access to those supported names.

`services/post_writer.py` loads that skill for each post request. It supplies the base
system prompt, skill instructions, and request to the local model using
`with_structured_output(LinkedInPost, method="json_schema")`.

`models/linkedin_post.py` defines the Pydantic output contract.

| Field | Validation |
| --- | --- |
| `headline` | Nonempty text |
| `subheadline` | Nonempty text |
| `body` | Nonempty text |
| `closing_question` | Nonempty text |
| `hashtags` | Up to five strings starting with `#`, containing no spaces or additional `#` characters |

The skill guides tone, curiosity, humor, and editorial structure. Pydantic checks
the output's data structure and constraints. Editorial quality requires review.

The CLI prints tool calls and results for inspection. For the final post, it
parses the JSON into `LinkedInPost` and renders paragraphs, a bold blue headline,
and dark yellow hashtags. Redirected output and `NO_COLOR` use plain text.

## Conversation state

LangGraph's `MessagesState` accumulates messages within a turn. The CLI keeps
completed turns in memory and supplies them with each new question. Model calls
send their applicable system instructions and messages with every inference.

The writer receives the request assembled by the chat model, together with its
system and skill instructions. Completed posts enter the chat history. Skill
text explicitly retrieved through `read_skill` also remains in that history.

History lasts for the CLI session. Failed turns are excluded from subsequent
conversation history. Request, validation, and recursion errors are reported by
the CLI so the user can enter another question.

## Interactive writer/reviewer subworkflow

The existing `create_post` tool hands control to a dedicated LangGraph workflow.
Writer and reviewer nodes use separate skills and Pydantic schemas while sharing
the same local LLM. The CLI drives this workflow and its human review interrupts.

```mermaid
flowchart TD
    Chat[Chat graph] --> Tool[create_post tool]
    Tool --> Writer
    subgraph Posts[Interactive post workflow]
        Writer[Writer generates or revises post] --> Display[CLI immediately displays formatted draft]
        Display --> Reviewer[Reviewer assesses draft]
        Reviewer --> Assessment[CLI displays numbered improvements]
        Assessment --> Select{User selection}
        Select -->|Comma-separated numbers| Writer
        Select -->|n or no improvements| Final[Accept current post]
    end
    Final --> Response[Return accepted post to chat graph]
```

During initial writing, a spinner shows **Drafting the post ...**; revisions show
**Applying suggestions to the post ...**.
After every writer call, the CLI prints the post. A spinner with
**Assessment in progress…** appears while the reviewer runs. The CLI then shows
each improvement with its field, referenced passage, and suggested change.

The prompt accepts comma-separated item numbers, such as `1,3,5`, or `n` to
finish. Invalid, empty, or out-of-range selections prompt again. Duplicate
numbers are applied once. An empty assessment accepts the current post.

The workflow pauses with a LangGraph interrupt while awaiting selection. An
in-memory checkpointer retains the original request, current post, assessment,
and selected improvements. Only selected improvements, the prior post, and the
original request are supplied to the next writer inference. The revised post
is displayed and assessed again. The user controls the number of revisions.

`models/post_assessment.py` defines `PostImprovement` with `field`,
`reference_text`, and `improvement`, and `PostAssessment` with an improvement
list. `services/post_reviewer.py` loads the assessment skill and requests structured
review output. `workflows/post_revision_workflow.py` owns writer, reviewer, and selection routing.
`interfaces/post_review_console.py` owns rendering, progress indication, and input parsing.
Tool results and the accepted final post remain available in the chat history.

## Optional Langfuse tracing

Langfuse provides a separate browser dashboard for inspecting a request's graph
steps, tools, model inputs and outputs, latency, and errors. It complements the
CLI's progress messages. Inference continues to use LM Studio.

Tracing is opt-in through `LANGFUSE_TRACING_ENABLED=true`, with project keys in
`LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY`. `LANGFUSE_BASE_URL` defaults to
`http://localhost:3000` for a self-hosted instance. Traces contain conversation
content and skill prompts; configuring a remote URL sends that data there.

`integrations/langfuse_tracing.py` defines a `Tracing` object owning client setup,
callbacks, turn and human-selection spans, and flushing on shutdown. Startup
creates this object and passes it explicitly to the CLI and post runner; there
is no module-global tracing client. Disabled tracing uses the same object with
an empty callback list and no client. `integrations/trace_masking.py` contains
the separate credential-redaction hook. Each chat turn has a
named root span with the user's current question and the final assistant output;
a generated session ID groups turns from one CLI process. Root attributes
propagate the session and `local-ai-agent`/`cli` tags to nested observations. LangChain
propagates callbacks into tools, nested post graphs, and their model calls.
Post graph resumes stay under the enclosing chat turn. A human-selection span
records the selected zero-based improvement indices and includes time spent
waiting for input, with the assessment as input. Model calls have stable names:
`generate-chat-response`, `draft-post`, `revise-post`, and `assess-post`.
The standalone startup connection check remains untraced.

SDK imports happen only after environment loading and the successful startup
probe. The `mask_otel_spans` export hook redacts exact configured Langfuse and
LM Studio secret-key values in string span attributes. It does not detect
arbitrary personal data in conversation content. The integration follows the
[official Langfuse skill](https://github.com/langfuse/skills/tree/main/skills/langfuse)
and [tracing best practices](https://langfuse.com/docs/observability/best-practices).

Without tracing enabled, no Langfuse client is initialized. An authenticated
startup probe also runs before initializing the SDK. If it fails, the CLI prints one
notice and continues without tracing for that process. The probe uses a
3-second HTTP timeout without retries. Later server outages are not monitored.
Tracing does not persist conversations or graph checkpoints and does not replace evaluations.
Token usage depends on what LM Studio reports. Run a self-hosted server using
the [official Docker Compose deployment](https://langfuse.com/self-hosting/deployment/docker-compose),
create a project in its web UI, and configure its API keys in the shell.

### Learning-project assessment (2026-11-23)

The current integration is sufficient for a practical Langfuse observability
demo. The goal is hands-on experience and an explainable CV example, rather
than commercial production hardening. The assessment used the official Langfuse
skill and tracing guidance linked above.

| Area | Finding |
| --- | --- |
| Trace scope and sessions | One trace per chat turn, grouped by CLI conversation session. |
| Workflow visibility | Nested model calls, tools, drafts, reviews, revisions, and human selections are captured. |
| Inputs and outputs | The root shows the current question and final answer; nested calls retain the model's actual context. |
| Model and token usage | Confirmed in the earlier live audit against LM Studio and Langfuse. |
| Configuration | Project-local `.env`, opt-in tracing, and a startup fallback suit local development. |
| Secret handling | Exact configured credentials are masked; arbitrary personal data remains visible. |
| Verification | Eight automated tests pass, covering lifecycle, startup failures, explicit CLI/post-runner wiring, nesting, sessions, root input/output, error status, masking, and generation names. |

Live tracing has confirmed delivery, session grouping, nesting, model details,
and token usage. The final generation-name correction is covered by an offline
regression test; its subsequent live verification was interrupted.

The reviewer is application logic whose assessment is traced. It does not yet
produce Langfuse scores or experiment results. This demonstrates observability,
but leaves evaluation and prompt management as useful learning opportunities.
Post trace durations include time waiting for human selections; use individual
generation durations when comparing model speed.

Recommended next steps, in order:

1. **Dataset and experiment:** use 5–10 representative requests to compare two
   prompt versions and assess whether the change improves results.
2. **One managed prompt:** move the reviewer prompt into Langfuse and link its
   version to generations. Keep the other Markdown skills in place.
3. **A quality score:** collect an explicit user rating. Accepting a draft means
   workflow completion and should not automatically count as a positive rating.

These are recommendations, not implemented features. Tracing plus one small
prompt-comparison experiment would provide a strong demonstration. Exhaustive
masking, automatic reconnection, elaborate dashboards, and production
infrastructure are lower priorities for this project's scope.

## Module responsibilities

All paths below are relative to `local_ai_agent/`.

- `system_prompt.py` defines `DEFAULT_SYSTEM_PROMPT`, used unless `AGENT_SYSTEM_PROMPT` is set.
- `interfaces/` handles CLI interaction and rendering.
- `workflows/` defines LangGraph nodes and routing.
- `tools/` exposes operations to the chat model.
- `services/` performs post generation.
- `models/` defines validated data contracts.
- `repositories/` reads skill assets.
- `integrations/` connects to the local LM Studio endpoint.
- `skills/` holds reusable Markdown instructions.

Run the application from the repository root with
`.venv/bin/python -m local_ai_agent`. The root `main.py` is also an entry point.
