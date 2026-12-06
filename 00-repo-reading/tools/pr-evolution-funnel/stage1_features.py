#!/usr/bin/env python3
"""Stage 1: Objective Feature Store for PR Evolution Funnel.

Reads Stage 0 raw/*.jsonl + funnel_config/{domains,noise_rules}.json and emits:
  - frameworks/<fw>/filtered/01_features.jsonl   (1:1 with prs.jsonl, zero filtering)
  - frameworks/<fw>/filtered/01_feature_audit.md (per-repo feature QA report)
  - comparison/01_global_feature_audit.md        (cross-repo concept hit matrix & QA)

Zero subjective weights, zero truncation, 100% Python stdlib.
"""

from __future__ import annotations

import bisect
import collections
import datetime as dt
import json
import math
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RunContext, load_repos, parse_funnel_args, provenance_header, snapshot_configs

REF_RE = re.compile(r"(?P<prefix>(?:pr|pull|fix(?:es|ed)?|close[sd]?|resolve[sd]?|ref(?:s)?|see)\s+)?(?<![A-Za-z0-9_/])#(?P<num>\d+)\b", re.IGNORECASE)


def compile_union(patterns: list[str]) -> re.Pattern:
    return re.compile("|".join(f"(?:{p})" for p in patterns), re.IGNORECASE)


def parse_iso_ts(s: str | None) -> float:
    if not s:
        return 0.0
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except Exception:
        return 0.0


def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def percentile(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(round((len(s) - 1) * p))))
    return float(s[idx])


def classify_file(path: str, core_roots: list[str], rules: dict) -> dict:
    p = path.strip().strip('"')
    p_low = p.lower()
    ext = Path(p_low).suffix

    is_docs = any(p_low.startswith(pref.lower()) for pref in rules["docs_prefixes"]) or ext in rules["docs_extensions"]
    is_test = any(p_low.startswith(pref.lower()) for pref in rules["tests_prefixes"]) or "/tests/" in p_low or Path(p_low).name.startswith("test_")
    is_ci = any(p_low.startswith(pref.lower()) or Path(p_low).name.lower().startswith(pref.lower()) for pref in rules["ci_and_build_prefixes"])
    is_example = any(p_low.startswith(pref.lower()) for pref in rules["examples_prefixes"])
    is_code = ext in rules["code_extensions"]

    core_module = None
    is_core = False
    for root in core_roots:
        if p.startswith(root):
            is_core = True
            rest = p[len(root) :]
            parts = [x for x in rest.split("/") if x]
            root_clean = root.rstrip("/")
            if len(parts) >= 2:
                core_module = f"{root_clean}/{parts[0]}"
            elif len(parts) == 1:
                core_module = f"{root_clean}/(root)"
            else:
                core_module = root_clean
            break

    return {
        "path": p,
        "is_docs": is_docs,
        "is_test": is_test,
        "is_ci": is_ci,
        "is_example": is_example,
        "is_code": is_code,
        "is_core": is_core and not is_test and not is_docs,
        "core_module": core_module if (is_core and not is_test and not is_docs) else None,
    }


