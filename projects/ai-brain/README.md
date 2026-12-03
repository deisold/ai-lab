# Private Engineering Brain

Step 1 foundation, plus the first Step 2 embedding adapter: local CLI
conversation through a shared application service,
a LangGraph orchestrator and a separate Conversation Agent graph. Later milestones
are described in [architecture.md](architecture.md).

## Setup

Working directory:

```bash
cd /Users/deisold/Documents/privat/ai-lab/projects/ai-brain
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
cp .env.example .env
```

Start the LM Studio local server and load a chat model. Set `LM_STUDIO_MODEL` in
`.env` to its exact identifier. The example uses `gemma-4-e4b-it-heretic`,
matching the existing `local-ai-agent` project. The default explicit endpoint is
`http://localhost:1235/v1`; `LM_STUDIO_API_KEY` defaults to the placeholder
`lm-studio`. Set a real local server key if authentication is enabled.
`LM_STUDIO_TIMEOUT` defaults to 120 seconds. Shell variables override `.env`.
There is no implicit cloud fallback. Importing application modules performs no I/O
against external services; clients are constructed only at startup.

## Run

```bash
.venv/bin/python -m ai_brain --check
.venv/bin/python -m ai_brain
```

Launch from any directory:

```bash
/Users/deisold/Documents/privat/ai-lab/projects/ai-brain/.venv/bin/python /Users/deisold/Documents/privat/ai-lab/projects/ai-brain/main.py
```

Both startup paths send exactly `What is your name?` and print the reply before
chatting; `--check` exits after that reply. The check is excluded from chat history.
Use `/help`, `/new`, `/quit`, `/skills`, `/skill NAME`, and `/learn`.
Finish multiline pasted knowledge with `/end` on a line of its own. The application
validates it and reports that it was **not saved**. Training starts in Step 2.

Conversation history uses in-memory LangGraph checkpoints keyed by conversation ID.
Only completed turns enter message history. Failed input can appear in transient
checkpoint state, but is excluded from subsequent model context. `/new` isolates a
new conversation; restarting loses all conversations. Memory is unbounded in this
foundation; long conversations may exceed the configured model's context window.

## Boundaries

- `interfaces/`: terminal interaction only.
- `ports.py`, `models/`: service/provider interfaces and Pydantic contracts.
- `services/`: shared application service; clients do not invoke graphs directly.
- `workflows/`: parent orchestration and independent conversation graph.
- `integrations/`: LM Studio adapter; `bootstrap.py` wires dependencies.
- `prompts/conversation.md`: external agent instructions, read at startup.
- `repositories/skills.py`: on-demand Markdown skill discovery and loading.

The registry starts empty. To add a skill later, create
`ai_brain/skills/<skill-name>/SKILL.md` using lowercase letters, digits, hyphens or
underscores. `/skills` discovers it without restarting; `/skill NAME` loads and
prints it. Loading does not execute code or automatically inject it into prompts.
No concrete skills or model-callable tools are bundled, so no tool routing is
needed in Step 1.

Conversation instructions describe the CLI commands and current learning limits.
Each conversation model call includes a fresh inventory of installed skill names,
so additions and removals are visible on the next turn without restarting. Skill
bodies are not sent to the model, and the inventory is not stored in chat history.

There is no training graph, retrieval, storage, API, web UI, tracing or deployment
stack yet. Infrastructure remains shared outside this project.

## Verification

```bash
.venv/bin/python -m pip check
.venv/bin/pyright --pythonpath .venv/bin/python main.py ai_brain tests
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m ai_brain --check
```

Offline tests use a fake provider. The final command requires a configured,
running LM Studio server.

Framework references: [LangGraph memory](https://docs.langchain.com/oss/python/langgraph/add-memory),
[ChatOpenAI](https://reference.langchain.com/python/langchain-openai/chat_models/base/ChatOpenAI).

Progress messages use yellow on dark terminals and green on light terminals.
Background detection uses `COLORFGBG` when available and otherwise assumes dark.
If your terminal does not expose its theme (including some VS Code terminals),
set `AI_BRAIN_TERMINAL_THEME=light` or `AI_BRAIN_TERMINAL_THEME=dark` in `.env`.
Redirected output stays plain; `NO_COLOR` disables progress colors.

## Type contracts

`pyrightconfig.json` enables strict checking for application code and tests. Graph
state, request input and partial updates use `TypedDict`; application contracts
use Pydantic. Graph builders declare full input/output generics, and invocation
uses LangGraph's typed `version="v2"` result (`result.value`). The minimum LangGraph
version is 1.2.24, matching the verified environment. The bootstrap module builds
the graph and injects it into the service, returning a named `Application` object.

A few line-specific Pyright exceptions cover LangGraph's missing `py.typed` marker
and unspecified generics in optional cache/checkpointer/Command signatures. Each
exception names its diagnostic and reason; argument and output type checking
remain enabled. Unnecessary exceptions are treated as errors. No project-wide
checks are disabled, and graph outputs are checked for a valid assistant reply.


## Document embedding adapter

`EmbeddingProvider` defines batch document embedding independently of LM Studio.
`LMStudioEmbeddingProvider` implements it through `/v1/embeddings`, using the
OpenAI-compatible SDK directly so text is sent without automatic token splitting.
The composition root exposes it as `application.embeddings`; the CLI does not
call it yet. `/learn` still does not persist or embed knowledge. The Training
workflow and Qdrant integration remain to be implemented.

Copy the `EMBEDDING_*` section from `.env.example` into an existing `.env` if
needed. Defaults match the selected local model:

```dotenv
EMBEDDING_BASE_URL=http://localhost:1235/v1
EMBEDDING_MODEL=text-embedding-nomic-embed-text-v1.5
EMBEDDING_API_KEY=lm-studio
EMBEDDING_TIMEOUT=120
EMBEDDING_DIMENSIONS=768
EMBEDDING_BATCH_SIZE=32
EMBEDDING_DOCUMENT_PREFIX="search_document: "
```

Callers provide unprefixed, already chunked text. The adapter adds the document
prefix, batches requests and restores result ordering using response indices.
Every response must contain exactly one finite vector per input with the expected
dimension; failures raise `EmbeddingError` or `EmbeddingResponseError` without
returning partial results. Changing `EMBEDDING_DIMENSIONS` changes validation only;
the adapter does not request dimension reduction or truncate vectors. Confirm the
server output size before creating a Qdrant collection. Configure the prefix too
if switching to a model with a different input convention.

Chat and embedding configuration are independent. Constructing the embedding
adapter performs no network requests, and each embedding call closes its SDK
client afterward. `embed_query` and its `search_query:` prefix belong to Step 3.

To check embeddings independently of chat, load the embedding model and run:

```bash
.venv/bin/python - <<'PYTHON'
from ai_brain.config import load_embedding_settings
from ai_brain.integrations.lm_studio_embeddings import LMStudioEmbeddingProvider

provider = LMStudioEmbeddingProvider(load_embedding_settings())
vectors = provider.embed_documents(["SQLite stores document metadata."])
print(f"{provider.model_id}: {len(vectors)} vector, {len(vectors[0])} dimensions")
PYTHON
```

References: [LM Studio embeddings](https://lmstudio.ai/docs/developer/openai-compat/embeddings),
[Nomic model input conventions](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5).
