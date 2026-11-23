"""Responsibility: Provide the original script entry point for the interactive application."""

from local_ai_agent.interfaces.chat_cli import main

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (EOFError, KeyboardInterrupt):
        print()
