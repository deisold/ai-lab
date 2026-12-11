# Private Engineering Brain — Project Requirements & Implementation Plan

## 1. Project Vision

Build a **self-hosted, multi-agent AI knowledge system** as a hands-on AI Engineering learning and reference project.

The application allows users to provide technical or business knowledge, store it in a searchable knowledge base, and retrieve it through natural-language conversations with a locally hosted LLM.

The objective is to demonstrate a modern AI Engineering technology stack, clean software architecture, agent orchestration, advanced RAG techniques, and deployment capabilities.

The project is educational. No real-world enterprise integrations or production requirements are necessary initially.

## 2. Core Functional Requirements

**Chat & Agent Interaction**
- Interactive conversations through a Python CLI, later Chainlit.
- LangGraph orchestrates specialized agents and workflows.
- Conversational context maintained across messages.
- Agent behavior controlled through external Markdown instructions.
- Generic, reusable skill registry supporting discovery and dynamic loading.

**Knowledge Acquisition (Learn/Train)**
- Users provide knowledge through different sources.
- Initially, paste plain text into the CLI.
- Later, upload documents in different formats (PDF, Markdown, TXT, etc.).
- Optionally, import documents from external applications via MCP.
- Normalize all sources through a common ingestion interface.
- Extract, chunk, embed, and index knowledge in Qdrant.
- Track source metadata, document versions and ingestion status in SQLite.

**Knowledge Retrieval (Ask)**
- Interpret user questions and retrieve relevant knowledge.
- Dense semantic search using embeddings.
- BM25 keyword-based retrieval.
- Hybrid Search combining dense and sparse results.
- Reciprocal Rank Fusion (RRF) for combining rankings.
- Cross-Encoder Reranking for improved relevance.
- Grounded LLM answers with internal passage references.
- Explicitly acknowledge insufficient information.

## 3. Technology Stack

| Area | Technologies |
|---|---|
| Language | Python |
| Architecture | Ports & Adapters, Service Layer |
| Agent orchestration | LangGraph |
| Agent instructions | Markdown prompts |
| Reusable skills | Dynamic Markdown skill registry |
| Data validation | Pydantic |
| Chat interface | Python CLI, later Chainlit |
| Backend API | FastAPI |
| Relational persistence | SQLite, SQLAlchemy |
| Vector database | Qdrant |
| Embeddings | Local embedding model |
| Advanced retrieval | BM25, Hybrid Search, RRF, Reranking |
| Inference | OpenAI-compatible chat adapter, including LM Studio |
| Agent interoperability | MCP (optional) |
| Observability & evaluation | Langfuse, Golden Datasets |
| Deployment | Docker Compose for self-hosting |

## 4. Target Architecture

```text
Python CLI / local Chainlit ────────────────┐
Remote clients ── FastAPI (future adapter) ──┤
                                            ▼
                                     BrainService
                              (Python interface / Pydantic)
          ┌────────────────────────┬────────┴────────────────────┐
          ▼                        ▼                             ▼
        Chat                    Ingestion                 List / delete
          │                        │                             │
   LangGraph Orchestrator   LangGraph Training Workflow          │
          │                        │                             │
   Conversation Agent       Embedding Provider                   │
          │                        │                             │
          ├── LLM Provider         └── Knowledge Repository ◄────┘
          ├── Skill Registry                   ├── Qdrant
          └── RetrievalService                 └── SQLite
               ├── Embedding Provider
               ├── Qdrant search adapter
               └── SQLite document repository
```

The Python CLI is available today. Local Chainlit can use the same Python
interface when introduced. FastAPI will provide an HTTP path for remote clients
such as browser and mobile applications, workflow tools, and external systems.

### Architectural Principles

Evolve the existing ports-and-adapters architecture as a modular monolith.
Keep clients, orchestration, shared services, and persistence independently
testable. Agents and workflows invoke shared services through Python interfaces.
Introduce internal networking only when a concrete integration requires it.
Prioritize AI application engineering and measurable retrieval quality.

