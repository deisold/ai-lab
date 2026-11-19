# Local LM Studio agent

Use Python 3.10 or newer. Load a model with tool calling support in LM Studio and start its local server. Copy the loaded model's identifier from LM Studio.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py --check
python main.py
```

The server URL `http://localhost:1235/v1` and model `google/gemma-4-12b` are currently hardcoded in `lm_studio.py`. If local authentication is enabled, set `LM_STUDIO_API_KEY`. Set `AGENT_SYSTEM_PROMPT` to replace the default instructions.

Every startup sends the standalone message `What is your name?` and prints the response before building the graph. The CLI remembers completed conversation turns in memory. After each turn completes, it prints tool calls, tool results, and the final response.

Try `What's today's date, and what is 17 times 24?`, followed by `Double the result.` Type `quit` or press Ctrl+D to exit.

The implementation has four small modules. `lm_studio.py` handles the connection test, `tools.py` defines the tools, `agent.py` defines the graph, and `main.py` runs the CLI.

## Try the create_post skill

Start the CLI and enter, for example:

```text
Use create_post to write a LinkedIn post about companies replacing customer support with AI chatbots.
```

The instructions live in `skills/create_post/SKILL.md`. The system prompt lists
only the skill's name and description. When needed, the model calls `read_skill`
to load the full instructions through the existing tool loop. You can see that
tool call and its result in the terminal after the turn completes. Loaded
instructions remain in conversation history and accompany subsequent inferences.
Restart the CLI after editing an already-loaded skill to clear the old instructions.
The skill applies to LinkedIn post requests and uses your topic. It produces a headline,
a curiosity-provoking subheadline, entertaining text, a conversation starter,
and at most five hashtags. The model chooses the tone to fit the topic.
