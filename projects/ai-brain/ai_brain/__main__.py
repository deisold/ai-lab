"""Launch the same CLI through `python -m ai_brain`."""

from .interfaces.chat_cli import main

if __name__ == "__main__":
    raise SystemExit(main())
