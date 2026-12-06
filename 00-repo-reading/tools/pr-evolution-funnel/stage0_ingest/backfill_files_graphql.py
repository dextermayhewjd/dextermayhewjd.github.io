#!/usr/bin/env python3
"""Fast batched GraphQL file-path hydrator for PRs.

1. Zero-API hydration from local commits.jsonl (merge_commit_oid or (#pr_number)).
2. Batched GraphQL alias queries (25 PRs per call) for any remaining PRs with
   changed_files > 0 that lack file paths (OPEN / CLOSED / unmatched).
   ~10x faster than per-PR REST calls and uses GraphQL quota independently of REST.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import RunContext, load_repos, parse_funnel_args

CTX: RunContext | None = None
GRAPHQL_URL = "https://api.github.com/graphql"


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
                if pr_num not in pr_to_files or (c.get("is_merge") and files):
                    pr_to_files[pr_num] = files
    return sha_to_files, pr_to_files


def fetch_batch_graphql(token: str, owner: str, repo_name: str, pr_numbers: list[int]) -> tuple[dict[int, list[dict]], int | None]:
    aliases = "\n".join(
        f"p{n}: pullRequest(number: {n}) {{ files(first: 100) {{ nodes {{ path additions deletions changeType }} }} }}"
        for n in pr_numbers
    )
    query = f"""
    query {{
      rateLimit {{ cost remaining resetAt }}
      repository(owner: "{owner}", name: "{repo_name}") {{
        {aliases}
      }}
    }}
    """
    payload = json.dumps({"query": query}).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "post-training-infra-crawler/1.0",
        },
        method="POST",
    )
    for attempt in range(1, 6):
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                res = json.loads(resp.read().decode("utf-8"))
            data = res.get("data") or {}
            rl = data.get("rateLimit") or {}
            rem = rl.get("remaining")
            repo_data = data.get("repository") or {}
            out: dict[int, list[dict]] = {}
            for n in pr_numbers:
                pr_node = repo_data.get(f"p{n}")
                if pr_node is None:
                    out[n] = []
                    continue
                nodes = ((pr_node.get("files") or {}).get("nodes")) or []
                out[n] = [
                    {
                        "status": (f.get("changeType") or "MODIFIED")[0].upper(),
                        "path": f.get("path") or "",
                        "additions": f.get("additions", 0),
                        "deletions": f.get("deletions", 0),
                    }
                    for f in nodes
                    if f
                ]
            return out, rem
        except urllib.error.HTTPError as e:
            if e.code in (502, 503, 504):
                if len(pr_numbers) > 10:
                    # Split batch in half on timeout/502
                    mid = len(pr_numbers) // 2
                    left, r1 = fetch_batch_graphql(token, owner, repo_name, pr_numbers[:mid])
                    right, r2 = fetch_batch_graphql(token, owner, repo_name, pr_numbers[mid:])
                    left.update(right)
                    return left, r2 if r2 is not None else r1
                time.sleep(2 * attempt)
                continue
            if e.code in (403, 429):
                time.sleep(15 * attempt)
                continue
            raise
        except Exception:
            time.sleep(2 * attempt)
    return {}, None


def hydrate_repo(token: str, fw: dict, batch_size: int = 25) -> None:
    name = fw["name"]
    repo = fw["repo"]
    owner, repo_name = repo.split("/")
    assert CTX is not None
    raw_dir = CTX.raw_dir(name)
    prs = load_jsonl_dedup(raw_dir / "prs.jsonl", "number")
    sha_map, pr_ref_map = build_commit_maps(raw_dir / "commits.jsonl")
    cache_path = raw_dir / "unmerged_files_cache.jsonl"
    cache = load_jsonl_dedup(cache_path, "number")

    git_sha_hits = git_ref_hits = cache_hits = empty_hits = already_ok = 0
    need_gql: list[int] = []

    for num, pr in prs.items():
        src = pr.get("files_source")
        if src in ("git_merge_sha", "git_pr_ref", "rest_api", "graphql_batch", "empty"):
            already_ok += 1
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
            empty_hits += 1
        elif num in cache:
            pr["files"] = cache[num]["files"]
            pr["files_source"] = cache[num].get("source", "rest_api")
            cache_hits += 1
        else:
            need_gql.append(num)

    print(
        f"[gql-files] {name:<10} total={len(prs):<5} already={already_ok:<5} git_sha={git_sha_hits:<5} "
        f"git_ref={git_ref_hits:<3} cached={cache_hits:<4} empty={empty_hits:<3} need_gql={len(need_gql)}",
        flush=True,
    )

    fetched = 0
    last_rem = None
    for i in range(0, len(need_gql), batch_size):
        batch = need_gql[i : i + batch_size]
        res_map, rem = fetch_batch_graphql(token, owner, repo_name, batch)
        if rem is not None:
            last_rem = rem
        with cache_path.open("a", encoding="utf-8") as cf:
            for n, files in res_map.items():
                prs[n]["files"] = files
                prs[n]["files_source"] = "graphql_batch"
                cf.write(json.dumps({"number": n, "files": files, "source": "graphql_batch"}, ensure_ascii=False) + "\n")
                fetched += 1
        if fetched % 250 == 0 or i + batch_size >= len(need_gql):
            print(f"[gql-files] {name:<10} fetched={fetched}/{len(need_gql)} gql_rem={last_rem}", flush=True)
        if last_rem is not None and last_rem < 100:
            print(f"[gql-files] Stopping early to preserve GraphQL quota (rem={last_rem})", flush=True)
            break

    tmp_path = raw_dir / "prs.jsonl.tmp"
    hydrated = pending = 0
    with tmp_path.open("w", encoding="utf-8") as fout:
        for num in sorted(prs.keys()):
            pr = prs[num]
            if "files" not in pr or pr.get("files_source") == "pending_rest":
                pr.setdefault("files", [])
                pr["files_source"] = "pending_rest"
                pending += 1
            else:
                hydrated += 1
            fout.write(json.dumps(pr, ensure_ascii=False) + "\n")
    os.replace(tmp_path, raw_dir / "prs.jsonl")
    print(f"[gql-files] {name:<10} WROTE total={len(prs)} hydrated={hydrated} pending={pending}", flush=True)


def main() -> None:
    global CTX
    CTX, selected = parse_funnel_args("Backfill unmerged PR file paths via batched GraphQL.", require_run_id=False)
    token = get_token()
    fws = load_repos(CTX.topic_dir, selected, ctx=CTX)
    for fw in fws:
        hydrate_repo(token, fw)


if __name__ == "__main__":
    main()
