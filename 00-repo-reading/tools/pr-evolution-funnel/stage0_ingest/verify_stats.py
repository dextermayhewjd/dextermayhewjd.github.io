#!/usr/bin/env python3
"""Deduplicate raw JSONL files, build Issue/RFC <-> PR link tables,
and generate post_training_infra/comparison/crawl_summary.md.
"""

from __future__ import annotations

import collections
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import load_repos, parse_topic_args

ISSUE_REF_RE = re.compile(r"(?<![A-Za-z0-9_/])#(\d+)\b")
RFC_RE = re.compile(r"\brfc\b|proposal|design doc|architecture", re.IGNORECASE)


def dedup_jsonl(path: Path, key: str) -> list[dict]:
    if not path.exists():
        return []
    records = {}
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            records[obj[key]] = obj
    items = [records[k] for k in sorted(records.keys())]
    tmp = path.with_suffix(".jsonl.tmp")
    with tmp.open("w", encoding="utf-8") as fout:
        for item in items:
            fout.write(json.dumps(item, ensure_ascii=False) + "\n")
    os.replace(tmp, path)
    return items


def top_dir(path: str) -> str:
    if not path:
        return ""
    parts = path.split("/")
    return parts[0] if len(parts) > 1 else "(root)"


def main() -> None:
    base_dir, selected = parse_topic_args("Deduplicate raw JSONL and generate crawl_summary.md.")
    report_path = base_dir / "comparison" / "crawl_summary.md"
    fws = load_repos(base_dir, selected)
    rows = []
    details_md = []

    tot_pr_gh = tot_pr_local = 0
    tot_is_gh = tot_is_local = 0
    tot_commits = 0
    tot_hydrated = 0

    for fw in fws:
        name = fw["name"]
        repo = fw["repo"]
        raw_dir = base_dir / "frameworks" / name / "raw"
        state_path = raw_dir / "state.json"
        state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}

        prs = dedup_jsonl(raw_dir / "prs.jsonl", "number")
        issues = dedup_jsonl(raw_dir / "issues.jsonl", "number")
        commits_path = raw_dir / "commits.jsonl"
        commit_count = sum(1 for _ in commits_path.open("r", encoding="utf-8")) if commits_path.exists() else 0

        issue_nums = {i["number"] for i in issues}
        issue_to_prs: dict[int, set[int]] = collections.defaultdict(set)
        pr_states = collections.Counter()
        file_sources = collections.Counter()
        label_counts = collections.Counter()
        dir_counts = collections.Counter()
        rfc_pr_count = 0
        rfc_issue_count = 0

        for iss in issues:
            text = (iss.get("title") or "") + " " + " ".join(iss.get("labels") or [])
            if RFC_RE.search(text):
                rfc_issue_count += 1
            for lb in iss.get("labels") or []:
                label_counts[lb] += 1

        dates = []
        for pr in prs:
            pr_states[pr.get("state", "UNKNOWN")] += 1
            file_sources[pr.get("files_source", "none")] += 1
            if pr.get("created_at"):
                dates.append(pr["created_at"][:10])
            text = (pr.get("title") or "") + " " + " ".join(pr.get("labels") or [])
            if RFC_RE.search(text):
                rfc_pr_count += 1
            for lb in pr.get("labels") or []:
                label_counts[lb] += 1

            seen_dirs = set()
            for fobj in pr.get("files") or []:
                d = top_dir(fobj.get("path", ""))
                if d:
                    seen_dirs.add(d)
            for d in seen_dirs:
                dir_counts[d] += 1

            # Build Issue <-> PR links
            refs = set(pr.get("closing_issues") or [])
            scan_text = (pr.get("title") or "") + "\n" + (pr.get("body") or "")[:4000]
            for m in ISSUE_REF_RE.finditer(scan_text):
                num = int(m.group(1))
                if num in issue_nums and num != pr["number"]:
                    refs.add(num)
            for inum in refs:
                issue_to_prs[inum].add(pr["number"])

        links_out = {
            str(k): sorted(v) for k, v in sorted(issue_to_prs.items())
        }
        (raw_dir / "issue_pr_links.json").write_text(
            json.dumps(links_out, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        pr_gh = state.get("prs_github_total", len(prs))
        is_gh = state.get("issues_github_total", len(issues))
        hydrated = len(prs) - file_sources.get("pending_rest", 0) - file_sources.get("none", 0)
        hyd_pct = (100.0 * hydrated / len(prs)) if prs else 100.0
        date_span = f"{min(dates)} ~ {max(dates)}" if dates else "N/A"

        tot_pr_gh += pr_gh
        tot_pr_local += len(prs)
        tot_is_gh += is_gh
        tot_is_local += len(issues)
        tot_commits += commit_count
        tot_hydrated += hydrated

        rows.append(
            f"| `{name}` | `{repo}` | {len(prs)}/{pr_gh} | {pr_states['MERGED']}/{pr_states['CLOSED']}/{pr_states['OPEN']} "
            f"| {len(issues)}/{is_gh} | {commit_count} | {hyd_pct:.1f}% | {rfc_issue_count}/{rfc_pr_count} | {date_span} |"
        )

        top_dirs_str = ", ".join(f"`{k}`({v})" for k, v in dir_counts.most_common(8))
        top_labels_str = ", ".join(f"`{k}`({v})" for k, v in label_counts.most_common(8))
        multi_pr_issues = sum(1 for v in links_out.values() if len(v) >= 2)
        src_str = ", ".join(f"{k}={v}" for k, v in sorted(file_sources.items()))

        details_md.append(
            f"### `{name}` (`{repo}`)\n"
            f"- **文件来源分布**: {src_str}\n"
            f"- **Issue↔PR 关联**: 共 {len(links_out)} 个 Issue 被 PR 引用，其中 {multi_pr_issues} 个 Issue 关联 ≥2 个 PR（含多方案竞标/迭代）\n"
            f"- **高频改动顶层目录**: {top_dirs_str or 'N/A'}\n"
            f"- **高频标签**: {top_labels_str or 'N/A'}\n"
        )

    tot_hyd_pct = (100.0 * tot_hydrated / tot_pr_local) if tot_pr_local else 100.0
    now_str = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    report = [
        "# Post-Training Infra 9 框架全量元数据爬取验收报告\n",
        f"- **生成时间**: {now_str}",
        f"- **数据根目录**: `{base_dir}`\n",
        "## 一、完整性总览\n",
        "| 框架 | GitHub 仓库 | PR (本地/线上) | Merged/Closed/Open | Issue (本地/线上) | Commits | 文件路径覆盖率 | 疑似RFC (Issue/PR) | PR 时间跨度 |",
        "| :--- | :--- | --: | --: | --: | --: | --: | --: | :---: |",
        *rows,
        f"| **合计** | **9 repos** | **{tot_pr_local}/{tot_pr_gh}** | — | **{tot_is_local}/{tot_is_gh}** | **{tot_commits}** | **{tot_hyd_pct:.1f}%** | — | — |",
        "\n## 二、各框架目录、标签与关联分布（供阶段二漏斗设计）\n",
        *details_md,
    ]
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"Wrote verification report to {report_path}")
    print("\n".join(report[:18]))


if __name__ == "__main__":
    main()