def build_file_lineage(commits: list[dict], core_roots: list[str], rules: dict) -> dict:
    """Walk commits chronologically (oldest -> newest) to track rename lineage,
    file survival at HEAD, downstream touch timestamps, and module co-change history.
    """
    ordered = sorted(commits, key=lambda c: parse_iso_ts(c.get("committer_date") or c.get("author_date")))
    repo_latest_ts = max((parse_iso_ts(c.get("committer_date") or c.get("author_date")) for c in ordered), default=0.0)

    next_eid = 1
    current_path_to_eid: dict[str, int] = {}
    any_path_to_eid: dict[str, int] = {}
    eid_alive: dict[int, bool] = {}
    eid_created_ts: dict[int, float] = {}
    eid_deleted_ts: dict[int, float] = {}
    eid_touch_ts: dict[int, list[float]] = collections.defaultdict(list)
    module_commit_ts: dict[str, list[float]] = collections.defaultdict(list)
    pair_commit_ts: dict[tuple[str, str], list[float]] = collections.defaultdict(list)

    for c in ordered:
        ts = parse_iso_ts(c.get("committer_date") or c.get("author_date"))
        touched_modules = set()
        for fobj in c.get("files") or []:
            st = (fobj.get("status") or "M").upper()
            path = (fobj.get("path") or "").strip().strip('"')
            old_path = (fobj.get("old_path") or "").strip().strip('"')
            if not path:
                continue

            info = classify_file(path, core_roots, rules)
            if info["core_module"]:
                touched_modules.add(info["core_module"])

            if st == "R" and old_path:
                eid = current_path_to_eid.pop(old_path, None) or any_path_to_eid.get(old_path)
                if eid is None:
                    eid = next_eid
                    next_eid += 1
                    eid_created_ts[eid] = ts
                current_path_to_eid[path] = eid
                any_path_to_eid[old_path] = eid
                any_path_to_eid[path] = eid
                eid_alive[eid] = True
                eid_deleted_ts.pop(eid, None)
                eid_touch_ts[eid].append(ts)
            elif st == "A":
                eid = current_path_to_eid.get(path)
                if eid is None:
                    eid = next_eid
                    next_eid += 1
                    eid_created_ts[eid] = ts
                current_path_to_eid[path] = eid
                any_path_to_eid[path] = eid
                eid_alive[eid] = True
                eid_deleted_ts.pop(eid, None)
                eid_touch_ts[eid].append(ts)
            elif st == "D":
                eid = current_path_to_eid.pop(path, None) or any_path_to_eid.get(path)
                if eid is not None:
                    eid_alive[eid] = False
                    eid_deleted_ts[eid] = ts
                    eid_touch_ts[eid].append(ts)
            else:
                eid = current_path_to_eid.get(path)
                if eid is None:
                    eid = next_eid
                    next_eid += 1
                    eid_created_ts[eid] = ts
                    current_path_to_eid[path] = eid
                any_path_to_eid[path] = eid
                eid_alive[eid] = True
                eid_touch_ts[eid].append(ts)

        if touched_modules:
            mods = sorted(touched_modules)
            for m in mods:
                module_commit_ts[m].append(ts)
            if 2 <= len(mods) <= 8:
                for i in range(len(mods)):
                    for j in range(i + 1, len(mods)):
                        pair_commit_ts[(mods[i], mods[j])].append(ts)

    for lst in eid_touch_ts.values():
        lst.sort()
    for lst in module_commit_ts.values():
        lst.sort()
    for lst in pair_commit_ts.values():
        lst.sort()

    return {
        "repo_latest_ts": repo_latest_ts,
        "any_path_to_eid": any_path_to_eid,
        "eid_alive": eid_alive,
        "eid_created_ts": eid_created_ts,
        "eid_deleted_ts": eid_deleted_ts,
        "eid_touch_ts": eid_touch_ts,
        "module_commit_ts": module_commit_ts,
        "pair_commit_ts": pair_commit_ts,
    }


def count_in_window(sorted_ts: list[float], lo: float, hi: float) -> int:
    if not sorted_ts:
        return 0
    return bisect.bisect_right(sorted_ts, hi) - bisect.bisect_left(sorted_ts, lo)


