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
- Grounded LLM answers with source references.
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
| Inference | LM Studio, locally hosted LLM |
| Agent interoperability | MCP (optional) |
| Observability & evaluation | Langfuse, Golden Datasets |
| Deployment | Docker Compose on VPS |

## 4. Target Architecture

```text
                  CLIENT LAYER
          ┌───────────┬───────────┐
          │ Python CLI│ Chainlit  │
          └─────┬─────┴─────┬─────┘
                │           │
                └─────┬─────┘
                      │
            FastAPI (future adapter)
                      │
                      ▼
             APPLICATION LAYER
                 BrainService
          (Shared Interface / Pydantic)
                      │
                      ▼
              LangGraph Orchestrator
                      │
          ┌───────────┼─────────────┐
          ▼           ▼             ▼
    Conversation   Training      Retrieval
       Agent       Workflow       Agent
          │           │             │
          └───────────┼─────────────┘
                      │
              SHARED SERVICES
          ┌───────────┼─────────────┐
          ▼           ▼             ▼
      LLM Provider  Knowledge     Skill
       (LM Studio)  Repository    Registry
                      │
                ┌─────┴─────┐
                ▼           ▼
             Qdrant      SQLite
```

The client interfaces communicate with a shared application service, never directly with individual agents.

The application service invokes the LangGraph orchestrator. Specialized agents and workflows remain independently implemented and testable.

The service layer is a Python interface initially. FastAPI later exposes the same application functionality over HTTP without duplicating business logic.

### Extensible Knowledge Sources

Knowledge acquisition is source-independent.

Clients handle user interaction and source selection. Source adapters handle extraction and normalization.

All sources produce a common ingestion model containing:

- Normalized text
- Source type and identifier
- Source metadata
- Optional project context

The Training workflow receives this standardized input regardless of its origin.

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

**Current progress:** The document embedding protocol and LM Studio adapter are implemented, with independent configuration, batching and response validation. They are exposed by bootstrap; the Training workflow, persistence and CLI ingestion connection are still pending.

**Goal:** Enable the application to learn and retain user-provided knowledge.

- Implement LangGraph Training workflow.
- Add SQLite and SQLAlchemy for document metadata.
- Add Qdrant Local for vector storage.
- Implement text chunking and locally generated embeddings.
- Store knowledge with project and source metadata.
- Support updating and deleting indexed knowledge.
- Connect CLI text input to the complete ingestion pipeline.

**Result:** Users can teach the AI Brain knowledge that persists across application restarts.

### Step 3 — Advanced RAG & Retrieval Agent

**Goal:** Retrieve relevant knowledge and generate reliable, grounded answers.

- Implement LangGraph Retrieval Agent.
- Implement dense semantic search.
- Add BM25 lexical retrieval.
- Combine retrieval methods through Hybrid Search and RRF.
- Add local Cross-Encoder Reranking.
- Generate answers through LM Studio using retrieved context.
- Include source citations and insufficient-evidence handling.
- Make retrieval strategies configurable for comparison.

**Result:** A functional knowledge assistant with advanced retrieval and explainable answers.

### Step 4 — Web Interface & API

**Goal:** Provide additional interfaces without modifying application logic.

- Integrate Chainlit as a browser-based chat interface.
- Expose application services through FastAPI.
- Add Pydantic-based API validation and response schemas.
- Support training and retrieval through CLI, Chainlit and REST API.
- Add local document uploads (PDF, Markdown, TXT) through reusable source adapters.

**Result:** Multiple clients accessing the same application service and LangGraph workflows.

### Step 5 — Evaluation, Observability & Deployment

**Goal:** Demonstrate measurable AI quality and operational readiness.

- Implement Golden Datasets for evaluation.
- Compare retrieval strategies using measurable metrics.
- Integrate Langfuse tracing and observability.
- Add automated unit and integration tests.
- Prepare Docker Compose deployment for the VPS.
- Keep storage and inference providers configurable across environments.

**Result:** A tested, observable, deployable AI Engineering reference application.

## 6. Optional Future Extensions

- MCP client for importing documents from a separate mock MCP document server.
- MCP server exposing Engineering Brain knowledge to other AI applications.
- OAuth authentication and authorization.
- Additional agents and specialized Markdown skills.
- External document repositories and synchronization.
- Advanced knowledge versioning and conflict detection.

## 7. Development Principles

- **Incremental:** Each implementation step builds on the previous one and remains independently testable.
- **Modular:** Agents, workflows, clients, storage and inference are loosely coupled.
- **Extensible:** Additional clients, knowledge sources, tools and skills can be introduced without redesigning the core.
- **Local-first:** Develop natively on macOS without Docker, using LM Studio, SQLite and Qdrant Local.
- **Deployment-ready:** Support migration to standalone services through configuration and adapters.
- **Minimal complexity:** Implement only what each milestone requires.
- **Measurable quality:** Evaluate retrieval and answer quality instead of relying solely on subjective chatbot responses.

**Implementation rule:** Start with Step 1 only. Do not prematurely implement functionality assigned to later milestones. Maintain architectural compatibility with the complete target solution.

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
