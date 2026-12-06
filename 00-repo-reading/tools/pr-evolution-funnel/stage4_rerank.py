#!/usr/bin/env python3
"""Stage 4: Diversity Re-ranking + Final Reading Shortlist + Competition & Graveyard Views.

Reads filtered/03_ranked.jsonl, filtered/02_graveyard.jsonl, raw/issues.jsonl,
raw/issue_pr_links.json, and funnel_config/{domains,ranking_policy}.json, emitting:
  - frameworks/<fw>/filtered/04_shortlist.jsonl
  - frameworks/<fw>/filtered/04_shortlist.md
  - frameworks/<fw>/filtered/04_rerank_audit.md
"""

from __future__ import annotations

import collections
import datetime as dt
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RunContext, load_repos, parse_funnel_args, provenance_header

GENERIC_TITLE_STOP = {
    "feat", "fix", "add", "refactor", "support", "for", "and", "the", "with", "into",
    "from", "make", "move", "use", "using", "update", "chore", "perf", "docs", "doc",
    "test", "tests", "config", "cfg", "wip", "misc", "core", "api", "new", "via",
}


def title_tokens(title: str) -> set[str]:
    return {t for t in re.findall(r"[a-z][a-z0-9_-]{2,}", (title or "").lower()) if t not in GENERIC_TITLE_STOP}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def pair_similarity(a: dict, b: dict) -> float:
    t_sim = jaccard(a["_title_toks"], b["_title_toks"])
    ma, mb = a["_mod_set"], b["_mod_set"]
    if not ma and not mb:
        return t_sim
    return 0.65 * t_sim + 0.35 * jaccard(ma, mb)


