#!/usr/bin/env python3
"""Crawl full PR and Issue/RFC metadata via GitHub GraphQL API.

Features:
- Pure Python stdlib (no external deps)
- Stable ASC pagination by CREATED_AT
- Per-page incremental JSONL append + atomic state.json checkpoint resume
- Adaptive page size fallback (50 -> 25 -> 10) on transient 502/504 timeouts
- Rate-limit aware backoff
"""

from __future__ import annotations

import concurrent.futures
import datetime as dt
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
from common import RunContext, load_repos, parse_funnel_args

CTX: RunContext | None = None
GRAPHQL_URL = "https://api.github.com/graphql"

PR_QUERY = """
query($owner: String!, $name: String!, $first: Int!, $after: String) {
  rateLimit { cost remaining resetAt }
  repository(owner: $owner, name: $name) {
    pullRequests(first: $first, after: $after, orderBy: {field: CREATED_AT, direction: ASC}) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        number
        title
        url
        state
        isDraft
        createdAt
        updatedAt
        mergedAt
        closedAt
        body
        additions
        deletions
        changedFiles
        authorAssociation
        baseRefName
        headRefName
        reviewDecision
        author { login }
        milestone { title }
        mergeCommit { oid }
        comments { totalCount }
        reviewThreads { totalCount }
        labels(first: 5) { nodes { name } }
        latestReviews(first: 5) {
          nodes {
            author { login }
            state
            submittedAt
          }
        }
        closingIssuesReferences(first: 3) {
          nodes { number }
        }
      }
    }
  }
}
"""

ISSUE_QUERY = """
query($owner: String!, $name: String!, $first: Int!, $after: String) {
  rateLimit { cost remaining resetAt }
  repository(owner: $owner, name: $name) {
    issues(first: $first, after: $after, orderBy: {field: CREATED_AT, direction: ASC}) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        number
        title
        url
        state
        stateReason
        createdAt
        updatedAt
        closedAt
        body
        authorAssociation
        author { login }
        milestone { title }
        comments { totalCount }
        reactions { totalCount }
        labels(first: 5) { nodes { name } }
      }
    }
  }
}
"""

PRINT_LOCK = threading.Lock()


def log(msg: str) -> None:
    with PRINT_LOCK:
        print(msg, flush=True)


def get_token() -> str:
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        return tok.strip()
    return subprocess.check_output(["gh", "auth", "token"], text=True).strip()


def gql_request(token: str, query: str, variables: dict, timeout: int = 45) -> dict:
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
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
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def sleep_until_reset(reset_at_iso: str) -> None:
    try:
        reset_dt = dt.datetime.fromisoformat(reset_at_iso.replace("Z", "+00:00"))
        wait_sec = max(5.0, (reset_dt - dt.datetime.now(dt.timezone.utc)).total_seconds() + 5.0)
    except Exception:
        wait_sec = 60.0
    log(f"[rate-limit] Sleeping {wait_sec:.0f}s until {reset_at_iso} ...")
    time.sleep(wait_sec)


def execute_page_with_retry(
    token: str,
    query: str,
    owner: str,
    repo_name: str,
    cursor: str | None,
    default_page_size: int,
    label: str,
) -> dict:
    page_size = default_page_size
    for attempt in range(1, 9):
        variables = {
            "owner": owner,
            "name": repo_name,
            "first": page_size,
            "after": cursor,
        }
        try:
            res = gql_request(token, query, variables)
            if "errors" in res and res["errors"]:
                err_types = {e.get("type", "") for e in res["errors"]}
                err_msg = "; ".join(e.get("message", str(e)) for e in res["errors"][:2])
                if "RATE_LIMITED" in err_types or "rate limit" in err_msg.lower():
                    rl = (res.get("data") or {}).get("rateLimit") or {}
                    sleep_until_reset(rl.get("resetAt", ""))
                    continue
                if "data" not in res or not res["data"]:
                    raise RuntimeError(f"GraphQL errors: {err_msg}")
            return res
        except urllib.error.HTTPError as e:
            code = e.code
            if code in (502, 503, 504):
                if page_size > 25:
                    page_size = 25
                elif page_size > 10:
                    page_size = 10
                wait = min(30, 2 * attempt)
                log(f"[{label}] HTTP {code}, shrinking page_size={page_size}, retry {attempt}/8 in {wait}s")
                time.sleep(wait)
                continue
            if code in (403, 429):
                retry_after = e.headers.get("Retry-After")
                wait = int(retry_after) + 2 if retry_after and retry_after.isdigit() else min(120, 15 * attempt)
                log(f"[{label}] HTTP {code} rate/abuse limit, retry {attempt}/8 in {wait}s")
                time.sleep(wait)
                continue
            body = ""
            try:
                body = e.read().decode("utf-8", errors="replace")[:300]
            except Exception:
                pass
            raise RuntimeError(f"[{label}] HTTP {code}: {body}") from e
        except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError) as e:
            if page_size > 25:
                page_size = 25
            wait = min(30, 2 * attempt)
            log(f"[{label}] Network/parse error ({type(e).__name__}: {e}), retry {attempt}/8 in {wait}s")
            time.sleep(wait)
    raise RuntimeError(f"[{label}] Exhausted retries at cursor={cursor}")


