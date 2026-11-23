# Repository Guidelines

## Project Structure & Module Organization

This is a terminal application using Python 3.10+, LangChain, LangGraph, and Pydantic. Source files live in the `local_ai_agent/` package.

- `main.py` and `local_ai_agent/__main__.py` launch the CLI.
- `interfaces/` handles chat input, conversation history, post rendering, review selection, and progress indicators.
- `integrations/lm_studio_client.py` creates the chat model and runs the connection test.
- `workflows/` defines chat/tool routing and the writer/reviewer revision graph.
- `services/` generates and reviews posts using structured model output.
- `models/` defines validated post and assessment contracts.
- `tools/` exposes date lookup, multiplication, skill reading, and post creation to the chat model.
- `repositories/skill_repository.py` loads supported Markdown skills from `skills/`.
- `system_prompt.py` defines the default system instructions.
- `requirements.txt` lists dependencies. `README.md` documents setup.

Package paths above are relative to `local_ai_agent/`. There is currently no test directory. Keep the module structure small and focused.

## Setup & Development Commands

Create an environment and install dependencies:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Run these commands from the repository root:

- `.venv/bin/python -m local_ai_agent --check` sends exactly `What is your name?` and prints the response.
- `.venv/bin/python -m local_ai_agent` checks the connection, then starts the interactive agent.
- `.venv/bin/python -m pip check` checks dependency compatibility.
- `.venv/bin/python -c "import main; from local_ai_agent.workflows.chat_workflow import build_agent; from local_ai_agent.workflows.post_revision_workflow import build_post_workflow"` verifies entry-point and workflow imports without contacting the model.

`main.py` remains supported as an alternative entry point. Internal modules use package-relative imports; launch through an entry point rather than executing them directly.

## Coding Style & Naming Conventions

Use four-space indentation, Python type hints, snake_case functions and variables, and UPPER_CASE constants. Give tools concise docstrings describing their purpose to the model.

Keep control flow readable and functions focused. Reuse LangGraph primitives such as `MessagesState`, `ToolNode`, and `tools_condition`. Comment state updates and routing decisions. No formatter or linter is configured.

Keep terminal interaction in `interfaces/`, orchestration in `workflows/`, and model operations in `services/`. Preserve Pydantic validation and the direct return of validated post JSON from the post tool. Load skill instructions on demand through the repository.

## Testing Guidelines

No automated test framework or coverage target is configured. Verify changes through the connection check and CLI. Try a direct question, request today's date and `17 times 24`, then ask `Double the result`. Confirm tool calls, tool results, final responses, and conversation history.

For post workflow changes, request a LinkedIn post and confirm that each draft appears before its assessment. Select numbered improvements (for example `1,3`), verify a revised draft is reviewed again, and enter `n` to accept. Invalid selections must prompt again; duplicate numbers apply once. An empty assessment accepts automatically. Confirm the accepted post returns to chat and remains in conversation history.

The post revision graph uses in-memory checkpoints for human selection interrupts; the chat graph has no checkpointer. Sessions do not survive process restarts. Failed chat turns must remain excluded from conversation history. If LM Studio is unavailable, report which live checks could not run.

If adding automated tests, place them in `tests/test_<module>.py` and document their runner.

## Commit & Pull Request Guidelines

Use short, imperative commit subjects such as `Simplify CLI output`. Describe the change, relevant issue, and verification performed in pull requests. Include terminal output when changing observable agent behavior.

## Local Model Configuration

The URL `http://localhost:1235/v1` and model `gemma-4-e4b-it-heretic` are hardcoded in `local_ai_agent/integrations/lm_studio_client.py`. Run LM Studio with that model loaded. The model and server must support tool calling and JSON-schema structured output. `LM_STUDIO_MODEL` is not currently supported.

Keep inference local. Use `LM_STUDIO_API_KEY` for local authentication and `AGENT_SYSTEM_PROMPT` for prompt overrides. Every CLI startup performs the standalone connection test before building the agent. Keep credentials out of commits.