### Client and Application Boundaries

`BrainService` is the shared application facade. Its Pydantic contracts serve
client adapters. FastAPI will handle HTTP validation, serialization, error
mapping, and authentication before delegating to the facade.

Chat enters the LangGraph orchestrator, which invokes the Conversation Agent.
The agent chooses whether to request a read-only search. `RetrievalService`
coordinates query embeddings, Qdrant search, and SQLite version checks.
The LLM receives selected passages through the search tool.

Ingestion enters the separate Training workflow through `BrainService`.
The workflow chunks and embeds normalized text and delegates persistence to
the Knowledge Repository. Document listing and deletion go through the facade
to the repository. The CLI's `/admin` toggle controls command availability
within a local session. Future authorization will enforce access independently
of that toggle.

### Future Security Context and Authorization

Introduce a framework-independent, immutable `SecurityContext` at the
`BrainService` boundary when an authentication or authorization increment
requires it. Its initial shape can include a user ID, roles, and permissions.
An authenticated adapter creates it from trusted identity data. Local development
can use a predefined development identity. Propagate it through trusted runtime
context to workflows and services that need it. Keep it outside prompts,
LLM-controlled graph state, and tool argument schemas.

Keycloak is the planned identity provider for OAuth 2.0 and OpenID Connect.
FastAPI will validate JWT access tokens and construct the trusted context.
`BrainService` and shared services will enforce operation permissions
deterministically. Repositories will apply mandatory data restrictions before
returning results, including Qdrant metadata filters where required. Restrict
skill availability and external tool execution where permissions apply.
Tenant and document access policies should be defined before deployment with
sensitive multi-user data.

Keep remote HTTP and inbound MCP adapters local during development. Public
exposure and sensitive multi-user use require authentication and authorization
at the relevant operation and data boundaries.

### Future Permission-Aware Knowledge

**Authorization boundaries.** Function-level authorization determines which
operations, workflows, and tools a caller can invoke. Data-level authorization
determines which knowledge those operations can access. Check both for
retrieval and for applicable management operations, including document listing,
updates, deletion, and policy assignment. A caller allowed to search still
receives only authorized results. The same rules apply to CLI, HTTP, and MCP
entry points when operating in permission-aware mode.

**Policy scope and inheritance.** A Knowledge Space is a logical knowledge domain,
such as Engineering or Finance. Define policies at the space, document, and
section levels. Derive chunk access from the effective policy of its section or
document. Missing child policies inherit from their parent. Apply child
restrictions within the parent scope so a child policy cannot widen inherited
access. Public knowledge requires an explicit effective grant for anonymous
access. Personal and corporate knowledge use identity or policy-based grants.
An unresolved or missing effective policy grants no access.

**Ingestion.** Extend the common ingestion contract to carry proposed policy
assignments or references, including explicit section boundaries where required.
Validate ingestion permission and policy assignment permission independently.
When a source has no policy, require an authorized document policy assignment.
Unmarked sections inherit the document policy. Keep separately restricted
sections governed by their own effective policies while allowing unaffected
sections to retain document-level access. Chunking and overlap must respect
policy boundaries. Summaries, titles, snippets, and other derived data must
carry restrictions at least as strong as those of their inputs. Hold content
with unresolved boundaries or policies out of retrieval until resolved.
Existing unclassified documents require explicit classification before becoming
searchable in permission-aware mode.

**Policy resolution and storage.** SQL is authoritative for knowledge policies
and the mappings between spaces, documents, sections, and indexed chunks.
Identity and role claims come from the trusted identity mechanism. Keep policy
rules and role assignments out of Qdrant. Use stable document, version, chunk,
and point identifiers to correlate SQL metadata with indexed content. Qdrant
may store stable filter keys, vectors, and indexed content and supports search
within application-supplied scope. Publish indexed content only when its policy
and storage mappings are valid. An incomplete update or stale index entry must
never widen access.