def normalize_pr(repo: str, node: dict) -> dict:
    return {
        "repo": repo,
        "number": node["number"],
        "title": node.get("title") or "",
        "url": node.get("url") or "",
        "state": node.get("state") or "",
        "is_draft": bool(node.get("isDraft")),
        "author": (node.get("author") or {}).get("login"),
        "author_association": node.get("authorAssociation") or "",
        "created_at": node.get("createdAt"),
        "updated_at": node.get("updatedAt"),
        "merged_at": node.get("mergedAt"),
        "closed_at": node.get("closedAt"),
        "body": node.get("body") or "",
        "additions": node.get("additions") or 0,
        "deletions": node.get("deletions") or 0,
        "changed_files": node.get("changedFiles") or 0,
        "base_ref": node.get("baseRefName") or "",
        "head_ref": node.get("headRefName") or "",
        "milestone": (node.get("milestone") or {}).get("title"),
        "merge_commit_oid": (node.get("mergeCommit") or {}).get("oid"),
        "comments_count": (node.get("comments") or {}).get("totalCount", 0),
        "review_threads_count": (node.get("reviewThreads") or {}).get("totalCount", 0),
        "review_decision": node.get("reviewDecision"),
        "labels": [x["name"] for x in ((node.get("labels") or {}).get("nodes") or []) if x],
        "latest_reviews": [
            {
                "author": (r.get("author") or {}).get("login"),
                "state": r.get("state"),
                "submitted_at": r.get("submittedAt"),
            }
            for r in ((node.get("latestReviews") or {}).get("nodes") or [])
            if r
        ],
        "closing_issues": [
            x["number"] for x in ((node.get("closingIssuesReferences") or {}).get("nodes") or []) if x
        ],
    }


def normalize_issue(repo: str, node: dict) -> dict:
    return {
        "repo": repo,
        "number": node["number"],
        "title": node.get("title") or "",
        "url": node.get("url") or "",
        "state": node.get("state") or "",
        "state_reason": node.get("stateReason"),
        "author": (node.get("author") or {}).get("login"),
        "author_association": node.get("authorAssociation") or "",
        "created_at": node.get("createdAt"),
        "updated_at": node.get("updatedAt"),
        "closed_at": node.get("closedAt"),
        "body": node.get("body") or "",
        "milestone": (node.get("milestone") or {}).get("title"),
        "comments_count": (node.get("comments") or {}).get("totalCount", 0),
        "reactions_count": (node.get("reactions") or {}).get("totalCount", 0),
        "labels": [x["name"] for x in ((node.get("labels") or {}).get("nodes") or []) if x],
    }


def save_state(state_path: Path, state: dict) -> None:
    tmp = state_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, state_path)


