#!/usr/bin/env python3
"""Crawl full default-branch git commit metadata for all configured repos.

Uses blobless bare clones (--filter=blob:none) + `git log --diff-merges=first-parent --name-status`
so zero GitHub API quota is consumed and zero binary blobs are downloaded.
"""

from __future__ import annotations

import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import RunContext, load_repos, parse_funnel_args

CTX: RunContext | None = None
TMP_ROOT: Path = Path(".")

PR_NUM_PATTERNS = [
    re.compile(r"\(#(\d+)\)"),
    re.compile(r"Merge pull request #(\d+)\b"),
]

COMMIT_MARKER = "<<<__COMMIT_START_9f8e7d6c__>>>"
BODY_START = "<<<__BODY_START_9f8e7d6c__>>>"
BODY_END = "<<<__BODY_END_9f8e7d6c__>>>"


def infer_pr_number(subject: str) -> int | None:
    for pat in PR_NUM_PATTERNS:
        m = pat.search(subject)
        if m:
            return int(m.group(1))
    return None


def parse_name_status_line(line: str) -> dict | None:
    parts = line.split("\t")
    if len(parts) < 2:
        return None
    status = parts[0].strip()
    if not status:
        return None
    if status.startswith(("R", "C")) and len(parts) >= 3:
        return {"status": status[0], "old_path": parts[1], "path": parts[2]}
    return {"status": status[0], "path": parts[1]}


def crawl_one_repo(fw: dict) -> dict:
    name = fw["name"]
    repo = fw["repo"]
    assert CTX is not None
    out_dir = CTX.raw_dir(name)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "commits.jsonl"
    tmp_path = out_dir / "commits.jsonl.tmp"
    bare_dir = TMP_ROOT / f"{name}.git"

    t0 = time.time()
    if bare_dir.exists():
        shutil.rmtree(bare_dir, ignore_errors=True)
    TMP_ROOT.mkdir(parents=True, exist_ok=True)

    url = f"https://github.com/{repo}.git"
    clone_cmd = [
        "git",
        "clone",
        "--bare",
        "--filter=blob:none",
        "--no-tags",
        "--single-branch",
        url,
        str(bare_dir),
    ]
    subprocess.run(clone_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)

    # Get default branch name
    branch = subprocess.check_output(
        ["git", "--git-dir", str(bare_dir), "symbolic-ref", "--short", "HEAD"],
        text=True,
    ).strip()

    fmt = f"{COMMIT_MARKER}%n%H%n%P%n%an%n%ae%n%aI%n%cI%n%s%n{BODY_START}%n%b%n{BODY_END}"
    log_cmd = [
        "git",
        "--git-dir",
        str(bare_dir),
        "log",
        "HEAD",
        "--diff-merges=first-parent",
        "--name-status",
        f"--format={fmt}",
    ]
    proc = subprocess.Popen(
        log_cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        errors="replace",
    )

    count = 0
    with tmp_path.open("w", encoding="utf-8") as fout:
        current_lines: list[str] = []

        def flush_record(lines: list[str]) -> None:
            nonlocal count
            if not lines:
                return
            if len(lines) < 8:
                return
            sha = lines[0].strip()
            parents = [p for p in lines[1].strip().split() if p]
            author_name = lines[2]
            author_email = lines[3]
            author_date = lines[4].strip()
            committer_date = lines[5].strip()
            subject = lines[6]
            try:
                b_start = lines.index(BODY_START, 7)
                b_end = lines.index(BODY_END, b_start + 1)
            except ValueError:
                return
            body = "\n".join(lines[b_start + 1 : b_end]).strip()
            files = []
            for fline in lines[b_end + 1 :]:
                s = fline.strip()
                if not s:
                    continue
                parsed = parse_name_status_line(fline.rstrip("\n"))
                if parsed:
                    files.append(parsed)

            rec = {
                "repo": repo,
                "branch": branch,
                "sha": sha,
                "parents": parents,
                "is_merge": len(parents) > 1,
                "author_name": author_name,
                "author_email": author_email,
                "author_date": author_date,
                "committer_date": committer_date,
                "subject": subject,
                "body": body,
                "pr_number_inferred": infer_pr_number(subject),
                "changed_files_count": len(files),
                "files": files,
            }
            fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
            count += 1

        assert proc.stdout is not None
        for raw_line in proc.stdout:
            line = raw_line.rstrip("\r\n")
            if line == COMMIT_MARKER:
                flush_record(current_lines)
                current_lines = []
            else:
                current_lines.append(line)
        flush_record(current_lines)

    stderr = proc.stderr.read() if proc.stderr else ""
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"git log failed for {repo} (rc={rc}): {stderr}")

    os.replace(tmp_path, out_path)
    shutil.rmtree(bare_dir, ignore_errors=True)
    elapsed = time.time() - t0
    print(f"[commits] {name:<10} ({repo:<28}): {count:>6} commits on '{branch}' in {elapsed:.1f}s", flush=True)
    return {"name": name, "repo": repo, "branch": branch, "commits": count, "seconds": round(elapsed, 1)}


def main() -> None:
    global CTX, TMP_ROOT
    CTX, selected = parse_funnel_args("Crawl full git commits for configured repos.", require_run_id=False)
    TMP_ROOT = CTX.snapshot_dir / "_tmp_repos"
    fws = load_repos(CTX.topic_dir, selected, ctx=CTX)

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(crawl_one_repo, fw): fw["name"] for fw in fws}
        for fut in concurrent.futures.as_completed(futs):
            results.append(fut.result())

    if TMP_ROOT.exists() and not any(TMP_ROOT.iterdir()):
        TMP_ROOT.rmdir()

    results.sort(key=lambda x: x["name"])
    total = sum(r["commits"] for r in results)
    print(f"\n[commits] DONE: {len(results)} repos, {total} total commits.", flush=True)


if __name__ == "__main__":
    main()
