# Suggestions for local-ai-agent

---

## Architecture Overview

The application is a local Python CLI using LangChain and LangGraph. It features:

- **Chat workflow**: Routes between direct responses and tool calls
- **Interactive post workflow**: Writer/reviewer loop with human-in-the-loop revision selection
- **Local inference**: LM Studio endpoint (`http://localhost:1235/v1`)

---

## Strengths ✅

### Clear Separation of Concerns

| Layer | Responsibility |
|-------|----------------|
| `integrations/` | LM Studio connection and smoke test |
| `workflows/` | LangGraph node orchestration (chat + post revision) |
| `tools/` | Skill access, utility functions, workflow handoff |
| `services/` | Post generation (writer) and assessment (reviewer) |
| `models/` | Pydantic output contracts (`LinkedInPost`, `PostAssessment`) |
| `repositories/` | Skill file storage and loading |
| `skills/` | Modular Markdown instructions (`create_post`, `assess_post`) |
| `interfaces/` | CLI input/output and rendering |

### Benefits:
- Easy to add new tools or skills without breaking existing features
- Workflows remain focused on routing; services handle actual work
- Models define validation contracts independently of generation logic

### LangGraph Orchestration

Two distinct workflow graphs:
1. **`chat_workflow.py`** (3 nodes): `chatbot` → `tools` / `post_response`
2. **`post_revision_workflow.py`** (3 nodes): `writer` → `reviewer` → `select`

Both support **interrupts** for human review input and use **in-memory checkpointers** to preserve state.

### Structured Outputs

- Pydantic models enforce schema constraints (nonempty text, hashtag patterns, max 5 tags)
- `with_structured_output(..., method="json_schema")` provides validation at Python level
- CLI renders validated posts in Markdown format

### Skills System

- Modular Markdown instructions stored in `skills/`
- Loaded on-demand via `skill_repository.py` (prevents prompt bloat)
- Exposed as tools (`read_skill`, `create_post`)

### Tool Categories

| Tool | Purpose |
|------|---------|
| `get_current_date` | Returns computer's local date |
| `multiply(a, b)` | Computes integer product |
| `read_skill(name)` | Loads skill instructions from disk |
| `create_post(request)` | Hands off to interactive post workflow, returns accepted JSON |

### Local-First Inference

- Hardcoded LM Studio URL (`http://localhost:1235/v1`)
- Model name configurable via env var (see concern)
- Keeps inference private and offline-friendly

### Interactive Review Loop

User selects which numbered improvements to apply; writer revises only those fields. Process repeats until user accepts (`n` or empty).

---

## Concerns & Issues ⚠️

### 1. Hardcoded Model Name

**File:** `local_ai_agent/integrations/lm_studio_client.py:12`

```python
model="gemma-4-e4b-it-heretic",
```

**Issue:**  
The README suggests using `LM_STUDIO_MODEL` but the code doesn't honor it.

**Recommended Fix:**

```python
model = os.getenv("LM_STUDIO_MODEL", "gemma-4-e4b-it-heretic")
```

**Verification:** Test with different model names or check if your LM Studio UI shows a different loaded model.

---

### 2. In-Memory Checkpointing Only

**File:** `local_ai_agent/workflows/post_revision_workflow.py:47`

```python
return graph.compile(checkpointer=InMemorySaver(serde=serializer))
```

**Issue:**  
Session state is lost when the CLI restarts. Long revision sessions can exceed memory.

**Recommended Fix:**

```python
from langgraph.checkpoint.sqlite import SqliteSaver

sql_db = "post_revision_checkpoint.db"
checkpointer = SqliteSaver(persistency_dir=sql_db)
graph.compile(checkpointer=checkpointer, interrupt_before=["select"])
```

**Benefit:** Session survives crashes; persistent checkpoints allow resume later.

---

### 3. Limited Error Handling for Structured Output

**Files:** `services/post_writer.py`, `services/post_reviewer.py`

**Issue:**  
If LM Studio doesn't support JSON-schema, `with_structured_output` may fail or return invalid data. No retry or fallback logic.

**Recommended Enhancement:**

```python
try:
    post = writer.invoke(messages)
except ValidationError as e:
    # Fallback to unstructured, or re-prompt with error details
    post = writer.invoke(messages)  # try again
    if not isinstance(post, LinkedInPost):
        raise ValueError(f"Structured output failed: {e}")
```

---

### 4. No Automated Tests

**Files modified/created:** `tools/`, `services/`, `models/`, `workflows/`