def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path: Path, items: list[dict]) -> None:
    tmp = path.with_suffix(".jsonl.tmp")
    with tmp.open("w", encoding="utf-8") as fout:
        for item in items:
            fout.write(json.dumps(item, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


def parse_ts(s: str | None) -> float:
    if not s:
        return 0.0
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except Exception:
        return 0.0


def assign_time_bucket(ts: float, min_ts: float, max_ts: float, n_buckets: int = 3) -> str:
    if max_ts <= min_ts or ts <= 0:
        return "T2_mid"
    ratio = (ts - min_ts) / (max_ts - min_ts)
    if ratio < 1.0 / 3.0:
        return "T1_early"
    if ratio < 2.0 / 3.0:
        return "T2_mid"
    return "T3_recent"


def rerank_repo(ctx: RunContext, fw: dict, domains_cfg: dict, policy: dict) -> dict:
    name = fw["name"]
    repo = fw["repo"]
    raw_dir = ctx.raw_dir(name)
    filt_dir = ctx.fw_out_dir(name)

    ranked = load_jsonl(filt_dir / "03_ranked.jsonl")
    graveyard = load_jsonl(filt_dir / "02_graveyard.jsonl")
    issues = load_jsonl(raw_dir / "issues.jsonl")
    issue_map = {i["number"]: i for i in issues}
    links_path = raw_dir / "issue_pr_links.json"
    issue_pr_links: dict[str, list[int]] = json.loads(links_path.read_text(encoding="utf-8")) if links_path.exists() else {}
    all_feats = load_jsonl(filt_dir / "01_features.jsonl")
    feat_by_num = {f["number"]: f for f in all_feats}

    cfg = policy["stage4_reranking"]
    target_cfg = cfg["shortlist_target_per_repo"]
    target_k = target_cfg["small_repo_target"] if len(all_feats) < target_cfg["small_repo_threshold_prs"] else target_cfg["default"]
    domain_min = cfg["domain_min_quota"]
    time_min = cfg["time_bucket_min_quota"]
    cold_slots = cfg["cold_start_reserved_slots"]
    max_per_concept = cfg["max_per_concept_cluster"]
    recent_days = policy["stage3_ranking"]["cold_start"]["recent_days"]
    mmr_cfg = cfg.get("mmr", {})
    mmr_enabled = bool(mmr_cfg.get("enabled", False))
    mmr_lambda = float(mmr_cfg.get("lambda", 0.78))
    mmr_hard_cap = float(mmr_cfg.get("max_similarity_hard_cap", 0.55))

    compiled_soft_caps = []
    for scg in cfg.get("soft_cap_groups", []):
        pats = scg.get("title_patterns") or []
        if pats:
            compiled_soft_caps.append(
                {
                    "name": scg["name"],
                    "max_slots": int(scg.get("max_slots", 6)),
                    "apply_only_when_unlabeled": bool(scg.get("apply_only_when_unlabeled", True)),
                    "regex": re.compile("|".join(f"(?:{p})" for p in pats), re.IGNORECASE),
                }
            )

    # Primary evolution pool: MERGED PRs + explicit OPEN RFCs (non-draft)
    main_pool = [
        r for r in ranked
        if r["state"] == "MERGED" or (r["state"] == "OPEN" and r["is_rfc_explicit"] and not r["is_draft"])
    ]
    ts_list = [parse_ts(r.get("merged_at") or r.get("created_at")) for r in main_pool if parse_ts(r.get("merged_at") or r.get("created_at")) > 0]
    min_ts = min(ts_list) if ts_list else 0.0
    max_ts = max(ts_list) if ts_list else 1.0

    for r in main_pool:
        r["_ts"] = parse_ts(r.get("merged_at") or r.get("created_at"))
        r["time_bucket"] = assign_time_bucket(r["_ts"], min_ts, max_ts)
        r["_title_toks"] = title_tokens(r.get("title", ""))
        r["_mod_set"] = set(r.get("touched_core_modules") or [])
        matched_caps = []
        has_primary = bool(r.get("primary_concepts"))
        for scg in compiled_soft_caps:
            if scg["apply_only_when_unlabeled"] and has_primary:
                continue
            if scg["regex"].search(r.get("title", "")):
                matched_caps.append(scg["name"])
        r["_soft_caps"] = matched_caps

    selected: list[dict] = []
    selected_raw: list[dict] = []
    selected_nums: set[int] = set()
    concept_usage = collections.Counter()
    issue_usage = collections.Counter()
    domain_usage = collections.Counter()
    bucket_usage = collections.Counter()
    soft_cap_usage = collections.Counter()
    soft_cap_limits = {scg["name"]: scg["max_slots"] for scg in compiled_soft_caps}

    def max_sim_to_selected(r: dict) -> float:
        if not selected_raw:
            return 0.0
        return max(pair_similarity(r, s) for s in selected_raw)

    def can_add(r: dict, strict_cluster: bool = True) -> bool:
        if r["number"] in selected_nums:
            return False
        if strict_cluster:
            p_concepts = r.get("primary_concepts") or []
            if p_concepts and all(concept_usage[ck] >= max_per_concept for ck in p_concepts):
                return False
            for inum in r.get("linked_issues") or []:
                if issue_usage[inum] >= 2:
                    return False
            for sc_name in r.get("_soft_caps") or []:
                if soft_cap_usage[sc_name] >= soft_cap_limits[sc_name]:
                    return False
            if mmr_enabled and max_sim_to_selected(r) >= mmr_hard_cap:
                return False
        return True

    def add_item(r: dict, reason: str) -> None:
        sim_val = max_sim_to_selected(r)
        item = {k: v for k, v in r.items() if not k.startswith("_")}
        item["selection_reason"] = reason
        item["mmr_max_sim"] = round(sim_val, 3)
        selected.append(item)
        selected_raw.append(r)
        selected_nums.add(r["number"])
        for ck in r.get("primary_concepts") or []:
            concept_usage[ck] += 1
        for inum in r.get("linked_issues") or []:
            issue_usage[inum] += 1
        for sc_name in r.get("_soft_caps") or []:
            soft_cap_usage[sc_name] += 1
        doms = r.get("primary_domains") or r.get("matched_domains") or []
        for d in doms:
            domain_usage[d] += 1
        bucket_usage[r["time_bucket"]] += 1

    # Phase A: Cold-start frontier slots (recent 90d)
    recent_cands = [r for r in main_pool if (r.get("age_days") or 999) <= recent_days]
    added_cold = 0
    for r in recent_cands:
        if added_cold >= cold_slots or len(selected) >= target_k:
            break
        if can_add(r, strict_cluster=True):
            add_item(r, "phaseA_cold_start_frontier")
            added_cold += 1

    # Phase B: Domain floor quota across all configured domains
    for dk in domains_cfg["domains"].keys():
        if len(selected) >= target_k:
            break
        cands = [
            r for r in main_pool
            if dk in (r.get("primary_domains") or []) or dk in (r.get("matched_domains") or [])
        ]
        # Prefer primary_domains match first, then arch_score
        cands.sort(key=lambda x: (0 if dk in (x.get("primary_domains") or []) else 1, -x["arch_score"]))
        for r in cands:
            if domain_usage[dk] >= domain_min or len(selected) >= target_k:
                break
            if can_add(r, strict_cluster=True):
                add_item(r, f"phaseB_domain_floor:{dk[:2]}")

    # Phase C: Time-bucket floor quota
    for tb in ["T1_early", "T2_mid", "T3_recent"]:
        if len(selected) >= target_k:
            break
        cands = [r for r in main_pool if r["time_bucket"] == tb]
        for r in cands:
            if bucket_usage[tb] >= time_min or len(selected) >= target_k:
                break
            if can_add(r, strict_cluster=True):
                add_item(r, f"phaseC_time_floor:{tb}")

    # Phase D: Fill remaining slots (greedy MMR in strict pass when enabled, then relaxed fill)
    if mmr_enabled:
        while len(selected) < target_k:
            best_cand = None
            best_mmr = -1e9
            for r in main_pool:
                if not can_add(r, strict_cluster=True):
                    continue
                sim = max_sim_to_selected(r)
                val = mmr_lambda * r["arch_score"] - (1.0 - mmr_lambda) * sim
                if val > best_mmr:
                    best_mmr = val
                    best_cand = r
            if best_cand is None:
                break
            add_item(best_cand, "phaseD_mmr_strict")
        for r in main_pool:
            if len(selected) >= target_k:
                break
            if can_add(r, strict_cluster=False):
                add_item(r, "phaseD_relaxed_fill")
    else:
        for strict in (True, False):
            for r in main_pool:
                if len(selected) >= target_k:
                    break
                if can_add(r, strict_cluster=strict):
                    add_item(r, "phaseD_top_arch_score" if strict else "phaseD_relaxed_fill")

    # Sort final shortlist chronologically for readable evolution story (while keeping rank_in_repo)
    selected_by_score = sorted(selected, key=lambda x: -x["arch_score"])
    write_jsonl(filt_dir / "04_shortlist.jsonl", selected_by_score)

    # Build 1-to-N RFC & Competition pairs (Winner vs Loser)
    competitions = []
    for is_str, pr_nums in issue_pr_links.items():
        if len(pr_nums) < 2:
            continue
        inum = int(is_str)
        iss = issue_map.get(inum)
        if not iss:
            continue
        linked_prs = [feat_by_num[pn] for pn in pr_nums if pn in feat_by_num and not feat_by_num[pn].get("is_bot")]
        if len(linked_prs) < 2:
            continue
        n_merged = sum(1 for p in linked_prs if p["state"] == "MERGED")
        n_closed = sum(1 for p in linked_prs if p["state"] == "CLOSED")
        is_rfc_iss = any(p["is_rfc_explicit"] for p in linked_prs) or "rfc" in (iss.get("title") or "").lower()
        score = (3 if is_rfc_iss else 1) * len(linked_prs) + (2 if (n_merged >= 1 and n_closed >= 1) else 0) + min(10, (iss.get("comments_count") or 0) / 3)
        competitions.append((score, inum, iss, linked_prs))
    competitions.sort(key=lambda x: -x[0])

    # Top Graveyard items
    grave_top = sorted(
        graveyard,
        key=lambda x: (
            -(1 if x["state"] == "MERGED" else 0),
            -(len(x["graveyard_reasons"])),
            -(x["deletions"] + x["additions"]),
        ),
    )[:15]

    # Write 04_shortlist.md
    md = [
        f"# Stage 4 架构演进精读清单：`{name}` (`{repo}`)\n",
        f"- **入选主线 PR 数**: {len(selected_by_score)}（来自 {len(all_feats)} 总 PR，压缩比 **{len(all_feats)/max(1,len(selected_by_score)):.1f}:1**）",
        f"- **覆盖时间段**: T1_early={bucket_usage['T1_early']} | T2_mid={bucket_usage['T2_mid']} | T3_recent={bucket_usage['T3_recent']}\n",
        "## 一、主线架构演进 Top 清单（按 `arch_score` 排序）\n",
        "| # | PR | 状态 | 日期 | 总分 | Impact/Surv/Cons/Diff | 命中概念 | 入选理由 | 标题 |",
        "| --: | :--- | :---: | :---: | --: | :---: | :--- | :--- | :--- |",
    ]
    for i, r in enumerate(selected_by_score, 1):
        sb = r["score_breakdown"]
        dt_s = (r.get("merged_at") or r.get("created_at") or "")[:10]
        c_str = ", ".join((r.get("primary_concepts") or [])[:3]) or "-"
        t_clean = r["title"].replace("|", "/")[:64]
        md.append(
            f"| {i} | [#{r['number']}]({r['url']}) | {r['state']} | {dt_s} | **{r['arch_score']:.4f}** "
            f"| {sb['impact']:.2f}/{sb['survival']:.2f}/{sb['consensus']:.2f}/{sb['diffusion']:.2f} "
            f"| `{c_str}` | `{r['selection_reason']}` | {t_clean} |"
        )

    md.append("\n## 二、1-to-N RFC 与多方案竞标对照组（Top 12）\n")
    if competitions:
        for _, inum, iss, lprs in competitions[:12]:
            ititle = (iss.get("title") or "").replace("|", "/")[:85]
            md.append(f"### Issue [#{inum}]({iss['url']}) · {ititle} ({len(lprs)} PRs)")
            for p in sorted(lprs, key=lambda x: (0 if x["state"] == "MERGED" else 1, -x["review_threads_count"], x["number"]))[:8]:
                md.append(
                    f"- **[{p['state']}]** [#{p['number']}]({p['url']}) ({(p.get('created_at') or '')[:10]}, "
                    f"core={p['core_files_count']}, threads={p['review_threads_count']}) — {p['title'][:85]}"
                )
    else:
        md.append("- （本仓库暂无 ≥2 PR 关联的竞标 Issue）")

    md.append("\n## 三、架构墓地 / 被淘汰或大规模替换设计（Top 15）\n")
    md.append("| PR | 状态 | 日期 | 删/增行数 | 墓地原因 | 标题 |")
    md.append("| :--- | :---: | :---: | --: | :--- | :--- |")
    for g in grave_top:
        dt_s = (g.get("merged_at") or g.get("created_at") or "")[:10]
        rs = ",".join(g["graveyard_reasons"])
        t_clean = g["title"].replace("|", "/")[:75]
        md.append(f"| [#{g['number']}]({g['url']}) | {g['state']} | {dt_s} | -{g['deletions']}/+{g['additions']} | `{rs}` | {t_clean} |")

    (filt_dir / "04_shortlist.md").write_text(
        provenance_header(ctx, "framework") + "\n".join(md) + "\n", encoding="utf-8"
    )

    # Audit report: Heatmap + Promoted vs Demoted boundary table
    naive_top_k_nums = {r["number"] for r in main_pool[:target_k]}
    promoted = [r for r in selected_by_score if r["number"] not in naive_top_k_nums]
    demoted = [r for r in main_pool[:target_k] if r["number"] not in selected_nums]

    audit = [
        f"# Stage 4 多样性重排审计报告：`{name}` (`{repo}`)\n",
        f"- **目标清单数**: {target_k} | **实际入选**: {len(selected_by_score)}",
        f"- **重排变动度**: 捞上来 **{len(promoted)}** 条，挤下去 **{len(demoted)}** 条",
        f"- **真 MMR 相似度去重**: `enabled={mmr_enabled}`, `lambda={mmr_lambda}`, `hard_cap={mmr_hard_cap}` | **软控槽命中**: `{dict(soft_cap_usage)}`\n",
        "## 1. Domain × 时间切片覆盖热力图\n",
        "| Domain | `T1_early` | `T2_mid` | `T3_recent` | 合计 |",
        "| :--- | --: | --: | --: | --: |",
    ]
    for dk, dv in domains_cfg["domains"].items():
        c1 = sum(1 for r in selected_by_score if r["time_bucket"] == "T1_early" and dk in (r.get("primary_domains") or r.get("matched_domains") or []))
        c2 = sum(1 for r in selected_by_score if r["time_bucket"] == "T2_mid" and dk in (r.get("primary_domains") or r.get("matched_domains") or []))
        c3 = sum(1 for r in selected_by_score if r["time_bucket"] == "T3_recent" and dk in (r.get("primary_domains") or r.get("matched_domains") or []))
        audit.append(f"| `{dk}` ({dv['label']}) | {c1} | {c2} | {c3} | **{c1+c2+c3}** |")

    audit.append("\n## 2. 【边界变动】被重排规则捞上来的 PR（Top 10）\n")
    for r in promoted[:10]:
        audit.append(
            f"- `#{r['number']}` (原排 #{r['rank_in_repo']}, score={r['arch_score']:.4f}, reason=`{r['selection_reason']}`) — {r['title'][:85]}"
        )

    audit.append("\n## 3. 【边界变动】被重排去重/配额挤下去的高分 PR（Top 10）\n")
    for r in demoted[:10]:
        c_str = ",".join((r.get("primary_concepts") or [])[:3]) or "-"
        audit.append(
            f"- `#{r['number']}` (原排 #{r['rank_in_repo']}, score={r['arch_score']:.4f}, concepts=`{c_str}`) — {r['title'][:85]}"
        )

    (filt_dir / "04_rerank_audit.md").write_text(
        provenance_header(ctx, "framework") + "\n".join(audit) + "\n", encoding="utf-8"
    )

    return {
        "name": name,
        "target": target_k,
        "selected": len(selected_by_score),
        "promoted": len(promoted),
        "demoted": len(demoted),
        "competitions": len(competitions),
        "graveyard": len(graveyard),
    }


def main() -> None:
    t0 = time.time()
    ctx, selected = parse_funnel_args("Stage 4: Diversity re-ranking and shortlist generation.", require_run_id=True)
    fws = load_repos(ctx.topic_dir, selected, ctx=ctx)
    domains_cfg = ctx.load_config_json("domains.json")
    policy = ctx.load_config_json("ranking_policy.json")

    for fw in fws:
        s = rerank_repo(ctx, fw, domains_cfg, policy)
        print(
            f"[stage4] {s['name']:<10} shortlist={s['selected']}/{s['target']} "
            f"promoted={s['promoted']:<2} demoted={s['demoted']:<2} comp_issues={s['competitions']}",
            flush=True,
        )
    print(f"\n[stage4] Done in {time.time() - t0:.2f}s", flush=True)


if __name__ == "__main__":
    main()