def compute_cochange_decoupling(modules: list[str], pr_ts: float, lineage: dict) -> float:
    """Positive score if pairwise co-change ratio of touched modules drops in the 90d after PR
    compared to 90d before PR. Returns 0.0 if insufficient history.
    """
    if len(modules) < 2 or len(modules) > 8 or pr_ts <= 0:
        return 0.0
    win = 90 * 86400.0
    mod_ts = lineage["module_commit_ts"]
    pair_ts = lineage["pair_commit_ts"]
    deltas = []
    mods = sorted(modules)
    for i in range(len(mods)):
        for j in range(i + 1, len(mods)):
            a, b = mods[i], mods[j]
            ab_pre = count_in_window(pair_ts.get((a, b), []), pr_ts - win, pr_ts - 1)
            a_pre = count_in_window(mod_ts.get(a, []), pr_ts - win, pr_ts - 1)
            b_pre = count_in_window(mod_ts.get(b, []), pr_ts - win, pr_ts - 1)
            denom_pre = min(a_pre, b_pre)
            if denom_pre < 5 or ab_pre < 3:
                continue
            ab_post = count_in_window(pair_ts.get((a, b), []), pr_ts + 1, pr_ts + win)
            a_post = count_in_window(mod_ts.get(a, []), pr_ts + 1, pr_ts + win)
            b_post = count_in_window(mod_ts.get(b, []), pr_ts + 1, pr_ts + win)
            denom_post = min(a_post, b_post)
            if denom_post < 5:
                continue
            rate_pre = ab_pre / denom_pre
            rate_post = ab_post / denom_post
            deltas.append(rate_pre - rate_post)
    if not deltas:
        return 0.0
    return round(sum(deltas) / len(deltas), 4)