def crawl_repo(token: str, fw: dict) -> dict:
    name = fw["name"]
    repo = fw["repo"]
    owner, repo_name = repo.split("/")
    assert CTX is not None
    raw_dir = CTX.raw_dir(name)
    raw_dir.mkdir(parents=True, exist_ok=True)
    state_path = raw_dir / "state.json"
    prs_path = raw_dir / "prs.jsonl"
    issues_path = raw_dir / "issues.jsonl"

    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
    state.setdefault("name", name)
    state.setdefault("repo", repo)

    t0 = time.time()

    # 1. Crawl PRs
    if not state.get("prs_done"):
        cursor = state.get("pr_cursor")
        fetched = state.get("prs_fetched", 0)
        page_num = state.get("pr_pages", 0)
        total_cost = state.get("pr_graphql_cost", 0)
        while True:
            res = execute_page_with_retry(token, PR_QUERY, owner, repo_name, cursor, 50, f"{name}:PR")
            data = res["data"]
            rl = data["rateLimit"]
            pr_conn = data["repository"]["pullRequests"]
            nodes = [n for n in pr_conn["nodes"] if n is not None]

            with prs_path.open("a", encoding="utf-8") as fout:
                for n in nodes:
                    fout.write(json.dumps(normalize_pr(repo, n), ensure_ascii=False) + "\n")

            fetched += len(nodes)
            page_num += 1
            total_cost += rl.get("cost", 0)
            has_next = pr_conn["pageInfo"]["hasNextPage"]
            cursor = pr_conn["pageInfo"]["endCursor"]

            state.update(
                {
                    "prs_github_total": pr_conn["totalCount"],
                    "prs_fetched": fetched,
                    "pr_pages": page_num,
                    "pr_cursor": cursor,
                    "pr_graphql_cost": total_cost,
                    "prs_done": not has_next,
                    "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                }
            )
            save_state(state_path, state)

            if page_num % 10 == 0 or not has_next:
                log(
                    f"[PR]    {name:<10} {fetched:>5}/{pr_conn['totalCount']:<5} "
                    f"(pages={page_num}, cost={total_cost}, rem={rl['remaining']})"
                )

            if rl["remaining"] < 100 and has_next:
                sleep_until_reset(rl["resetAt"])
            if not has_next:
                break

    # 2. Crawl Issues
    if not state.get("issues_done"):
        cursor = state.get("issue_cursor")
        fetched = state.get("issues_fetched", 0)
        page_num = state.get("issue_pages", 0)
        total_cost = state.get("issue_graphql_cost", 0)
        while True:
            res = execute_page_with_retry(token, ISSUE_QUERY, owner, repo_name, cursor, 100, f"{name}:ISSUE")
            data = res["data"]
            rl = data["rateLimit"]
            issue_conn = data["repository"]["issues"]
            nodes = [n for n in issue_conn["nodes"] if n is not None]

            with issues_path.open("a", encoding="utf-8") as fout:
                for n in nodes:
                    fout.write(json.dumps(normalize_issue(repo, n), ensure_ascii=False) + "\n")

            fetched += len(nodes)
            page_num += 1
            total_cost += rl.get("cost", 0)
            has_next = issue_conn["pageInfo"]["hasNextPage"]
            cursor = issue_conn["pageInfo"]["endCursor"]

            state.update(
                {
                    "issues_github_total": issue_conn["totalCount"],
                    "issues_fetched": fetched,
                    "issue_pages": page_num,
                    "issue_cursor": cursor,
                    "issue_graphql_cost": total_cost,
                    "issues_done": not has_next,
                    "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                }
            )
            save_state(state_path, state)

            if page_num % 5 == 0 or not has_next:
                log(
                    f"[ISSUE] {name:<10} {fetched:>5}/{issue_conn['totalCount']:<5} "
                    f"(pages={page_num}, cost={total_cost}, rem={rl['remaining']})"
                )

            if rl["remaining"] < 100 and has_next:
                sleep_until_reset(rl["resetAt"])
            if not has_next:
                break

    elapsed = time.time() - t0
    log(
        f"[DONE]  {name:<10} PRs={state.get('prs_fetched')}/{state.get('prs_github_total')} "
        f"Issues={state.get('issues_fetched')}/{state.get('issues_github_total')} in {elapsed:.1f}s"
    )
    return state


def main() -> None:
    global CTX
    CTX, selected = parse_funnel_args("Crawl full PR and Issue metadata via GraphQL.", require_run_id=False)
    token = get_token()
    fws = load_repos(CTX.topic_dir, selected, ctx=CTX)

    # Run 3 repos concurrently to balance speed vs GitHub GraphQL secondary rate limits
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(crawl_repo, token, fw): fw["name"] for fw in fws}
        for fut in concurrent.futures.as_completed(futs):
            fut.result()

    log("\n[graphql] All selected repositories finished.")


if __name__ == "__main__":
    main()
