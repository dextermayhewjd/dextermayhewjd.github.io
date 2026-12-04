#!/usr/bin/env python3
"""Hydrate changed file paths for all PRs across the 9 frameworks.

Strategy:
1. Zero-API hydration from local commits.jsonl via merge_commit_oid or (#pr_number).
2. GitHub REST API (/repos/{owner}/{repo}/pulls/{number}/files) for remaining
   unmerged (OPEN/CLOSED) or unmatched PRs with changed_files > 0.
3. Priority-ordered & resumable via raw/unmerged_files_cache.jsonl so high-value
   PRs (Relax, RFCs, high-comment PRs) are hydrated first and progress is never lost.
"""

from __future__ import annotations

import concurrent.futures
import json
import os
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import load_repos, parse_topic_args

BASE_DIR: Path = Path(".")
REST_BASE = "https://api.github.com"

STOP_EVENT = threading.Event()
PRINT_LOCK = threading.Lock()
CACHE_LOCKS: dict[str, threading.Lock] = {}


def log(msg: str) -> None:
    with PRINT_LOCK:
        print(msg, flush=True)


def get_token() -> str:
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        return tok.strip()
    return subprocess.check_output(["gh", "auth", "token"], text=True).strip()


def load_jsonl_dedup(path: Path, key: str) -> dict:
    records = {}
    if not path.exists():
        return records
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            records[obj[key]] = obj
    return records


def build_commit_maps(commits_path: Path) -> tuple[dict[str, list[dict]], dict[int, list[dict]]]:
    sha_to_files: dict[str, list[dict]] = {}
    pr_to_files: dict[int, list[dict]] = {}
    if not commits_path.exists():
        return sha_to_files, pr_to_files
    with commits_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            c = json.loads(line)
            files = c.get("files") or []
            sha_to_files[c["sha"]] = files
            pr_num = c.get("pr_number_inferred")
            if pr_num is not None:
                # Prefer merge commits or the first commit with non-empty files
                if pr_num not in pr_to_files or (c.get("is_merge") and files):
                    pr_to_files[pr_num] = files
    return sha_to_files, pr_to_files


