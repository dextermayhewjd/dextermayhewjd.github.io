#!/usr/bin/env python3
"""Stage 3: White-Box Four-Factor Ranking (Impact x Survival x Consensus x Diffusion).

Reads all repos' filtered/01_features.jsonl (for cross-repo diffusion stats) and
filtered/02_recalled.jsonl + funnel_config/ranking_policy.json, emitting:
  - frameworks/<fw>/filtered/03_ranked.jsonl
  - frameworks/<fw>/filtered/03_rank_audit.md
"""

from __future__ import annotations

import collections
import json
import math
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RunContext, load_repos, parse_funnel_args, provenance_header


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


def percentile_rank_map(items: list[dict], key_fn) -> dict[int, float]:
    """Return PR number -> percentile rank in [0, 1] with tie averaging."""
    n = len(items)
    if n <= 1:
        return {it["number"]: 1.0 for it in items}
    pairs = sorted(((key_fn(it), it["number"]) for it in items), key=lambda x: x[0])
    out: dict[int, float] = {}
    i = 0
    while i < n:
        j = i
        while j + 1 < n and pairs[j + 1][0] == pairs[i][0]:
            j += 1
        avg_rank = 0.5 * (i + j) / (n - 1)
        for k in range(i, j + 1):
            out[pairs[k][1]] = avg_rank
        i = j + 1
    return out


