"""Responsibility: Animate model-request progress and clean up the terminal afterward."""

from contextlib import contextmanager
from itertools import cycle
import sys
from threading import Event, Thread
from typing import Iterator


@contextmanager
def model_progress(message: str) -> Iterator[None]:
    if not sys.stdout.isatty():
        print(message, flush=True)
        yield
        return

    stopped = Event()

    def animate() -> None:
        for frame in cycle("⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"):
            print(f"\r{frame} {message}", end="", flush=True)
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