def fetch_pr_files_rest(token: str, repo: str, pr_number: int, max_pages: int = 3) -> tuple[list[dict] | None, int | None]:
    """Fetch changed files for one PR via REST API. Returns (files, remaining_quota)."""
    files: list[dict] = []
    remaining: int | None = None
    for page in range(1, max_pages + 1):
        url = f"{REST_BASE}/repos/{repo}/pulls/{pr_number}/files?per_page=100&page={page}"
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "post-training-infra-crawler/1.0",
            },
        )
        data = None
        for attempt in range(1, 5):
            if STOP_EVENT.is_set():
                return None, remaining
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    rem_hdr = resp.headers.get("X-RateLimit-Remaining")
                    if rem_hdr and rem_hdr.isdigit():
                        remaining = int(rem_hdr)
                    data = json.loads(resp.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as e:
                rem_hdr = e.headers.get("X-RateLimit-Remaining")
                if rem_hdr and rem_hdr.isdigit():
                    remaining = int(rem_hdr)
                if e.code == 404 or e.code == 422:
                    return [], remaining
                if e.code in (403, 429):
                    if remaining is not None and remaining < 30:
                        STOP_EVENT.set()
                        return None, remaining
                    retry_after = e.headers.get("Retry-After")
                    wait = int(retry_after) + 1 if retry_after and retry_after.isdigit() else 10 * attempt
                    time.sleep(wait)
                    continue
                if e.code in (500, 502, 503, 504):
                    time.sleep(2 * attempt)
                    continue
                return None, remaining
            except Exception:
                time.sleep(2 * attempt)
        if data is None:
            return None, remaining
        for item in data:
            rec = {
                "status": (item.get("status") or "modified")[0].upper(),
                "path": item.get("filename") or "",
                "additions": item.get("additions", 0),
                "deletions": item.get("deletions", 0),
            }
            if item.get("previous_filename"):
                rec["old_path"] = item["previous_filename"]
            files.append(rec)
        if remaining is not None and remaining < 30:
            STOP_EVENT.set()
            break
        if len(data) < 100:
            break
    return files, remaining


def pr_priority(name: str, pr: dict) -> tuple:
    title = (pr.get("title") or "").lower()
    labels = " ".join(pr.get("labels") or []).lower()
    is_relax = 1 if name == "relax" else 0
    is_rfc = 1 if ("rfc" in title or "rfc" in labels or "design" in title) else 0
    engagement = (pr.get("comments_count") or 0) + (pr.get("review_threads_count") or 0) * 2
    size = (pr.get("additions") or 0) + (pr.get("deletions") or 0)
    return (-is_relax, -is_rfc, -engagement, -size)


def main() -> None:
    global BASE_DIR
    BASE_DIR, selected = parse_topic_args("Backfill unmerged PR file paths via REST API.")
    token = get_token()
    fws = load_repos(BASE_DIR, selected)

    # Phase 1: Local git hydration & collect REST tasks
    rest_tasks: list[tuple[tuple, str, str, int]] = []
    repo_data: dict[str, dict] = {}

    for fw in fws:
        name = fw["name"]
        repo = fw["repo"]
        raw_dir = BASE_DIR / "frameworks" / name / "raw"
        prs = load_jsonl_dedup(raw_dir / "prs.jsonl", "number")
        sha_map, pr_ref_map = build_commit_maps(raw_dir / "commits.jsonl")
        cache_path = raw_dir / "unmerged_files_cache.jsonl"
        rest_cache = load_jsonl_dedup(cache_path, "number")
        CACHE_LOCKS[name] = threading.Lock()

        git_sha_hits = 0
        git_ref_hits = 0
        cache_hits = 0
        zero_files = 0
        need_rest = 0

        for num, pr in prs.items():
            if pr.get("files") and pr.get("files_source") in ("git_merge_sha", "git_pr_ref", "rest_api"):
                continue
            oid = pr.get("merge_commit_oid")
            if oid and oid in sha_map and sha_map[oid]:
                pr["files"] = sha_map[oid]
                pr["files_source"] = "git_merge_sha"
                git_sha_hits += 1
            elif pr.get("state") == "MERGED" and num in pr_ref_map and pr_ref_map[num]:
                pr["files"] = pr_ref_map[num]
                pr["files_source"] = "git_pr_ref"
                git_ref_hits += 1
            elif (pr.get("changed_files") or 0) == 0:
                pr["files"] = []
                pr["files_source"] = "empty"
                zero_files += 1
            elif num in rest_cache:
                pr["files"] = rest_cache[num]["files"]
                pr["files_source"] = "rest_api"
                cache_hits += 1
            else:
                need_rest += 1
                rest_tasks.append((pr_priority(name, pr), name, repo, num))

        repo_data[name] = {"prs": prs, "raw_dir": raw_dir, "cache_path": cache_path}
        log(
            f"[git-match] {name:<10} total={len(prs):<5} git_sha={git_sha_hits:<5} "
            f"git_ref={git_ref_hits:<4} cached={cache_hits:<4} empty={zero_files:<3} need_rest={need_rest}"
        )

    rest_tasks.sort(key=lambda x: x[0])
    log(f"\n[rest-backfill] Total PRs needing REST file fetch: {len(rest_tasks)}")

    # Phase 2: Concurrent REST backfill
    fetched_ok = 0
    failed = 0
    last_rem: int | None = None
    counter_lock = threading.Lock()

    def worker(task: tuple[tuple, str, str, int]) -> None:
        nonlocal fetched_ok, failed, last_rem
        if STOP_EVENT.is_set():
            return
        _, name, repo, num = task
        files, rem = fetch_pr_files_rest(token, repo, num)
        with counter_lock:
            if rem is not None:
                last_rem = rem
        if files is None:
            with counter_lock:
                failed += 1
            return
        entry = {"number": num, "files": files}
        cache_path = repo_data[name]["cache_path"]
        with CACHE_LOCKS[name]:
            with cache_path.open("a", encoding="utf-8") as cf:
                cf.write(json.dumps(entry, ensure_ascii=False) + "\n")
        repo_data[name]["prs"][num]["files"] = files
        repo_data[name]["prs"][num]["files_source"] = "rest_api"
        with counter_lock:
            fetched_ok += 1
            if fetched_ok % 250 == 0 or fetched_ok == len(rest_tasks):
                log(f"[rest-backfill] progress={fetched_ok}/{len(rest_tasks)} failed={failed} rest_rem={last_rem}")

    if rest_tasks:
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            list(ex.map(worker, rest_tasks))

    if STOP_EVENT.is_set():
        log(f"[rest-backfill] Stopped early to preserve REST rate limit (rem={last_rem}). Progress saved in cache.")

    # Phase 3: Write back deduplicated, hydrated prs.jsonl atomically
    for name, info in repo_data.items():
        prs = info["prs"]
        raw_dir = info["raw_dir"]
        prs_path = raw_dir / "prs.jsonl"
        tmp_path = raw_dir / "prs.jsonl.tmp"
        hydrated = 0
        pending = 0
        with tmp_path.open("w", encoding="utf-8") as fout:
            for num in sorted(prs.keys()):
                pr = prs[num]
                if "files" not in pr:
                    pr["files"] = []
                    pr["files_source"] = "pending_rest"
                    pending += 1
                else:
                    hydrated += 1
                fout.write(json.dumps(pr, ensure_ascii=False) + "\n")
        os.replace(tmp_path, prs_path)
        log(f"[write-prs] {name:<10} total={len(prs):<5} hydrated={hydrated:<5} pending_rest={pending}")


if __name__ == "__main__":
    main()
