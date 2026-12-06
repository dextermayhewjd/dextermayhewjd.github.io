"""Shared topic-directory, snapshot/run path resolution, and provenance helpers for pr-evolution-funnel."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parent
REPO_READING_DIR = TOOL_DIR.parent.parent
DEFAULT_TOPIC_DIR = REPO_READING_DIR / "topics" / "post-training-infra"

CONFIG_FILENAMES = ("repos.json", "domains.json", "noise_rules.json", "ranking_policy.json")


def _now_timestamp() -> str:
    return dt.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")


@dataclass
class RunContext:
    topic_dir: Path
    snapshot_date: str | None = None
    run_id: str | None = None
    generated_at: str = field(default_factory=_now_timestamp)
    diff_from_prev: str = ""

    @property
    def is_snapshot(self) -> bool:
        return bool(self.snapshot_date)

    @property
    def is_versioned(self) -> bool:
        return bool(self.snapshot_date and self.run_id)

    @property
    def snapshot_dir(self) -> Path:
        if self.is_snapshot:
            return self.topic_dir / "snapshots" / str(self.snapshot_date)
        return self.topic_dir

    @property
    def run_dir(self) -> Path:
        if self.is_versioned:
            return self.snapshot_dir / "runs" / str(self.run_id)
        return self.topic_dir

    def raw_dir(self, fw_name: str) -> Path:
        if self.is_snapshot:
            return self.snapshot_dir / "raw" / fw_name
        return self.topic_dir / "frameworks" / fw_name / "raw"

    def fw_out_dir(self, fw_name: str) -> Path:
        if self.is_versioned:
            return self.run_dir / "frameworks" / fw_name
        return self.topic_dir / "frameworks" / fw_name / "filtered"

    @property
    def comparison_dir(self) -> Path:
        if self.is_versioned:
            return self.run_dir / "comparison"
        return self.topic_dir / "comparison"

    @property
    def crawl_summary_path(self) -> Path:
        if self.is_snapshot:
            return self.snapshot_dir / "crawl_summary.md"
        return self.topic_dir / "comparison" / "crawl_summary.md"

    @property
    def repos_manifest_path(self) -> Path:
        if self.is_snapshot:
            return self.snapshot_dir / "repos_manifest.json"
        return self.topic_dir / "comparison" / "repos_manifest.json"

    @property
    def config_snapshot_dir(self) -> Path | None:
        if self.is_versioned:
            return self.run_dir / "config"
        return None

    @property
    def run_meta_path(self) -> Path | None:
        if self.is_versioned:
            return self.run_dir / "run_meta.md"
        return None

    def load_config_json(self, filename: str) -> dict:
        if self.is_versioned:
            frozen = self.run_dir / "config" / filename
            if frozen.exists():
                return json.loads(frozen.read_text(encoding="utf-8"))
        return json.loads((self.topic_dir / "funnel_config" / filename).read_text(encoding="utf-8"))


def parse_topic_args(description: str) -> tuple[Path, list[str] | None]:
    """Legacy CLI parser preserved for backward compatibility."""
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


def parse_funnel_args(description: str, require_run_id: bool = False) -> tuple[RunContext, list[str] | None]:
    """Snapshot- and version-aware CLI parser (backward-compatible when flags are omitted)."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument(
        "--topic-dir",
        type=Path,
        default=DEFAULT_TOPIC_DIR,
        help="Path to the target topic directory (must contain funnel_config/repos.json).",
    )
    parser.add_argument(
        "--snapshot-date",
        type=str,
        default=None,
        help="Optional crawl snapshot date (e.g. 2026-12-04). Writes/reads under snapshots/<date>/.",
    )
    parser.add_argument(
        "--run-id",
        type=str,
        default=None,
        help="Optional versioned run ID (e.g. v2-open-discovery). Requires --snapshot-date.",
    )
    parser.add_argument(
        "--diff-note",
        type=str,
        default="",
        help="Optional one-line note describing changes from the previous run (written to run_meta.md).",
    )
    parser.add_argument(
        "frameworks",
        nargs="*",
        help="Optional subset of framework names to process (default: all in repos.json).",
    )
    args = parser.parse_args()
    if args.run_id and not args.snapshot_date:
        parser.error("--run-id requires --snapshot-date")
    if require_run_id and args.snapshot_date and not args.run_id:
        parser.error("--snapshot-date requires --run-id for Stage 1-5")

    ctx = RunContext(
        topic_dir=args.topic_dir.resolve(),
        snapshot_date=args.snapshot_date,
        run_id=args.run_id,
        diff_from_prev=args.diff_note.strip(),
    )
    selected = args.frameworks if args.frameworks else None
    return ctx, selected


def get_engine_git_commit() -> str:
    try:
        proc = subprocess.run(
            ["git", "-C", str(TOOL_DIR), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        )
        sha = proc.stdout.strip()
        return sha or "unknown"
    except Exception:
        return "unknown"


def snapshot_configs(ctx: RunContext) -> None:
    """Freeze active funnel_config/*.json into runs/<run-id>/config/ for versioned runs."""
    if not ctx.is_versioned or ctx.config_snapshot_dir is None:
        return
    ctx.config_snapshot_dir.mkdir(parents=True, exist_ok=True)
    src_dir = ctx.topic_dir / "funnel_config"
    for fname in CONFIG_FILENAMES:
        src = src_dir / fname
        if src.exists():
            shutil.copy2(src, ctx.config_snapshot_dir / fname)


def provenance_header(ctx: RunContext, scope: str) -> str:
    """Return standardized top-of-file provenance and back-to-home Markdown banner."""
    if scope == "crawl":
        if ctx.is_snapshot:
            return (
                f"> **抓取底座验收** · 抓取周期：`{ctx.snapshot_date}` · 仓库清单：[repos_manifest.json](repos_manifest.json) "
                f"· [← 返回 Post-Training Infra 导航页](../../README.md)\n\n"
            )
        return f"> **抓取底座验收** · 生成时间：`{ctx.generated_at}`\n\n"

    if not ctx.is_versioned:
        return f"> **自动生成产物** · 生成时间：`{ctx.generated_at}`\n\n"

    if scope == "comparison":
        return (
            f"> **自动生成产物** · 版本：`{ctx.run_id}` · 生成时间：`{ctx.generated_at}` "
            f"· 数据底座：`snapshots/{ctx.snapshot_date}` · 配置：[config/](../config/ranking_policy.json) "
            f"· 元信息：[run_meta.md](../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../README.md)\n\n"
        )
    if scope == "framework":
        return (
            f"> **自动生成产物** · 版本：`{ctx.run_id}` · 生成时间：`{ctx.generated_at}` "
            f"· 数据底座：`snapshots/{ctx.snapshot_date}` · 配置：[config/](../../config/ranking_policy.json) "
            f"· 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)\n\n"
        )
    return f"> **自动生成产物** · 版本：`{ctx.run_id}` · 生成时间：`{ctx.generated_at}`\n\n"


def load_repos(topic_dir: Path, selected: list[str] | None = None, ctx: RunContext | None = None) -> list[dict]:
    if ctx is not None and ctx.is_versioned:
        frozen = ctx.run_dir / "config" / "repos.json"
        if frozen.exists():
            cfg = json.loads(frozen.read_text(encoding="utf-8"))
        else:
            cfg = json.loads((topic_dir / "funnel_config" / "repos.json").read_text(encoding="utf-8"))
    else:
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
