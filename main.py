"""Run the local agent using the original script entry point."""

from local_ai_agent.interfaces.cli import main

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (EOFError, KeyboardInterrupt):
        print()
