"""Shared topic-directory & path helpers for pr-evolution-funnel."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parent
REPO_READING_DIR = TOOL_DIR.parent.parent
DEFAULT_TOPIC_DIR = REPO_READING_DIR / "topics" / "post-training-infra"


def parse_topic_args(description: str) -> tuple[Path, list[str] | None]:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument(
        "--topic-dir",
        type=Path,
        default=DEFAULT_TOPIC_DIR,
        help="Path to the target topic directory (must contain funnel_config/repos.json).",
    )
    parser.add_argument(
        "frameworks",
        nargs="*",
        help="Optional subset of framework names to process (default: all in repos.json).",
    )
    args = parser.parse_args()
    topic_dir = args.topic_dir.resolve()
    selected = args.frameworks if args.frameworks else None
    return topic_dir, selected


def load_repos(topic_dir: Path, selected: list[str] | None = None) -> list[dict]:
    repos_file = topic_dir / "funnel_config" / "repos.json"
    if not repos_file.exists():
        # Backward compatibility fallback
        repos_file = topic_dir / "repos.json"
    cfg = json.loads(repos_file.read_text(encoding="utf-8"))
    fws = cfg["frameworks"]
    if selected:
        sel = set(selected)
        fws = [f for f in fws if f["name"] in sel]
    return fws
