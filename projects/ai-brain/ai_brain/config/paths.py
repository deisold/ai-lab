"""Locate the project root for environment and data paths."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
