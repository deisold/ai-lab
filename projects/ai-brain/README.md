# Private Engineering Brain

Local CLI conversation, persistent knowledge ingestion, and on-demand semantic
search through a shared application service and LangGraph workflows. Later milestones
are described in [architecture.md](architecture.md).

## Setup

Working directory:

```bash
cd /Users/deisold/Documents/privat/ai-lab/projects/ai-brain
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
cp .env.example .env
```

Start an OpenAI-compatible inference server with a chat model that supports
function calling. Set `LLM_MODEL` in `.env` to the exact ID advertised by your
inference server and set `LLM_BASE_URL` to its API base URL.
`LLM_API_KEY` defaults to the placeholder
`lm-studio`. Set a real local server key if authentication is enabled.
`LLM_TIMEOUT` defaults to 120 seconds. Shell variables override `.env`.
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

Both startup paths check Qdrant and send the conversation instructions with
`What is your name?`. Normal chat can still start if Qdrant is unavailable.
The `--check` flag exits with an error if either check fails. The warm-up reply
is excluded from chat history.
Use `/help`, `/new`, `/quit`, `/skills`, and `/skill NAME` in normal chat.
Enter `/admin` during chat to enable `/documents`, `/learn [SOURCE]`, and
`/forget DOCUMENT_ID`. Enter `/exit` to return to normal chat. Anyone using
the local CLI can toggle it.
`/documents` lists stored sources and their IDs across embedding models.
Finish multiline pasted knowledge with `/end` on a line of its own.

Conversation history uses in-memory LangGraph checkpoints keyed by conversation ID.
Only completed turns enter message history. Failed input can appear in transient
checkpoint state, but is excluded from subsequent model context. `/new` isolates a
new conversation; restarting loses all conversations. Memory is unbounded in this
foundation; long conversations may exceed the configured model's context window.

## Boundaries

- `interfaces/`: terminal interaction only.
- `ports/`, `models/`: service/provider interfaces and Pydantic contracts.
- `services/`: shared application service; clients do not invoke graphs directly.
- `services/retrieval_service.py`: query embedding and search across currently published versions.
- `workflows/`: conversation orchestration and independent conversation/Training graphs.
- `integrations/`: LM Studio adapter; `bootstrap.py` wires dependencies.
- `prompts/conversation.md`: external agent instructions, read at startup.
- `repositories/skill_registry.py`: on-demand Markdown skill discovery and loading.
- `persistence/`: SQLite engine, sessions, and SQLAlchemy models.
- `repositories/document_repository.py`: SQLite document version operations.
- `integrations/qdrant_vector_store.py`: Qdrant collections and vector operations.
- `repositories/knowledge_repository.py`: coordinates document versions and vector storage.

The registry starts empty. To add a skill later, create
`ai_brain/skills/<skill-name>/SKILL.md` using lowercase letters, digits, hyphens or
underscores. `/skills` discovers it without restarting; `/skill NAME` loads and
prints it. Loading does not execute code or automatically inject it into prompts.
No concrete skills are bundled. The conversation agent has one read-only tool,
`search_knowledge`, which is independent of the skill registry.

Conversation instructions describe the CLI commands and current learning limits.
Each conversation model call includes a fresh inventory of installed skill names,
so additions and removals are visible on the next turn without restarting. Skill
bodies are not sent to the model, and the inventory is not stored in chat history.

Hybrid retrieval, API, web UI, tracing and application deployment remain future milestones.
Infrastructure remains shared outside this project.

## Learn and persist knowledge

Start the existing shared Qdrant service from this project directory:

```bash
docker compose -f ../../infra/qdrant/docker-compose.yml up -d
```

Load the configured embedding model in LM Studio as well as the chat model.
Install updated dependencies with `.venv/bin/python -m pip install -r requirements-dev.txt`.
Existing `.env` files can use these defaults or override them:

```dotenv
KNOWLEDGE_SQLITE_PATH=data/knowledge.sqlite3
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=
QDRANT_COLLECTION=ai_brain_documents
QDRANT_TIMEOUT=30
CHUNK_SIZE=1200
CHUNK_OVERLAP=150
```

In admin mode, enter `/learn spreerad`, paste the contents of
`docs/berlin-business-training.md`, and enter `/end` on its own line. Successful
ingestion prints the document UUID, version, source identifier, and chunk count.
Use `/learn spreerad` again with revised text to update that source. Plain `/learn`
generates a new source identifier every time. Python callers can also pass source
metadata and project context through `KnowledgeInput` to `BrainService.ingest`.
Document identity consists of project context, source type, and source identifier.