def pearson(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    if n < 3:
        return 0.0
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    return round(num / (dx * dy), 3) if dx > 0 and dy > 0 else 0.0


def compute_cross_repo_diffusion(ctx: RunContext, all_fws: list[dict], policy: dict | None = None) -> dict:
    """For each concept, compute adoption breadth across all repos and earliest substantive merged PR date per repo."""
    total_repos = max(1, len(all_fws))
    syn_cfg = (policy or {}).get("stage5_synthesis", {})
    min_core = int(syn_cfg.get("originator_min_core_files", 2))
    min_churn = float(syn_cfg.get("originator_min_log_churn", 3.5))

    concept_first_sub: dict[str, dict[str, tuple[str, int]]] = collections.defaultdict(dict)
    concept_first_any: dict[str, dict[str, tuple[str, int]]] = collections.defaultdict(dict)

    for fw in all_fws:
        name = fw["name"]
        feats = load_jsonl(ctx.fw_out_dir(name) / "01_features.jsonl")
        for f in feats:
            if f["state"] != "MERGED" or f["core_files_count"] <= 0:
                continue
            if f.get("is_bot") or f.get("is_cosmetic_chore"):
                continue
            dt_str = f.get("merged_at") or f.get("created_at") or "9999"
            is_sub = (
                (f.get("core_files_count", 0) >= min_core and float(f.get("log_churn") or 0.0) >= min_churn)
                or bool(f.get("is_rfc_explicit"))
            )
            for ck in f.get("primary_concepts") or []:
                prev_any = concept_first_any[ck].get(name)
                if prev_any is None or dt_str < prev_any[0]:
                    concept_first_any[ck][name] = (dt_str, f["number"])
                if is_sub:
                    prev_sub = concept_first_sub[ck].get(name)
                    if prev_sub is None or dt_str < prev_sub[0]:
                        concept_first_sub[ck][name] = (dt_str, f["number"])

    concept_stats = {}
    for ck, any_dates in concept_first_any.items():
        sub_dates = concept_first_sub.get(ck, {})
        merged_dates = {rname: sub_dates.get(rname, any_dates[rname]) for rname in any_dates}
        ordered = sorted(merged_dates.items(), key=lambda x: x[1][0])
        breadth = len(ordered) / total_repos
        rank_by_repo = {rname: idx + 1 for idx, (rname, _) in enumerate(ordered)}
        concept_stats[ck] = {
            "breadth": breadth,
            "adopted_repos": len(ordered),
            "rank_by_repo": rank_by_repo,
        }
    return concept_stats


def rank_repo(ctx: RunContext, fw: dict, policy: dict, concept_stats: dict) -> dict:
    name = fw["name"]
    repo = fw["repo"]
    filt_dir = ctx.fw_out_dir(name)
    all_feats = load_jsonl(filt_dir / "01_features.jsonl")
    recalled = load_jsonl(filt_dir / "02_recalled.jsonl")
    cfg = policy["stage3_ranking"]

    # Check repo review coverage for adaptive consensus weighting
    rev_cov = sum(
        1 for f in all_feats if f["review_threads_count"] > 0 or f["unique_reviewers_count"] > 0
    ) / max(1, len(all_feats))
    low_rev_cfg = cfg["low_review_repo_override"]
    use_low_rev = rev_cov < low_rev_cfg["review_coverage_threshold"]
    weights = low_rev_cfg["weights"] if use_low_rev else cfg["weights"]

    floor = cfg["factor_floor"]
    cs_cfg = cfg["cold_start"]
    recent_days = cs_cfg["recent_days"]
    surv_floor_recent = cs_cfg["survival_floor_for_recent"]
    boost_max = cs_cfg["boost_multiplier_max"]

    # Compute percentile maps within recalled pool
    p_fanout = percentile_rank_map(recalled, lambda x: x["cross_module_fanout"])
    p_core_files = percentile_rank_map(recalled, lambda x: x["core_files_count"])
    p_churn = percentile_rank_map(recalled, lambda x: x["log_churn"])
    p_new_files = percentile_rank_map(recalled, lambda x: x["new_core_files_count"])
    p_ds_total = percentile_rank_map(recalled, lambda x: x["downstream_touch_count_total"])
    p_in_deg = percentile_rank_map(recalled, lambda x: x["in_degree_citations"])
    p_rev_threads = percentile_rank_map(recalled, lambda x: x["review_threads_count"])
    p_comments = percentile_rank_map(recalled, lambda x: x["comments_count"])

    ranked = []
    for pr in recalled:
        num = pr["number"]
        age_days = float(pr.get("age_days") or 0.0)
        is_merged = pr["state"] == "MERGED"

        # 1. Impact factor
        s_impact = (
            0.45 * p_fanout[num]
            + 0.25 * p_core_files[num]
            + 0.15 * p_churn[num]
            + 0.15 * p_new_files[num]
        )

        # 2. Survival factor (with rename lineage & cold-start protection)
        if is_merged:
            raw_surv = pr.get("created_files_survived_ratio")
            surv_component = float(raw_surv) if raw_surv is not None else 0.55
            decouple_component = min(1.0, max(0.0, float(pr.get("cochange_decoupling_score") or 0.0)) * 2.5)
            s_survival = (
                0.35 * surv_component
                + 0.35 * p_ds_total[num]
                + 0.20 * p_in_deg[num]
                + 0.10 * decouple_component
            )
            if age_days <= recent_days:
                s_survival = max(s_survival, surv_floor_recent)
        else:
            # OPEN / CLOSED PRs have not merged into main yet
            s_survival = 0.50 if pr["state"] == "OPEN" else 0.35

        # 3. Consensus factor (substitute downstream/citation signals on low-review repos)
        rfc_bonus = 1.0 if (pr["is_rfc_explicit"] or pr["linked_issue_competition_size"] >= 2) else 0.0
        core_author_bonus = 1.0 if pr["author_is_core"] else 0.0
        if use_low_rev:
            s_consensus = (
                0.40 * p_in_deg[num]
                + 0.25 * p_ds_total[num]
                + 0.15 * core_author_bonus
                + 0.15 * rfc_bonus
                + 0.05 * p_comments[num]
            )
        else:
            s_consensus = (
                0.35 * p_rev_threads[num]
                + 0.25 * p_comments[num]
                + 0.20 * p_in_deg[num]
                + 0.10 * core_author_bonus
                + 0.10 * rfc_bonus
            )

        # 4. Cross-framework Diffusion factor
        p_concepts = pr.get("primary_concepts") or []
        m_concepts = pr.get("matched_concepts") or []
        pioneer_c = set(pr.get("pioneer_concepts") or [])
        if p_concepts:
            breadths = [concept_stats.get(ck, {}).get("breadth", 0.2) for ck in p_concepts]
            breadth_score = max(breadths)
            pioneer_scores = []
            for ck in p_concepts:
                rk = concept_stats.get(ck, {}).get("rank_by_repo", {}).get(name, 9)
                is_first_in_repo = ck in pioneer_c
                if rk == 1 and is_first_in_repo:
                    pioneer_scores.append(1.0)
                elif rk <= 3 and is_first_in_repo:
                    pioneer_scores.append(0.75)
                elif is_first_in_repo:
                    pioneer_scores.append(0.55)
                else:
                    pioneer_scores.append(0.30)
            pioneer_score = max(pioneer_scores)
            s_diffusion = 0.65 * breadth_score + 0.35 * pioneer_score
        elif m_concepts:
            breadths = [concept_stats.get(ck, {}).get("breadth", 0.2) for ck in m_concepts]
            s_diffusion = 0.50 * max(breadths)
        else:
            s_diffusion = 0.25

        # Cold-start exploration boost for high-impact recent PRs
        if age_days <= recent_days and s_impact >= 0.60:
            recency_ratio = 1.0 - (age_days / max(1.0, recent_days))
            cold_mult = 1.0 + (boost_max - 1.0) * recency_ratio
        else:
            cold_mult = 1.0

        # Multi-channel recall bonus (subtle, up to +8%)
        ch_mult = 1.0 + 0.02 * min(4, len(pr.get("recall_channels") or []) - 1)

        f_imp = max(floor, min(1.0, s_impact))
        f_sur = max(floor, min(1.0, s_survival))
        f_con = max(floor, min(1.0, s_consensus))
        f_dif = max(floor, min(1.0, s_diffusion))

        arch_score = (
            (f_imp ** weights["impact"])
            * (f_sur ** weights["survival"])
            * (f_con ** weights["consensus"])
            * (f_dif ** weights["diffusion"])
            * cold_mult
            * ch_mult
        )

        rec = dict(pr)
        rec["arch_score"] = round(arch_score, 5)
        rec["score_breakdown"] = {
            "impact": round(f_imp, 4),
            "survival": round(f_sur, 4),
            "consensus": round(f_con, 4),
            "diffusion": round(f_dif, 4),
            "cold_start_mult": round(cold_mult, 4),
            "multi_channel_mult": round(ch_mult, 4),
            "weights_used": weights,
            "low_review_override": use_low_rev,
            "low_review_consensus_substitute": use_low_rev,
        }
        ranked.append(rec)

    ranked.sort(key=lambda x: (-x["arch_score"], -x["core_files_count"]))
    for idx, r in enumerate(ranked, start=1):
        r["rank_in_repo"] = idx

    write_jsonl(filt_dir / "03_ranked.jsonl", ranked)

    # Audit report
    top30 = ranked[:30]
    merged_top30 = sum(1 for r in top30 if r["state"] == "MERGED")
    open_top30 = sum(1 for r in top30 if r["state"] == "OPEN")
    closed_top30 = sum(1 for r in top30 if r["state"] == "CLOSED")

    imps = [r["score_breakdown"]["impact"] for r in ranked]
    surs = [r["score_breakdown"]["survival"] for r in ranked]
    cons = [r["score_breakdown"]["consensus"] for r in ranked]
    difs = [r["score_breakdown"]["diffusion"] for r in ranked]

    lines = [
        f"# Stage 3 白盒精排审计报告：`{name}` (`{repo}`)\n",
        f"- **精排候选数**: {len(ranked)} | **Review 覆盖率**: {100*rev_cov:.1f}% | **启用低 Review 权重覆盖**: `{use_low_rev}`",
        f"- **采用权重**: `impact={weights['impact']}`, `survival={weights['survival']}`, `consensus={weights['consensus']}`, `diffusion={weights['diffusion']}`",
        f"- **Top 30 状态分布**: Merged={merged_top30}, Open={open_top30}, Closed={closed_top30}\n",
        "## 1. 四因子正交性检验（Pearson 相关系数，越接近 0 越正交）\n",
        "| 因子对 | 相关系数 r |",
        "| :--- | --: |",
        f"| `impact` vs `survival` | {pearson(imps, surs)} |",
        f"| `impact` vs `consensus` | {pearson(imps, cons)} |",
        f"| `impact` vs `diffusion` | {pearson(imps, difs)} |",
        f"| `survival` vs `consensus` | {pearson(surs, cons)} |",
        f"| `survival` vs `diffusion` | {pearson(surs, difs)} |",
        f"| `consensus` vs `diffusion` | {pearson(cons, difs)} |",
        "\n## 2. Top 30 白盒打分明细\n",
        "| Rank | PR | 状态 | 日期 | 总分 | Impact | Surv | Cons | Diff | 召回通道 | 标题 |",
        "| --: | :--- | :---: | :---: | --: | --: | --: | --: | --: | :--- | :--- |",
    ]
    for r in top30:
        sb = r["score_breakdown"]
        chs = ",".join(c.split("_")[0] for c in r["recall_channels"])
        dt_s = (r.get("merged_at") or r.get("created_at") or "")[:10]
        title_clean = r["title"].replace("|", "/")[:68]
        lines.append(
            f"| {r['rank_in_repo']} | `#{r['number']}` | {r['state']} | {dt_s} | **{r['arch_score']:.4f}** "
            f"| {sb['impact']:.2f} | {sb['survival']:.2f} | {sb['consensus']:.2f} | {sb['diffusion']:.2f} "
            f"| `{chs}` | {title_clean} |"
        )

    (filt_dir / "03_rank_audit.md").write_text(
        provenance_header(ctx, "framework") + "\n".join(lines) + "\n", encoding="utf-8"
    )
    return {"name": name, "ranked": len(ranked), "top1": ranked[0]["number"] if ranked else None, "low_rev": use_low_rev}


def main() -> None:
    t0 = time.time()
    ctx, selected = parse_funnel_args("Stage 3: White-box four-factor ranking.", require_run_id=True)
    all_fws = load_repos(ctx.topic_dir, None, ctx=ctx)
    target_fws = load_repos(ctx.topic_dir, selected, ctx=ctx)
    policy = ctx.load_config_json("ranking_policy.json")

    concept_stats = compute_cross_repo_diffusion(ctx, all_fws, policy)
    for fw in target_fws:
        s = rank_repo(ctx, fw, policy, concept_stats)
        print(f"[stage3] {s['name']:<10} ranked={s['ranked']:<4} top1=#{s['top1']} low_rev_override={s['low_rev']}", flush=True)
    print(f"\n[stage3] Done in {time.time() - t0:.2f}s", flush=True)


if __name__ == "__main__":
    main()
