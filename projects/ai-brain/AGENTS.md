# Project instructions

Implement only the requested milestone in architecture.md. Project requirements
are concrete; ../../PROJECT_SCAFFOLD.md provides general conventions.

Use Python 3.12 and package-relative imports. Clients use BrainService; keep I/O
out of services and graphs. Configure LM Studio explicitly; never fall back to a
cloud provider. Read project-root .env with shell values taking precedence. Keep
secrets and environments out of Git. Agent instructions live in Markdown.

Step 1 deliberately uses in-memory checkpoints for conversations. No state
survives restart. No concrete skills or tools are shipped. Defer training,
persistence, retrieval, HTTP/web clients, tracing and deployment to their milestones.
The first Step 2 adapter is now available: EmbeddingProvider /
LMStudioEmbeddingProvider supports document embeddings with independent
EMBEDDING_* configuration. It is exposed by bootstrap but not used by /learn yet.
Query embedding remains part of Step 3.

## Documentation

Add a short module docstring to each substantial Python file describing its
responsibility and role in the application. Use Python docstrings, similar in
purpose to KDoc, and keep them accurate as behavior changes. Empty package
markers do not need descriptions. Review existing documentation before adding
new text; class and function docstrings should add useful detail rather than
repeat the module description.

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

Checks from this project root:

```bash
.venv/bin/python -m pip check
.venv/bin/pyright --pythonpath .venv/bin/python main.py ai_brain tests
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m ai_brain --check
```

The live check requires LM_STUDIO_MODEL and a running LM Studio server at
LM_STUDIO_BASE_URL (default http://localhost:1235/v1). Report unavailable live checks.