def process_repo(
    ctx: RunContext,
    fw: dict,
    domains_cfg: dict,
    noise_rules: dict,
    compiled_domains: dict[str, re.Pattern],
    compiled_concepts: dict[str, re.Pattern],
    compiled_graveyard: re.Pattern,
    compiled_rfc: re.Pattern,
    compiled_cosmetic: re.Pattern,
) -> dict:
    name = fw["name"]
    repo = fw["repo"]
    raw_dir = ctx.raw_dir(name)
    filt_dir = ctx.fw_out_dir(name)
    filt_dir.mkdir(parents=True, exist_ok=True)

    prs = load_jsonl(raw_dir / "prs.jsonl")
    issues = load_jsonl(raw_dir / "issues.jsonl")
    commits = load_jsonl(raw_dir / "commits.jsonl")
    links_path = raw_dir / "issue_pr_links.json"
    issue_pr_links: dict[str, list[int]] = json.loads(links_path.read_text(encoding="utf-8")) if links_path.exists() else {}

    core_roots = noise_rules["repo_core_roots"].get(name, [f"{name}/"])
    lineage = build_file_lineage(commits, core_roots, noise_rules)
    repo_latest_ts = max(lineage["repo_latest_ts"], max((parse_iso_ts(p.get("created_at")) for p in prs), default=0.0))

    # Build issue map & RFC issue flags
    issue_map = {i["number"]: i for i in issues}
    rfc_issue_nums = set()
    for i in issues:
        itxt = (i.get("title") or "") + " " + " ".join(i.get("labels") or [])
        if compiled_rfc.search(itxt):
            rfc_issue_nums.add(i["number"])

    # Identify core authors: OWNER/MEMBER/COLLABORATOR or top 15% merged PR authors (min 5 merged PRs)
    merged_author_counts = collections.Counter(
        p.get("author") for p in prs if p.get("state") == "MERGED" and p.get("author")
    )
    active_authors = sorted(merged_author_counts.items(), key=lambda x: -x[1])
    top_k = max(3, int(len(active_authors) * 0.15))
    core_authors = {a for a, cnt in active_authors[:top_k] if cnt >= 5}
    for p in prs:
        if p.get("author") and p.get("author_association") in ("OWNER", "MEMBER", "COLLABORATOR"):
            core_authors.add(p["author"])

    # Build causal citation in-degree graph across PRs and Issues
    # Filters out "#1..#9" list false positives unless explicitly prefixed (e.g. "PR #3", "fixes #5")
    # and requires citing item to be created AFTER target PR.
    pr_created_ts = {p["number"]: parse_iso_ts(p.get("created_at")) for p in prs}
    in_degree = collections.Counter()
    for p in prs:
        p_ts = pr_created_ts[p["number"]]
        txt = (p.get("title") or "") + "\n" + (p.get("body") or "")[:3000]
        seen = set()
        for m in REF_RE.finditer(txt):
            ref = int(m.group("num"))
            has_prefix = bool(m.group("prefix"))
            if ref < 10 and not has_prefix:
                continue
            if ref in pr_created_ts and ref != p["number"] and ref not in seen:
                if p_ts >= pr_created_ts[ref]:
                    in_degree[ref] += 1
                    seen.add(ref)
    for i in issues:
        i_ts = parse_iso_ts(i.get("created_at"))
        txt = (i.get("title") or "") + "\n" + (i.get("body") or "")[:3000]
        seen = set()
        for m in REF_RE.finditer(txt):
            ref = int(m.group("num"))
            has_prefix = bool(m.group("prefix"))
            if ref < 10 and not has_prefix:
                continue
            if ref in pr_created_ts and ref not in seen:
                if i_ts >= pr_created_ts[ref]:
                    in_degree[ref] += 1
                    seen.add(ref)

    bot_subs = [s.lower() for s in noise_rules["bot_author_substrings"]]
    noise_labels = {lb.lower() for lb in noise_rules["exclude_labels_noise"]}
    features_out = []
    concept_hits = collections.Counter()
    primary_concept_hits = collections.Counter()
    domain_hits = collections.Counter()

    for p in prs:
        num = p["number"]
        title = p.get("title") or ""
        body = p.get("body") or ""
        labels = p.get("labels") or []
        labels_low = {lb.lower() for lb in labels}
        author = p.get("author") or ""
        author_low = author.lower()
        created_ts = parse_iso_ts(p.get("created_at"))
        merged_ts = parse_iso_ts(p.get("merged_at"))
        ref_ts = merged_ts if merged_ts > 0 else created_ts
        age_days = max(0.0, (repo_latest_ts - ref_ts) / 86400.0) if ref_ts > 0 else 0.0

        files = p.get("files") or []
        classified = [classify_file(f.get("path") or "", core_roots, noise_rules) for f in files if f.get("path")]
        n_files = len(classified)

        core_files = [c for c in classified if c["is_core"]]
        core_modules = sorted({c["core_module"] for c in core_files if c["core_module"]})
        new_core_files = []
        del_core_files = []
        for fobj, cinfo in zip(files, classified):
            if not cinfo["is_core"]:
                continue
            st = (fobj.get("status") or "M").upper()
            if st == "A":
                new_core_files.append(cinfo["path"])
            elif st == "D":
                del_core_files.append(cinfo["path"])

        is_bot = any(sub in author_low for sub in bot_subs) or p.get("author_association") == "BOT"
        is_docs_only = n_files > 0 and all(c["is_docs"] for c in classified)
        is_tests_only = n_files > 0 and all(c["is_test"] for c in classified)
        is_ci_only = n_files > 0 and all(c["is_ci"] for c in classified)
        is_examples_only = n_files > 0 and all(c["is_example"] or c["is_docs"] for c in classified)
        is_deps_only = ("dependencies" in labels_low) or (
            n_files > 0 and all(Path(c["path"]).name.lower() in ("pyproject.toml", "uv.lock", "poetry.lock", "requirements.txt") for c in classified)
        )
        has_noise_label = bool(labels_low & noise_labels)

        additions = int(p.get("additions") or 0)
        deletions = int(p.get("deletions") or 0)
        churn = additions + deletions
        log_churn = round(math.log1p(churn), 4)
        delete_ratio = round(deletions / churn, 4) if churn > 0 else 0.0
        core_code_ratio = round(len(core_files) / n_files, 4) if n_files > 0 else 0.0

        # Survival & downstream gravity (using rename lineage!)
        created_eids = [lineage["any_path_to_eid"][fp] for fp in new_core_files if fp in lineage["any_path_to_eid"]]
        touched_core_eids = list({lineage["any_path_to_eid"][c["path"]] for c in core_files if c["path"] in lineage["any_path_to_eid"]})

        if created_eids:
            survived = sum(1 for eid in created_eids if lineage["eid_alive"].get(eid, False))
            created_files_survived_ratio = round(survived / len(created_eids), 4)
            lifespans = []
            for eid in created_eids:
                end_ts = repo_latest_ts if lineage["eid_alive"].get(eid, False) else lineage["eid_deleted_ts"].get(eid, ref_ts)
                lifespans.append(max(0.0, (end_ts - ref_ts) / 86400.0))
            created_files_lifespan_days = round(sum(lifespans) / len(lifespans), 1)
        else:
            created_files_survived_ratio = None
            created_files_lifespan_days = 0.0

        # Downstream touches on newly created core files (or modified core files if none newly created)
        target_eids = created_eids if created_eids else touched_core_eids[:15]
        ds_90d = 0
        ds_total = 0
        if p.get("state") == "MERGED" and ref_ts > 0 and target_eids:
            win90 = ref_ts + 90 * 86400.0
            for eid in target_eids:
                ts_list = lineage["eid_touch_ts"].get(eid, [])
                ds_90d += count_in_window(ts_list, ref_ts + 60, win90)
                ds_total += count_in_window(ts_list, ref_ts + 60, repo_latest_ts + 1)

        # Linked issues & competition
        linked_issues = set(p.get("closing_issues") or [])
        scan_refs = title + "\n" + body[:3000]
        for m in REF_RE.finditer(scan_refs):
            inum = int(m.group("num"))
            if inum in issue_map and inum != num:
                linked_issues.add(inum)
        comp_sizes = [len(issue_pr_links.get(str(inum), [])) for inum in linked_issues]
        linked_issue_competition_size = max(comp_sizes) if comp_sizes else 0

        # RFC, cosmetic chore & graveyard signals
        pr_hdr = title + " " + " ".join(labels)
        is_rfc_explicit = bool(compiled_rfc.search(pr_hdr)) or any(inum in rfc_issue_nums for inum in linked_issues)
        is_cosmetic_chore = bool(compiled_cosmetic.search(title))
        is_revert = bool(re.search(r"\brevert\b", title, re.IGNORECASE))
        is_deprecation_or_removal = bool(compiled_graveyard.search(title))

        # Consensus / engagement
        reviews = p.get("latest_reviews") or []
        reviewers = {r.get("author") for r in reviews if r.get("author") and r.get("author") != author}
        chg_req = sum(1 for r in reviews if r.get("state") == "CHANGES_REQUESTED")
        core_rev = any(rv in core_authors for rv in reviewers)

        # Co-change decoupling (only for merged multi-module PRs)
        cochange_decoupling = (
            compute_cochange_decoupling(core_modules, ref_ts, lineage)
            if (p.get("state") == "MERGED" and len(core_modules) >= 2)
            else 0.0
        )

        # Domain & Concept matching: split primary (title + labels + core paths) vs broad (+ body[:1500])
        primary_text = title + "\n" + " ".join(labels) + "\n" + " ".join(c["path"] for c in core_files[:20])
        broad_text = primary_text + "\n" + body[:1500]
        primary_domains = [dk for dk, pat in compiled_domains.items() if pat.search(primary_text)]
        matched_domains = [dk for dk, pat in compiled_domains.items() if pat.search(broad_text)]
        primary_concepts = [ck for ck, pat in compiled_concepts.items() if pat.search(primary_text)]
        matched_concepts = [ck for ck, pat in compiled_concepts.items() if pat.search(broad_text)]
        for dk in matched_domains:
            domain_hits[dk] += 1
        for ck in matched_concepts:
            concept_hits[ck] += 1
        for ck in primary_concepts:
            primary_concept_hits[ck] += 1

        feat = {
            "repo": repo,
            "framework": name,
            "number": num,
            "title": title,
            "url": p.get("url") or "",
            "state": p.get("state") or "",
            "is_draft": bool(p.get("is_draft")),
            "author": author,
            "author_is_core": author in core_authors,
            "created_at": p.get("created_at"),
            "merged_at": p.get("merged_at"),
            "age_days": round(age_days, 1),
            "labels": labels,
            # Noise flags
            "is_bot": is_bot,
            "is_docs_only": is_docs_only,
            "is_tests_only": is_tests_only,
            "is_ci_only": is_ci_only,
            "is_examples_only": is_examples_only,
            "is_deps_only": is_deps_only,
            "is_cosmetic_chore": is_cosmetic_chore,
            "has_noise_label": has_noise_label,
            # Impact features
            "changed_files": n_files,
            "core_files_count": len(core_files),
            "core_code_ratio": core_code_ratio,
            "touched_core_modules": core_modules,
            "cross_module_fanout": len(core_modules),
            "new_core_files_count": len(new_core_files),
            "deleted_core_files_count": len(del_core_files),
            "additions": additions,
            "deletions": deletions,
            "log_churn": log_churn,
            "delete_ratio": delete_ratio,
            # Survival & graveyard features
            "created_files_survived_ratio": created_files_survived_ratio,
            "created_files_lifespan_days": created_files_lifespan_days,
            "downstream_touch_count_90d": ds_90d,
            "downstream_touch_count_total": ds_total,
            "is_revert": is_revert,
            "is_deprecation_or_removal": is_deprecation_or_removal,
            "cochange_decoupling_score": cochange_decoupling,
            # Graph & competition features
            "in_degree_citations": int(in_degree.get(num, 0)),
            "linked_issues": sorted(linked_issues),
            "linked_issue_competition_size": linked_issue_competition_size,
            "is_rfc_explicit": is_rfc_explicit,
            # Consensus features
            "comments_count": int(p.get("comments_count") or 0),
            "review_threads_count": int(p.get("review_threads_count") or 0),
            "unique_reviewers_count": len(reviewers),
            "core_reviewer_participated": core_rev,
            "changes_requested_count": chg_req,
            # Domain & concept probes
            "primary_domains": primary_domains,
            "matched_domains": matched_domains,
            "primary_concepts": primary_concepts,
            "matched_concepts": matched_concepts,
        }
        features_out.append(feat)

    # Atomic write 01_features.jsonl
    feat_path = filt_dir / "01_features.jsonl"
    tmp_path = filt_dir / "01_features.jsonl.tmp"
    with tmp_path.open("w", encoding="utf-8") as fout:
        for rec in features_out:
            fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
    os.replace(tmp_path, feat_path)

    # Generate per-repo 01_feature_audit.md
    n_total = len(features_out)
    non_noise = [
        f for f in features_out
        if not (f["is_bot"] or f["is_docs_only"] or f["is_ci_only"] or f["is_deps_only"] or f["is_cosmetic_chore"])
        and f["core_files_count"] > 0
    ]
    rev_cov = sum(1 for f in features_out if f["review_threads_count"] > 0 or f["unique_reviewers_count"] > 0) / max(1, n_total)
    surv_vals = [f["created_files_survived_ratio"] for f in features_out if f["created_files_survived_ratio"] is not None]

    def stat_row(label: str, key: str) -> str:
        vals = [float(f[key]) for f in features_out]
        nz = sum(1 for v in vals if v > 0)
        return f"| `{label}` | {nz}/{n_total} ({100*nz/max(1,n_total):.1f}%) | {percentile(vals,0.5):.2f} | {percentile(vals,0.9):.2f} | {percentile(vals,0.99):.2f} | {max(vals) if vals else 0:.2f} |"

    def top_list(key: str, limit: int = 8, only_core: bool = True) -> list[str]:
        pool = non_noise if only_core else features_out
        top = sorted(pool, key=lambda x: (-x[key], -x["core_files_count"]))[:limit]
        return [
            f"- `#{x['number']}` [{x['state']}] **{key}={x[key]}** | fanout={x['cross_module_fanout']} | core={x['core_files_count']} | {x['title'][:90]}"
            for x in top
        ]

    audit_lines = [
        f"# Stage 1 特征工程审计报告：`{name}` (`{repo}`)\n",
        f"- **总 PR 数**: {n_total} | **含核心代码非噪音 PR**: {len(non_noise)} ({100*len(non_noise)/max(1,n_total):.1f}%)",
        f"- **Core Maintainer 识别数**: {len(core_authors)} 人 | **Review 覆盖率**: {100*rev_cov:.1f}%",
        f"- **含新建核心文件 PR 数**: {len(surv_vals)} | **平均 Rename 追踪后文件存活率**: {100*(sum(surv_vals)/len(surv_vals)) if surv_vals else 0:.1f}%\n",
        "## 1. 噪音与结构标记分布\n",
        f"- `is_bot`: {sum(1 for f in features_out if f['is_bot'])}",
        f"- `is_docs_only`: {sum(1 for f in features_out if f['is_docs_only'])}",
        f"- `is_tests_only`: {sum(1 for f in features_out if f['is_tests_only'])}",
        f"- `is_ci_only`: {sum(1 for f in features_out if f['is_ci_only'])}",
        f"- `is_deps_only`: {sum(1 for f in features_out if f['is_deps_only'])}",
        f"- `is_cosmetic_chore`: {sum(1 for f in features_out if f['is_cosmetic_chore'])}",
        f"- `is_rfc_explicit`: {sum(1 for f in features_out if f['is_rfc_explicit'])}",
        f"- `linked_issue_competition_size >= 2`: {sum(1 for f in features_out if f['linked_issue_competition_size'] >= 2)}",
        f"- `is_revert / is_deprecation_or_removal`: {sum(1 for f in features_out if f['is_revert'])} / {sum(1 for f in features_out if f['is_deprecation_or_removal'])}\n",
        "## 2. 核心数值特征分布\n",
        "| 特征 | 非零数 (%) | P50 | P90 | P99 | Max |",
        "| :--- | --: | --: | --: | --: | --: |",
        stat_row("core_files_count", "core_files_count"),
        stat_row("cross_module_fanout", "cross_module_fanout"),
        stat_row("new_core_files_count", "new_core_files_count"),
        stat_row("log_churn", "log_churn"),
        stat_row("downstream_touch_count_90d", "downstream_touch_count_90d"),
        stat_row("downstream_touch_count_total", "downstream_touch_count_total"),
        stat_row("in_degree_citations", "in_degree_citations"),
        stat_row("review_threads_count", "review_threads_count"),
        stat_row("comments_count", "comments_count"),
        stat_row("cochange_decoupling_score", "cochange_decoupling_score"),
        "\n## 3. 极值样本抽检（验证特征没有算歪）\n",
        "### Top 8 · 跨模块扇出 (`cross_module_fanout`)",
        *top_list("cross_module_fanout"),
        "\n### Top 8 · 后续引用引力 (`in_degree_citations`)",
        *top_list("in_degree_citations"),
        "\n### Top 8 · 下游增量修改热度 (`downstream_touch_count_total`)",
        *top_list("downstream_touch_count_total"),
        "\n### Top 8 · 评审讨论线程 (`review_threads_count`)",
        *top_list("review_threads_count"),
        "\n### Top 8 · 模块共变打破重构 (`cochange_decoupling_score`)",
        *top_list("cochange_decoupling_score"),
    ]
    (filt_dir / "01_feature_audit.md").write_text(
        provenance_header(ctx, "framework") + "\n".join(audit_lines) + "\n", encoding="utf-8"
    )

    return {
        "name": name,
        "repo": repo,
        "total": n_total,
        "non_noise_core": len(non_noise),
        "review_cov": rev_cov,
        "avg_survival": (sum(surv_vals) / len(surv_vals)) if surv_vals else 0.0,
        "rfc_explicit": sum(1 for f in features_out if f["is_rfc_explicit"]),
        "comp_prs": sum(1 for f in features_out if f["linked_issue_competition_size"] >= 2),
        "graveyard_cand": sum(1 for f in features_out if f["is_revert"] or f["is_deprecation_or_removal"]),
        "domain_hits": domain_hits,
        "concept_hits": concept_hits,
        "primary_concept_hits": primary_concept_hits,
    }


