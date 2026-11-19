"""Run the agent with python -m local_ai_agent."""

from .interfaces.cli import main

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (EOFError, KeyboardInterrupt):
        print()
