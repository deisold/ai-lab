<!-- Responsibility: Explain setup, startup, project structure, and interactive usage. -->

# Local LM Studio agent

Use Python 3.10 or newer. Load a model with tool calling support in LM Studio and start its local server. Copy the loaded model's identifier from LM Studio.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m local_ai_agent --check
python -m local_ai_agent
```

The server URL `http://localhost:1235/v1` and model `gemma-4-e4b-it-heretic` are currently hardcoded in `local_ai_agent/integrations/lm_studio_client.py`. If local authentication is enabled, set `LM_STUDIO_API_KEY`. Set `AGENT_SYSTEM_PROMPT` to replace the default instructions.

Every startup sends the standalone message `What is your name?` and prints the response before building the graph. The CLI remembers completed conversation turns in memory. After each turn completes, it prints tool calls, tool results, and the final response.

Try `What's today's date, and what is 17 times 24?`, followed by `Double the result.` Type `quit` or press Ctrl+D to exit.

## Project structure

For development, install the type checker and run the full codebase checks from
this project's root:

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/pyright --pythonpath .venv/bin/python main.py local_ai_agent tests
.venv/bin/python -m unittest discover -s tests -v
```

The type check covers both entry points, the application package, and tests.
It requires no running model or Langfuse server. These commands also avoid
depending on the editor's selected interpreter.

```text
local_ai_agent/
  __main__.py                           # Module entry point
  system_prompt.py                      # Default system instructions
  interfaces/
    chat_cli.py                         # Chat input, history, and output
    post_review_console.py              # Draft review and revision selection
    post_renderer.py                    # Formatted post output
    terminal_progress.py                # Animated progress indicators
  workflows/
    chat_workflow.py                    # Chat and tool routing
    post_revision_workflow.py           # Writer, reviewer, and human selection
  services/
    post_writer.py                      # Structured generation and revision
    post_reviewer.py                    # Structured editorial assessment
  models/
    linkedin_post.py                    # Post output contract
    post_assessment.py                  # Review output contract
  repositories/skill_repository.py      # Markdown skill storage access
  integrations/lm_studio_client.py      # Model connection and smoke test
  tools/
    utility_tools.py                    # Date and multiplication
    skill_reader_tool.py                # Skill inspection
    post_creation_tool.py               # Post workflow handoff
  skills/create_post/SKILL.md
  skills/assess_post/SKILL.md
main.py                                 # Original script entry point
requirements.txt
```

The CLI coordinates input and output. The workflow orchestrates tools, which
delegate post generation to the service. The service uses the post model for
validation and the skill repository to read instructions. The repository also
serves the skill-reading tool. The LM Studio integration owns model connection
and the startup check.

Run commands from the repository root. `python main.py` remains available.
In your editor, run the root `main.py` or configure the module `local_ai_agent`.
Internal modules use package-relative imports and should be launched through
these entry points.

For VS Code/Pylance, select this project's `.venv/bin/python` using
**Python: Select Interpreter**.

Startup connection failures print an error and exit with status 1. Model request,
validation, and graph recursion errors during a conversation print an error and
allow another question. Failed turns are excluded from the conversation history.

## Try the create_post skill

Start the CLI and enter, for example:

```text
Use create_post to write a LinkedIn post about companies replacing customer support with AI chatbots.
```

The instructions live in `local_ai_agent/skills/create_post/SKILL.md`. The system prompt lists
only the skill's name and description. For writing, the model calls `create_post`,
which launches the interactive post workflow in the CLI. Writer and reviewer
load their skills on demand and use LangChain's `with_structured_output` and
LM Studio's JSON-schema response format.
The model can also call `read_skill` to inspect the instructions.

`local_ai_agent/models/linkedin_post.py` defines the Pydantic `LinkedInPost` schema. Output contains `headline`,
`subheadline`, `body`, `closing_question`, and `hashtags`. Python validates
nonempty text fields, hashtag syntax, and the five-hashtag limit. Validated JSON
is retained in conversation history. The CLI parses the final post and displays
its headline in bold blue, followed by the subheadline, body paragraphs, closing
question, and dark yellow hashtags. Redirected output uses plain text. Set `NO_COLOR` to
disable color. The CLI hides the `create_post` tool call and raw JSON result;
the validated JSON remains in conversation history and enabled Langfuse traces. The skill
text is read afresh for each post. Instructions explicitly loaded with
`read_skill` remain in conversation history.

Your loaded model and LM Studio server must support JSON-schema structured output.
Schema validation checks structure. Editorial qualities such as irony and
curiosity still depend on the model's writing.

## Review and revise interactively

Initial writing shows a `Drafting the post ...` spinner; revisions show
`Applying suggestions to the post ...`.
Every generated draft appears immediately, followed by an
`Assessment in progress…` spinner. The reviewer returns a numbered list of
improvements, each showing the affected field, reference text, and suggested change.
Enter `1,3` to apply those improvements or `n` to accept the current draft and
return to chat. Invalid selections prompt again, and duplicate numbers are
applied once. Only selected feedback, the prior draft, and the original request
reach the revision writer. Every revision is displayed and reviewed again.
An empty assessment accepts the post automatically.

The spinner animates in interactive terminals. Redirected output shows a plain
status line. Review state is checkpointed in memory for the selection interrupt.
The CLI wires this interaction into the `create_post` tool. Programmatic callers
of `build_agent` can inject their own `post_runner`; without one, the tool keeps
its single-pass generation behavior.

## Optional Langfuse dashboard

Langfuse adds a separate web UI for inspecting chat turns, tool execution,
writer/reviewer calls, prompts, outputs, latency, and errors. CLI output stays
the same. Tracing is disabled by default; inference always uses local LM Studio.

1. Start a self-hosted Langfuse instance using the
   [official Docker Compose guide](https://langfuse.com/self-hosting/deployment/docker-compose).
2. Open `http://localhost:3000`, create an account and project, and create project API keys.
3. Export the configuration in the shell where you start the CLI:

