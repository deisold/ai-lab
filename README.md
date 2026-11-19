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
disable color. The tool trace still prints the raw JSON for inspection. The skill
text is read afresh for each post. Instructions explicitly loaded with
`read_skill` remain in conversation history.

Your loaded model and LM Studio server must support JSON-schema structured output.
Schema validation checks structure. Editorial qualities such as irony and
curiosity still depend on the model's writing.

## Review and revise interactively

Initial writing and each revision show a `Drafting the post ...` spinner.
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
