"""Responsibility: Launch the CLI when the package is run with python -m local_ai_agent."""

from .interfaces.chat_cli import main

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (EOFError, KeyboardInterrupt):
        print()
