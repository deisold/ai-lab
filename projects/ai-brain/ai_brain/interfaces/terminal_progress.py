"""Show a temporary spinner while the CLI waits for a model response.

Choose a progress color from terminal background hints or an explicit override,
keep redirected output plain, and clear the spinner on completion or failure."""

from contextlib import contextmanager
from itertools import cycle
import os
import sys
from threading import Event, Thread
from collections.abc import Generator


def progress_color() -> str:
    """Use terminal background hints; default to dark when none are available."""
    if "NO_COLOR" in os.environ or os.getenv("TERM") == "dumb":
        return ""
    theme = os.getenv("AI_BRAIN_TERMINAL_THEME", "auto").lower()
    if theme == "light":
        return "\033[32m"
    if theme == "dark":
        return "\033[33m"
    # COLORFGBG's last field is the terminal's ANSI background palette index.
    try:
        background = int(os.getenv("COLORFGBG", "").split(";")[-1])
    except ValueError:
        background = 0
    if 0 <= background < 16:
        light = background in {7, 10, 11, 14, 15}
    elif 16 <= background <= 231:
        red, remainder = divmod(background - 16, 36)
        green, blue = divmod(remainder, 6)
        levels = (0, 95, 135, 175, 215, 255)
        light = sum(weight * levels[channel] for weight, channel in
                    zip((0.2126, 0.7152, 0.0722), (red, green, blue))) > 150
    else:
        light = 232 <= background <= 255 and 8 + (background - 232) * 10 > 150
    return "\033[32m" if light else "\033[33m"


@contextmanager
def model_progress(message: str) -> Generator[None, None, None]:
    if not sys.stdout.isatty():
        print(message, flush=True)
        yield
        return

    stopped = Event()
    color = progress_color()
    reset = "\033[0m" if color else ""

    def animate() -> None:
        for frame in cycle("⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"):
            print(f"\r{color}{frame} {message}{reset}", end="", flush=True)
            if stopped.wait(0.1):
                return

    thread = Thread(target=animate, daemon=True)
    thread.start()
    try:
        yield
    finally:
        stopped.set()
        thread.join()
        print("\r\033[2K", end="", flush=True)
