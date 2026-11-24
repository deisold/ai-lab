# Local Qdrant

Standalone vector database for AI Lab projects. It has no dependency on Langfuse
or its databases, storage, or worker. Both stacks can run simultaneously.

## Start and stop

From the `ai-lab` root:

```bash
# Start Qdrant only; Docker creates its persistent volume automatically.
docker compose -f infra/qdrant/docker-compose.yml up -d

# Check status.
docker compose -f infra/qdrant/docker-compose.yml ps

# Stop Qdrant, retaining its data.
docker compose -f infra/qdrant/docker-compose.yml stop

# Remove Qdrant containers and network, retaining its data.
docker compose -f infra/qdrant/docker-compose.yml down
```

Alternatively, run `docker compose up -d` from `ai-lab/infra/qdrant`.
`restart: unless-stopped` keeps a manually stopped container stopped after a
Docker restart. Langfuse has its own restart policy in its separate Compose file.

## Access

| Interface | Address |
| --- | --- |
| HTTP API | `http://localhost:6333` |
| Web dashboard | `http://localhost:6333/dashboard` |
| gRPC | `localhost:6334` |

Ports are bound to localhost. Data is stored at `/qdrant/storage` in the named
Compose volume `qdrant_storage` (normally `qdrant_qdrant_storage` in Docker).
The image uses the moving `latest` tag; pin a release when reproducibility is needed.

## Check and reset

```bash
curl -f http://localhost:6333/collections
```

For an intentional full reset, `docker compose -f infra/qdrant/docker-compose.yml
down -v` from the `ai-lab` root deletes this stack's persistent data as well.

This config does not connect the Python application to Qdrant. Add that
integration separately when implementing vector search or retrieval.

Reference: [Qdrant local quickstart](https://qdrant.tech/documentation/quickstart/).
