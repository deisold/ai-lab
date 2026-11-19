# Local LM Studio agent

Use Python 3.10 or newer. Load a model with tool calling support in LM Studio and start its local server. Copy the loaded model's identifier from LM Studio.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m local_ai_agent --check
python -m local_ai_agent
```

The server URL `http://localhost:1235/v1` and model `gemma-4-e4b-it-heretic` are currently hardcoded in `local_ai_agent/integrations/lm_studio.py`. If local authentication is enabled, set `LM_STUDIO_API_KEY`. Set `AGENT_SYSTEM_PROMPT` to replace the default instructions.

Every startup sends the standalone message `What is your name?` and prints the response before building the graph. The CLI remembers completed conversation turns in memory. After each turn completes, it prints tool calls, tool results, and the final response.

Try `What's today's date, and what is 17 times 24?`, followed by `Double the result.` Type `quit` or press Ctrl+D to exit.

## Project structure

```text
local_ai_agent/
  __main__.py             # Module entry point
  interfaces/cli.py       # Input, history, and terminal output
  workflows/agent.py      # LangGraph nodes, routing, and system prompt
  services/posts.py       # Structured post generation
  models/post.py          # Pydantic output contract
  repositories/skills.py  # Markdown skill storage access
  integrations/lm_studio.py  # Local model connection and smoke test
  tools/
    basic.py              # Date and multiplication tools
    skills.py             # Skill-reading tool
    posts.py              # Post-generation tool
  skills/create_post/SKILL.md
main.py                   # Original script entry point
requirements.txt
```

The CLI coordinates input and output. The workflow orchestrates tools, which
delegate post generation to the service. The service uses the post model for
validation and the skill repository to read instructions. The repository also
serves the skill-reading tool. The LM Studio integration owns model connection
and the startup check.

Run commands from the repository root. `python main.py` remains available.
In your editor, run the root `main.py` or configure the module `local_ai_agent`.
Internal modules use package-relative imports and should be launched through
these entry points.

Startup connection failures print an error and exit with status 1. Model request,
validation, and graph recursion errors during a conversation print an error and
allow another question. Failed turns are excluded from the conversation history.

## Try the create_post skill

Start the CLI and enter, for example:

```text
Use create_post to write a LinkedIn post about companies replacing customer support with AI chatbots.
```

The instructions live in `local_ai_agent/skills/create_post/SKILL.md`. The system prompt lists
only the skill's name and description. For writing, the model calls `create_post`,
which reads the skill on demand and generates a structured response using
LangChain's `with_structured_output` and LM Studio's JSON-schema response format.
The model can also call `read_skill` to inspect the instructions.

`local_ai_agent/models/post.py` defines the Pydantic `LinkedInPost` schema. Output contains `headline`,
`subheadline`, `body`, `closing_question`, and `hashtags`. Python validates
nonempty text fields, hashtag syntax, and the five-hashtag limit. Validated JSON
is retained in conversation history. The CLI parses the final post and displays
its headline in bold blue, followed by the subheadline, body paragraphs, closing
question, and dark yellow hashtags. Redirected output uses plain text. Set `NO_COLOR` to
disable color. The tool trace still prints the raw JSON for inspection. The skill
text is read afresh for each post. Instructions explicitly loaded with
`read_skill` remain in conversation history.

Your loaded model and LM Studio server must support JSON-schema structured output.
Schema validation checks structure. Editorial qualities such as irony and
curiosity still depend on the model's writing.