**Issue:**  
AGENTS.md says "No automated test framework or coverage target is configured." Manual CLI testing only.

**Recommended Additions:**

```bash
mkdir -p tests
touch tests/__init__.py
```

- `tests/test_models.py` – Pydantic validation (empty headline, invalid hashtags)
- `tests/test_tools.py` – `multiply`, `get_current_date`, `read_skill`
- `tests/test_integrations.py` – LM Studio connection smoke test

Run with: `python -m pytest tests/ -v`

---

### 5. Minor Typos & Naming

**File:** `architectur.md`  
→ Rename to `architecture.md` (one typo).

**File:** `__main__.py`  
→ Currently empty or placeholder. Does it serve any purpose?

**AGENTS.md references:** `agent.py`, `tools.py` don't exist; current structure uses package modules.

---

### 6. Post Revision State Confusion Risk

**File:** `local_ai_agent/workflows/post_revision_workflow.py`

```python
selected: list[PostImprovement]  # zero-based indices
```

**Issue:**  
CLI enforces zero-based; if `create_post` tool is called externally with different indexing, state becomes inconsistent.

**Recommended Mitigation:**

- Add `PostImprovement.id: int` as a primary key
- Use object references instead of indices in `selected`

---

## Opportunities 🚀

### 1. CLI Commands & Flags

Add helpful subcommands:

```bash
# List available skills
python -m local_ai_agent --list-skills

# Run a post generation directly (skip chat)
python -m local_ai_agent --post "Write about AI replacing customer support"

# Run only connection check
python -m local_ai_agent --check
```

---

### 2. Configuration File

Support `local_ai_agent.toml` or `.json`:

```toml
[llm]
url = "http://localhost:1235/v1"
model = "gemma-4-e4b-it-heretic"
api_key = "lm-studio"

[agent]
system_prompt = ""
```

Override env vars if both present (env wins).

---

### 3. Export/Import Conversations

Serialize chat history for debugging or portability:

```bash
python -m local_ai_agent --export conversations.json
python -m local_ai_agent --import conversations.json
```

---

### 4. Additional Tools

Examples to expand agent capabilities:

| Tool | Description |
|------|-------------|
| `read_file(path)` | Returns file contents (UTF-8) |
| `write_file(path, content)` | Writes UTF-8 to file |
| `git_status()` | Returns staged/diff/modified summary |
| `git_diff(path)` | Shows unified diff for given path |

---

### 5. Model Abstraction Layer

Factory that selects model based on env var or config:

```python
def load_llm(base_url: str, api_key: str) -> ChatOpenAI:
    model = os.getenv("LM_STUDIO_MODEL") or "default"
    return ChatOpenAI(base_url=base_url, api_key=api_key, model=model)
```

Allows swapping models without code changes.

---

### 6. CI Integration

Add GitHub Actions workflow to test against:

- Local LM Studio (port 1235)
- Remote model (OpenAI or Ollama)

Validate that structured output works with different LLMs.

---

### 7. Performance Monitoring

Track:
- Token usage per turn
- Time to first response
- Number of tool calls

Display in CLI (optional `--metrics` flag).

---

### 8. Skill Versioning

Store skills with metadata:

```yaml
# skills/create_post/SKILL.yaml
version: "1.0"
description: "Write entertaining LinkedIn posts..."
author: "you"
created: 2026-11-20
```

Allow runtime skill swaps or rollbacks.

---

## Prioritized Recommendations

| Priority | Action | Effort | Impact |
|----------|--------|--------|--------|
| 🟢 High | Add `LM_STUDIO_MODEL` env var support | 10 min | Prevents breakage when model changes |
| 🟡 Medium | Add basic pytest tests (models, tools) | 1–2 h | Improves confidence in changes |
| 🟡 Medium | Add `--check`, `--post`, `--list-skills` CLI flags | 30 min | Better UX for local testing |
| 🟡 Medium | Switch to SQLite checkpointing | 30–60 min | Survives crashes, longer sessions |
| 🔵 Low | Add `read_file`, `write_file` tools | 1–2 h | Expands agent capabilities |
| 🔵 Low | Export/import conversation snapshots | 30 min | Debugging and sharing |
| 🔵 Low | Model abstraction layer | 1–2 h | Easier to swap models |

---

## Next Steps?

Would you like me to:
1. Implement the environment variable fix for `LM_STUDIO_MODEL`?
2. Create a minimal pytest test suite (models + tools)?
3. Add CLI flags (`--check`, `--post`)?
4. Switch checkpointing to SQLite?

Or should we tackle these in a different order?

