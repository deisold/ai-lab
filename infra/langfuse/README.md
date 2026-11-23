# Langfuse infrastructure

The `docker-compose.yml` file was downloaded from the official Langfuse repository.
Run this command from `ai-lab/infra/langfuse` to download it:

```bash
curl -fL https://raw.githubusercontent.com/langfuse/langfuse/main/docker-compose.yml -o docker-compose.yml
```

Running the command again overwrites the local Compose file with the current
upstream version. Review any local changes before downloading it again.

## Local LLM connection in Langfuse

Use these settings to connect Langfuse running in Docker to LM Studio on the host:

| Setting | Value |
| --- | --- |
| Adapter | `openai` |
| Base URL | `http://host.docker.internal:1235/v1` |
| Whitelisted hostname | `host.docker.internal` |

Both `langfuse-web` and `langfuse-worker` have this environment setting:

```yaml
LANGFUSE_LLM_CONNECTION_WHITELISTED_HOST: "host.docker.internal"
```

Apply Compose changes from this directory with `docker compose up -d`.
The Python application continues to use `http://localhost:1235/v1`; the Docker
hostname is for connections originating inside Langfuse containers.