def main() -> None:
    t0 = time.time()
    ctx, selected = parse_funnel_args(
        "Stage 1: Build objective feature store for PR Evolution Funnel.", require_run_id=True
    )
    snapshot_configs(ctx)
    fws = load_repos(ctx.topic_dir, selected, ctx=ctx)
    domains_cfg = ctx.load_config_json("domains.json")
    noise_rules = ctx.load_config_json("noise_rules.json")

    compiled_domains = {k: compile_union(v["patterns"]) for k, v in domains_cfg["domains"].items()}
    compiled_concepts = {k: compile_union(v["patterns"]) for k, v in domains_cfg["concepts"].items()}
    compiled_graveyard = compile_union(noise_rules["graveyard_title_patterns"])
    compiled_rfc = compile_union(noise_rules["rfc_title_or_label_patterns"])
    compiled_cosmetic = compile_union(noise_rules.get("cosmetic_chore_title_patterns", ["$^"]))

    summaries = []
    for fw in fws:
        s = process_repo(
            ctx, fw, domains_cfg, noise_rules,
            compiled_domains, compiled_concepts, compiled_graveyard, compiled_rfc, compiled_cosmetic,
        )
        summaries.append(s)
        print(
            f"[stage1] {s['name']:<10} total={s['total']:<5} core_non_noise={s['non_noise_core']:<5} "
            f"surv={100*s['avg_survival']:5.1f}% rfc={s['rfc_explicit']:<3} comp={s['comp_prs']:<3} grave={s['graveyard_cand']}",
            flush=True,
        )

    # Write global audit report (concept hit matrix + domain hit matrix)
    fw_names = [s["name"] for s in summaries]
    lines = [
        "# Stage 1 全局特征工程审计报告\n",
        f"- **耗时**: {time.time() - t0:.2f}s | **框架数**: {len(summaries)}\n",
        "## 一、各仓库基础特征覆盖总览\n",
        "| 框架 | 总 PR | 核心非噪音 PR (%) | Review 覆盖率 | Rename追踪后存活率 | 显式 RFC PR | 竞标组 PR | 墓地候选 PR |",
        "| :--- | --: | --: | --: | --: | --: | --: | --: |",
    ]
    for s in summaries:
        lines.append(
            f"| `{s['name']}` | {s['total']} | {s['non_noise_core']} ({100*s['non_noise_core']/max(1,s['total']):.1f}%) "
            f"| {100*s['review_cov']:.1f}% | {100*s['avg_survival']:.1f}% | {s['rfc_explicit']} | {s['comp_prs']} | {s['graveyard_cand']} |"
        )

    lines.append("\n## 二、Domain 探针命中矩阵（核查是否存在领域词表盲区）\n")
    lines.append("| Domain | " + " | ".join(f"`{n}`" for n in fw_names) + " | 合计 |")
    lines.append("| :--- | " + " | ".join("--:" for _ in fw_names) + " | --: |")
    for dk, dv in domains_cfg["domains"].items():
        vals = [s["domain_hits"][dk] for s in summaries]
        lines.append(f"| `{dk}` ({dv['label']}) | " + " | ".join(str(v) for v in vals) + f" | **{sum(vals)}** |")

    lines.append(f"\n## 三、{len(domains_cfg['concepts'])} 个关键概念跨仓精准命中矩阵（`primary_concepts`：标题/标签/核心路径）\n")
    lines.append("| 概念 | 归属 Domain | " + " | ".join(f"`{n}`" for n in fw_names) + " | 命中仓数 |")
    lines.append("| :--- | :--- | " + " | ".join("--:" for _ in fw_names) + " | --: |")
    for ck, cv in domains_cfg["concepts"].items():
        vals = [s["primary_concept_hits"][ck] for s in summaries]
        hit_repos = sum(1 for v in vals if v > 0)
        lines.append(
            f"| `{ck}` ({cv['label']}) | `{cv['domain'][:2]}` | "
            + " | ".join(str(v) for v in vals)
            + f" | **{hit_repos}/{len(fw_names)}** |"
        )

    ctx.comparison_dir.mkdir(parents=True, exist_ok=True)
    out_global = ctx.comparison_dir / "01_global_feature_audit.md"
    out_global.write_text(provenance_header(ctx, "comparison") + "\n".join(lines) + "\n", encoding="utf-8")
    print(f"\n[stage1] Wrote {out_global} in {time.time() - t0:.2f}s", flush=True)


if __name__ == "__main__":
    main()