**Retrieval.** `RetrievalService` receives the query and a trusted
`SecurityContext`. An access policy service resolves the caller's permissions
against authoritative policy data and produces a server-side `KnowledgeScope`.
The retrieval service applies that scope to each dense, lexical, or hybrid
candidate search before reranking and context assembly. Apply the same effective
scope to snippets, citations, and other metadata exposed to the caller. An empty
scope returns no results. An unresolved scope fails closed. The LLM supplies the
query through the tool schema. Trusted runtime logic supplies identity and scope.

```text
Conversation Agent → RetrievalService (query + trusted SecurityContext)
                   → Access Policy Service → SQL policies and index mappings
                   ← KnowledgeScope
                   → Scoped candidate search → Reranking / selection → LLM context
```

A `KnowledgeScope` describes which resources may be searched. Storage adapters
translate it into trusted collection selection and filters on space, document,
chunk, or point identifiers. Collection-level scope is sufficient only when
every searchable item in the collection is accessible to the caller. Dedicated
collections may suit large, stable domains. Shared collections with filters can
represent multiple spaces. Choose a layout based on corpus size, embedding
versions, and filter performance. Keep the logical space independent of that
choice and avoid a collection per role, policy, or document.

Define revocation behavior before multi-user use. Where policy changes can
invalidate a scope during a request, revalidate before releasing protected
content. Apply the same policy to cached results and prior retrieved content
reused in subsequent turns. Define how conversation history is scoped and how
visibility changes affect stored or reused context.

RBAC is a possible first policy model. ACLs, ABAC, and ReBAC can be introduced
as concrete requirements arise. The retrieval service consumes the resolved
scope independently of the policy model. Section annotation format, policy
representation, collection layout, and revocation semantics are implementation
decisions for the authorization increment.

**Decisions before authorization is implemented.** Review changes to ingestion,
storage, retrieval, and client adapters against these future enforcement points:

- Keep identity and operation permissions at the application and service
  boundaries. Preserve a way to pass trusted request context independently of
  client payloads and model-generated tool arguments.
- Preserve source boundaries and the relationship between document, version,
  and chunk identifiers. Future section-aware chunking must be possible without
  replacing the common ingestion contract or Training workflow.
- Evaluate each retrieval strategy for its ability to restrict candidates
  before ranking. This applies to Step 3 decisions about BM25, hybrid search,
  and reranking as well as future storage adapters.
- Keep logical knowledge spaces independent of physical collections. Evaluate
  index and cache changes for their ability to exclude stale entries and honor
  later access changes.

Record which boundary will enforce the restriction when evaluating a design
that affects protected data. Defer policy schemas, new interfaces, and runtime
enforcement until a concrete authorization increment needs them.

### External MCP Integration

An inbound MCP server may expose selected Brain capabilities through existing
application or shared service interfaces. It must use the same authorization
rules as other adapters. An outbound MCP client may let agents invoke explicitly
configured external tools or import external documents. Enforce applicable
permissions before external calls. Choose a concrete use case before introducing
either adapter. Internal agents and services communicate through Python interfaces.

### LLM Provider Abstraction

Agents depend on the LLM provider interface. The initial chat adapter uses an
OpenAI-compatible API and supports LM Studio and other compatible servers through
configuration. Handle model-specific capabilities such as tool calling,
structured output, streaming, and context limits in the provider integration
layer as those capabilities are needed.

### Extensible Knowledge Sources

Knowledge acquisition is source-independent.

Clients handle user interaction and source selection. Source adapters handle extraction and normalization.

All sources produce a common ingestion model containing:

- Normalized text
- Source type and identifier
- Source metadata
- Optional project context

The Training workflow receives this standardized input regardless of its origin.
In permission-aware mode, add validated policy references and section annotations
to the common contract as described in Future Permission-Aware Knowledge.