SQLite stores source text, metadata, chunk text, hashes, version history, model
details, and indexing status. Qdrant stores chunk vectors and source payloads.
The collection name adds a fingerprint of embedding model, dimensions, and task
prefix to `QDRANT_COLLECTION`, keeping incompatible embedding spaces separate.
Inspect vectors at `http://localhost:6333/dashboard`.

Chunking uses overlapping character windows, not token counts; reduce `CHUNK_SIZE`
for embedding models with small input limits. Data survives application restart;
the default SQLite directory `data/` is Git-ignored. Relative SQLite paths resolve
from this project root. Storage connects when ingesting, deleting, or searching.
Ordinary replies that require no search and `--check` do not need Qdrant.

To delete a document and every stored version, use `/forget DOCUMENT_ID`, replacing
the ID with the UUID printed after ingestion. This removes its SQLite records and
Qdrant points, including older or partially indexed versions.

Indexing records are staged before Qdrant writes and marked `ready` only after
all writes are confirmed. A failed embedding call writes nothing to storage.
Failed/interrupted indexing can leave `failed`/`indexing` records and partial
vectors; the previous ready version remains available. Retry with the same source
to publish a new version and clean up older vectors. If cleanup alone fails, the
success message reports that it is pending. SQLite and Qdrant do not share an
atomic transaction. A lock file alongside the SQLite database serializes knowledge
writes across local processes while SQLite transactions stay short. Interrupted
deletion leaves `deleting` records; retry
`/forget` with the same document ID. Searching uses only the latest ready version
for each document in the current embedding collection.

## Ask about saved knowledge

Ask questions in normal chat. The Conversation Agent decides when to search and
uses the conversation history to write a standalone query for follow-ups. When
it searches, it can cite the source, version, and chunk. If the saved passages
are insufficient, the reply says so. Search uses dense embeddings; BM25, hybrid
ranking, and reranking are later Step 3 work.

To try the SpreeRad example, save `docs/berlin-business-training.md` with
`/learn spreerad`. Then ask “How much is a full service at SpreeRad?” in normal
chat. To have the agent represent the shop for the whole session, set
`CONVERSATION_BRIEFING_PATH=ai_brain/prompts/spreerad.md` in `.env` and restart the
CLI. The briefing sets the role; prices and policies come from saved documents.
The briefing is an instruction, and all current documents in the configured
knowledge database and collection are searchable.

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
`LMStudioEmbeddingProvider` implements it through `/embeddings` relative to `EMBEDDING_BASE_URL`, using the
OpenAI-compatible SDK directly so text is sent without automatic token splitting.
The composition root exposes it as `application.embeddings` and injects it into
the Training workflow used by `/learn`.

Copy the `EMBEDDING_*` section from `.env.example` into an existing `.env` if
needed. Set the base URL, model ID, and dimensions to match your embedding
server. Set task prefixes if your model needs them:

```dotenv
EMBEDDING_BASE_URL=
EMBEDDING_MODEL=
EMBEDDING_API_KEY=lm-studio
EMBEDDING_TIMEOUT=120
# Set EMBEDDING_DIMENSIONS to the size returned by your model.
EMBEDDING_BATCH_SIZE=32
EMBEDDING_DOCUMENT_PREFIX=""
EMBEDDING_QUERY_PREFIX=""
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
client afterward. `embed_query` uses the independently configured query prefix.

To check embeddings independently of chat, load the embedding model and run:

```bash
.venv/bin/python - <<'PYTHON'
from ai_brain.config.embedding_settings import load_embedding_settings
from ai_brain.integrations.lm_studio.lm_studio_embedding_provider import LMStudioEmbeddingProvider

provider = LMStudioEmbeddingProvider(load_embedding_settings())
vectors = provider.embed_documents(["SQLite stores document metadata."])
print(f"{provider.model_id}: {len(vectors)} vector, {len(vectors[0])} dimensions")
PYTHON
```

References: [LM Studio embeddings](https://lmstudio.ai/docs/developer/openai-compat/embeddings),
[Nomic model input conventions](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5),
[SQLAlchemy ORM](https://docs.sqlalchemy.org/en/20/orm/quickstart.html),
[Qdrant points](https://qdrant.tech/documentation/concepts/points/).
