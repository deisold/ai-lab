# Scaffold an AI Lab project

Use this file as instructions when creating a similar project. Example request:
“Follow PROJECT_SCAFFOLD.md to scaffold projects/document-agent for [purpose].”

## Scope and stack

- Create `projects/<project-slug>/`; use `<package_name>` with underscores for Python imports.
- Use the existing ai-lab Git repository. Do not initialize nested Git repositories.
- Target Python 3.12, LangChain Core/OpenAI integration, LangGraph, and Pydantic 2.
- Build a small CLI with local LM Studio inference. Implement the requested domain;
  do not copy the LinkedIn post workflow unless requested.
- Keep infrastructure shared under `infra/`, outside individual projects.

## Layout

```text
projects/<project-slug>/
  main.py                         # Delegates to interfaces.chat_cli.main
  <package_name>/
    __init__.py
    __main__.py                   # Same CLI entry point
    system_prompt.py
    interfaces/                   # Input, history, rendering, progress
    integrations/                 # LM Studio and optional tracing
    workflows/                    # Graph state, nodes, routing
    services/                     # Model calls and domain operations
    models/                       # Pydantic input/output contracts
    tools/                        # Thin model-callable wrappers
    repositories/                 # Restricted skill/data loading
    skills/<skill-name>/SKILL.md   # Domain instructions, loaded on demand
  tests/test_*.py
  requirements.txt
  requirements-dev.txt
  .env.example
  .gitignore
  README.md
  architecture.md
  AGENTS.md
```

Create only directories that contain useful code. The outer folder is the project;
its inner Python package is not another project.

## Implementation rules

- Load the project-root `.env` before constructing clients; shell variables win.
  Ignore `.env`, `.venv`, and caches in Git; commit only placeholder credentials.
- Configure the local model URL, model identifier, and key explicitly. Use
  `SecretStr` for `ChatOpenAI.api_key`. Never silently switch to cloud inference.
- Support `--check`: send exactly `What is your name?`, print the reply, then exit.
  Normal startup runs this check before starting chat.
- Use `MessagesState`, `ToolNode`, and `tools_condition` for chat/tool routing.
  Keep completed turns in history; exclude failed turns.
- Keep terminal I/O out of services and graph nodes. Validate structured model
  output with Pydantic before returning or rendering it.
- Model required state keys accurately. Nodes return partial updates that LangGraph
  merges; optional state must be checked before access. Do not silence type errors.
- Use checkpoints only for workflows needing interrupts. Document whether state
  survives restart. Acceptance must end a revision loop without another model call.
- Keep functions focused, imports package-relative, tools documented, and
  dependencies directly declared. Prefer public framework APIs over manipulating
  generated chain internals. Avoid speculative abstractions and global clients.

## Type safety and contracts

- Use `TypedDict` for graph state and explicit partial node updates. Model required
  keys accurately and check optional keys before access.
- Give graph builders, nodes, application wiring and other functions explicit
  parameter and return types, including test helpers.
- Use Pydantic for validated application inputs and outputs; keep graph updates
  lightweight and typed.
- Run strict type checking on project code and tests. Handle framework typing
  limitations narrowly, with an exact diagnostic and an adjacent explanation.
  Never hide application type errors with `Any`, unchecked casts, blanket ignores
  or globally relaxed checks. Remove framework exceptions when no longer needed.
- Keep interfaces small and purposeful; do not add abstractions solely to satisfy
  the checker.

## Optional Langfuse

Use the official Langfuse skill and current framework-integration docs when adding
tracing. Pass one tracing object explicitly; keep configuration and lifecycle in
`integrations/`. Default tracing off. A failed startup connectivity/auth check must
produce one notice and disable tracing for that run.

Use the shared server, with separate project API keys. Capture one trace per turn,
conversation sessions, readable root input/output, model/tool steps, and reported
usage. Keep secrets out of traces and flush on shutdown. Langfuse instructions
must not enter application prompts. No Docker stack per project.

## Verification and handoff

Create a fresh `.venv` with `python3.12`; never copy another project's environment.
Put runtime dependencies in `requirements.txt`; development requirements include
`-r requirements.txt` and `pyright[nodejs]`. Choose compatible versions from current
official docs and verify installation.

Run from the new project root, replacing `<package_name>`:

```bash
.venv/bin/python -m pip check
.venv/bin/pyright --pythonpath .venv/bin/python main.py <package_name> tests
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m <package_name> --check
```

Require zero type errors and passing meaningful offline tests. Importing modules
must not contact services. Try chat, a tool call, and a follow-up using its result;
check revision acceptance if implemented. Report unavailable live checks honestly.

README must show the exact working directory, setup, start/check commands, and
configuration. Provide an absolute-path `main.py` launch example for running from
any directory. Keep architecture and project-local AGENTS.md short and accurate;
state actual test commands, model settings, and persistence behavior.