Future document uploads and MCP integrations must not require changes to the core training logic.

## 5. Implementation Plan

### Step 1 — Foundation, Agents & CLI

**Goal:** Establish the application architecture and working conversational AI.

- Implement Ports & Adapters / Service Layer architecture.
- Define `BrainService` and Pydantic request/response models.
- Implement Python CLI chat.
- Implement LangGraph parent orchestrator and separate Conversation Agent graph.
- Maintain conversation context using in-memory checkpoints; only completed turns enter model history, and restart clears all conversations.
- Integrate LM Studio through a configurable LLM provider.
- Load agent instructions from Markdown files.
- Implement a generic, dynamic skill registry for discovery and on-demand Markdown loading, without concrete skills or model-callable tools.
- Define the common knowledge ingestion contract and accept pasted text through the CLI. Validate input and explicitly report that it is not stored; defer training to Step 2.
- Follow applicable project scaffold conventions for Python 3.12, configuration, entry points, documentation and verification. Concrete project requirements take precedence, including conversation checkpoints.
- Keep future milestones at interface boundaries; do not implement their workflows or adapters in this step.

**Result:** Working multi-agent-ready CLI application with extensible ingestion architecture. Knowledge persistence is not yet implemented.

**Acceptance:** CLI startup/check connects to configured LM Studio, follow-up messages retain context, separate conversations remain isolated, failed turns are excluded from model history, skills can be discovered and loaded from Markdown, and pasted knowledge is clearly reported as unpersisted. Offline tests and type checking verify the foundation. Live checks require a configured local model.

### Step 2 — Knowledge Ingestion & Persistence

**Current progress:** The CLI invokes a separate LangGraph Training workflow through BrainService: character chunking, local embeddings, versioned SQLite/SQLAlchemy document metadata, and vector storage in the shared Qdrant Docker service. In CLI admin mode, `/documents` lists sources and IDs, `/learn SOURCE` updates a source, and `/forget DOCUMENT_ID` deletes its versions and vectors. Chat history still lives only in memory.

**Goal:** Enable the application to learn and retain user-provided knowledge.

- Implement LangGraph Training workflow.
- Add SQLite and SQLAlchemy for document metadata.
- Connect the shared local Qdrant Docker service for vector storage.
- Implement text chunking and locally generated embeddings.
- Store knowledge with project and source metadata.
- Support updating and deleting indexed knowledge.
- Connect CLI text input to the complete ingestion pipeline.

**Result:** Users can teach the AI Brain knowledge that persists across application restarts.

### Step 3 — Advanced RAG & Retrieval Agent

**Goal:** Retrieve relevant knowledge and generate reliable, grounded answers.

**First increment:** The existing Conversation Agent decides whether a normal
chat turn requires a read-only knowledge search. It uses conversation context
and an optional Markdown role briefing to formulate the query. The graph invokes
`RetrievalService` for one search per turn. The service delegates query embedding
and Qdrant search to adapters and limits results to the latest ready versions in
SQLite. The workflow validates passage references internally and removes their
markers from displayed answers. It distinguishes missing evidence from invalid
references. Chat history keeps only the completed exchange. A standalone Retrieval
Agent remains a future option if retrieval needs its own orchestration.

**Remaining Step 3 work**

- Add BM25 lexical retrieval.
- Combine retrieval methods through Hybrid Search and RRF.
- Add local Cross-Encoder Reranking.
- Make retrieval strategies configurable for comparison.

**Result:** A functional knowledge assistant with advanced retrieval and explainable answers.

### Step 4 — Web Interface & API

**Goal:** Provide additional interfaces without modifying application logic.

- Integrate Chainlit as a browser-based chat interface.
- Expose selected application services through a thin FastAPI adapter.
- Prepare trusted `SecurityContext` propagation at the application and runtime
  boundaries. Add authentication and operation and data authorization before
  public exposure or sensitive multi-user use.
