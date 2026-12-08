# AI Lab

A hands-on lab for local AI agents, document retrieval, and LLM observability with LM Studio, Qdrant, and Langfuse. Both projects are Python command-line apps built with LangGraph and run models through LM Studio.

## Projects

| Project | What it does |
| --- | --- |
| [ai-brain](projects/ai-brain/README.md) | Ingests documents, stores version history in SQLite, and searches the latest indexed versions in Qdrant to answer questions with source citations. |
| [local-ai-agent](projects/local-ai-agent/README.md) | Runs a tool-calling chat agent with a human-in-the-loop workflow for drafting and reviewing LinkedIn posts and optional Langfuse tracing. |

## Getting started

Start the LM Studio local server and load a chat model that supports tool calling. Then follow the setup instructions for the project you want to run. Each project has its own virtual environment and `.env.example` template.

For `ai-brain` document ingestion and semantic search, see the [local Qdrant setup](infra/qdrant/README.md). For optional tracing in `local-ai-agent`, see the [local Langfuse setup](infra/langfuse/README.md).

The [project scaffold](PROJECT_SCAFFOLD.md) describes how to add another project to the lab.

## License

[MIT](LICENSE)