```bash
export LANGFUSE_TRACING_ENABLED=true
export LANGFUSE_BASE_URL=http://localhost:3000
export LANGFUSE_PUBLIC_KEY='pk-lf-your-project-key'
export LANGFUSE_SECRET_KEY='sk-lf-your-project-key'
.venv/bin/python -m local_ai_agent
```

Alternatively, copy `.env.example` to `.env` in this project's root, enter the
project keys, and set `LANGFUSE_TRACING_ENABLED=true`. Both CLI entry points load
that file automatically, regardless of the working directory. Exported shell
variables take precedence over `.env` values. The real `.env` file is ignored
by Git; only the placeholder template should be committed. Both project keys
are required when tracing is enabled. The URL defaults to `http://localhost:3000`.

Ask for `17 times 24`, then request a LinkedIn post and apply a suggestion.
In Langfuse's Traces view, inspect the `chat-turn` entries and their nested model,
tool, writer, reviewer, and `human-selection` steps. Turns share a session ID
for the current CLI process. Resumed post graph runs belong to the enclosing
chat trace. Each root trace shows the current question and final answer; nested
steps retain the full context supplied to the model. Stable generation names
identify `generate-chat-response`, `draft-post`, `revise-post`, and `assess-post`.
The chat workflow is typed as an agent; model calls and tools use the framework
integration's generation and tool types. Selection spans include the assessment,
the user's waiting time, and selected
zero-based indices. Token usage is available only if LM Studio reports it.
Queued traces are flushed when the CLI exits, including EOF and Ctrl+C.
The standalone startup connection check and `--check` are untraced.

Traces include conversation history, prompts, and generated text. Use a local
Langfuse instance to keep this data local; a remote `LANGFUSE_BASE_URL` sends it
to that server. Set `LANGFUSE_TRACING_ENABLED=false` to disable tracing.
Tracing does not make conversations survive restarts.

The SDK is imported after environment loading and the startup probe. An export
mask redacts the configured `LANGFUSE_SECRET_KEY` and `LM_STUDIO_API_KEY` from
string span attributes, including recorded prompts and errors. This is exact
credential masking, not general personal-data detection; conversation content
otherwise remains visible. Tracing uses Langfuse Python SDK 5.2.0 (the current
version verified during implementation), within the declared `>=5,<6` range.

When tracing is enabled, startup checks access to the configured Langfuse
project before initializing the tracing SDK (3-second HTTP timeout, no retries).
If the server is unavailable or rejects the keys, the CLI prints one notice and
continues with tracing disabled for that run. Restart the CLI after starting
Langfuse to enable tracing again. This check does not monitor later outages.

### Verify the integration

Run `.venv/bin/python -m unittest discover -s tests -v`. The tracing tests use an
in-memory exporter and mocked post generation, so they need neither LM Studio
nor Langfuse. They verify disabled tracing, missing keys, shutdown on interrupt,
and a revision loop whose nested graph and selection spans share one trace.
They also check per-turn root input/output, session grouping, error status,
and credential masking before export.
For end-to-end verification, start both local servers and follow the example
above, then confirm the traces appear in the dashboard.