- Add Pydantic-based API validation and response schemas.
- Support training and retrieval through CLI, Chainlit and REST API.
- Add local document uploads (PDF, Markdown, TXT) through reusable source adapters.

**Result:** Multiple clients accessing the same application service and LangGraph workflows.

### Step 5 — Evaluation, Observability & Deployment

**Goal:** Demonstrate measurable AI quality and operational readiness.

- Build versioned Golden Datasets with reference answers, relevant passages,
  expected tool decisions, and cases with insufficient evidence.
- Compare retrieval strategies and measure retrieval relevance, answer
  groundedness, structured output validity, and agent tool-call behavior.
- Add prompt, workflow, and tool-call regression tests alongside unit and
  integration tests. Record prompt, model, and retrieval configuration versions
  so results can be reproduced.
- Integrate Langfuse tracing at application and orchestration boundaries.
  Track latency, token usage where reported, errors, and execution outcomes.
  Use evaluation results and traces to diagnose failures.
- Define trace capture, redaction, access, and retention before recording
  content. Exclude credentials and keep sensitive prompts, passages, and personal
  data out of traces by default.
- Prepare Docker Compose deployment when operational needs justify it.
  Evaluate enterprise orchestration and scaling separately when concrete
  deployment constraints arise.
- Keep storage and inference providers configurable across environments.

**Result:** A tested, observable, deployable AI Engineering reference application.

## 6. Optional Future Extensions

- Outbound MCP client for a concrete external tool or document import, such as a
  separate mock document server.
- Inbound MCP server exposing selected Brain capabilities through authorized
  application operations.
- Keycloak integration and permission-aware ingestion and retrieval for
  deployments that need authenticated access. Introduce function and data
  enforcement before enabling restricted knowledge. Verify policy assignment,
  section isolation, pre-filtering across retrieval strategies, and fail-closed
  behavior for missing policies, revocation, and stale index entries.
- Additional agents and specialized Markdown skills.
- External document repositories and synchronization.
- Advanced knowledge versioning and conflict detection.

## 7. Development Principles

- **Incremental:** Each implementation step builds on the previous one and remains independently testable.
- **Modular:** Agents, workflows, clients, storage and inference are loosely coupled.
- **One class per file:** A Python file may define at most one class, including
  helper classes, Pydantic and SQLAlchemy models, protocols, enums, typed graph
  state, and test classes. The filename must match the class name in snake_case.
  For example, `KnowledgeRepository` belongs in `knowledge_repository.py`.
  Group related classes in packages with a separate file for each class.
- **Model ownership:** Reserve top-level `ai_brain/models/` for application
  contracts shared across boundaries. Place adapter-specific schemas, workflow
  state, and database mappings with the component that defines them. When
  sibling components share an internal model, keep it in their common package.
- **Dependency wiring:** In `bootstrap.py`, use named arguments when constructing
  application components and calling graph builders. Declare the protocol type
  where a concrete dependency is bound to an application port.
- **Protocol naming:** When a protocol and a concrete class represent the same
  component, use the same base name with a `Protocol` suffix on the interface.
  Declare the relationship in the concrete class header, for example
  `class KnowledgeRepository(KnowledgeRepositoryProtocol)`.
- **Extensible:** Additional clients, knowledge sources, tools and skills can be introduced without redesigning the core.
- **Local-first:** Run Python, LM Studio and SQLite natively on macOS; use the shared Qdrant Docker service for vectors.
- **Deployment-ready:** Support migration to standalone services through configuration and adapters.
- **Minimal complexity:** Implement only what each milestone requires.
- **Measurable quality:** Evaluate retrieval and answer quality instead of relying solely on subjective chatbot responses.

**Implementation rule:** Implement only the requested milestone or increment.
Steps 1 and 2 and the first dense retrieval increment of Step 3 are available.
Maintain architectural compatibility with the complete target solution.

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
