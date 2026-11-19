# Repository Guidelines

## Project Structure & Module Organization

This is a terminal application using Python 3.10+, LangChain, and LangGraph. Source files live in the repository root.

- `main.py` handles CLI input, conversation history, and terminal output.
- `lm_studio.py` creates the chat model and runs the connection test.
- `agent.py` defines the system prompt and graph.
- `tools.py` provides the date and multiplication tools.
- `requirements.txt` lists dependencies. `README.md` documents setup.

There are currently no test or asset directories. Keep the module structure small and focused.

## Setup & Development Commands

Create an environment and install dependencies:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Run these commands from the repository root:

- `.venv/bin/python main.py --check` sends exactly `What is your name?` and prints the response.
- `.venv/bin/python main.py` checks the connection, then starts the interactive agent.
- `.venv/bin/python -m pip check` checks dependency compatibility.
- `.venv/bin/python -c "import main, agent, lm_studio, tools"` verifies imports.

## Coding Style & Naming Conventions

Use four-space indentation, Python type hints, snake_case functions and variables, and UPPER_CASE constants. Give tools concise docstrings describing their purpose to the model.

Keep control flow readable and functions focused. Reuse LangGraph primitives such as `MessagesState`, `ToolNode`, and `tools_condition`. Comment state updates and routing decisions. No formatter or linter is configured.

## Testing Guidelines

No automated test framework or coverage target is configured. Verify changes through the connection check and CLI. Try a direct question, request today's date and `17 times 24`, then ask `Double the result`. Confirm tool calls, tool results, final responses, and conversation history.

If adding automated tests, place them in `tests/test_<module>.py` and document their runner.

## Commit & Pull Request Guidelines

The repository has no commits yet. Use short, imperative commit subjects such as `Simplify CLI output`. Describe the change, relevant issue, and verification performed in pull requests. Include terminal output when changing observable agent behavior.

## Local Model Configuration

The URL `http://localhost:1235/v1` and model `google/gemma-4-12b` are hardcoded in `lm_studio.py`. Run LM Studio with that model loaded. Keep inference local. Use `LM_STUDIO_API_KEY` for local authentication and `AGENT_SYSTEM_PROMPT` for prompt overrides. Keep credentials out of commits.
