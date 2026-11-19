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

The implementation has four small modules. `lm_studio.py` handles the connection test, `tools.py` defines the two tools, `agent.py` defines the graph, and `main.py` runs the CLI.
