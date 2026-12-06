#!/usr/bin/env python3
"""Stage 2: Multi-Channel Recall + Graveyard Diversion.

Reads filtered/01_features.jsonl + funnel_config/ranking_policy.json and emits:
  - filtered/02_recalled.jsonl     (candidates with explicit recall_channels)
  - filtered/02_graveyard.jsonl    (reverted/deprecated/dead-code negative pool)
  - filtered/02_recall_audit.md    (channel volumes, overlap, & missed-recall QA)
"""

from __future__ import annotations

import collections
import json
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


def percentile(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(round((len(s) - 1) * p))))
    return float(s[idx])


def recall_repo(ctx: RunContext, fw: dict, policy: dict) -> dict:
    name = fw["name"]
    repo = fw["repo"]
    filt_dir = ctx.fw_out_dir(name)
    feats = load_jsonl(filt_dir / "01_features.jsonl")
    cfg = policy["stage2_recall"]

    excl_flags = cfg["exclude_noise_flags"]
    min_core_non_rfc = cfg["min_core_files_for_non_rfc"]

    def is_hard_noise(f: dict) -> bool:
        if f.get("is_rfc_explicit"):
            return False
        return any(bool(f.get(flag)) for flag in excl_flags)

    def engagement(f: dict) -> float:
        return float(f["comments_count"] + 2 * f["review_threads_count"] + 2 * f["unique_reviewers_count"])

    eligible = [f for f in feats if not is_hard_noise(f)]
    core_eligible = [f for f in eligible if f["core_files_count"] >= min_core_non_rfc]

    # Dynamic thresholds within repo
    r2_cfg = cfg["R2_survival_foundation"]
    ds_pool = [
        f["downstream_touch_count_total"]
        for f in core_eligible
        if f["state"] == "MERGED" and f["new_core_files_count"] >= r2_cfg["min_new_core_files"]
    ]
    ds_thresh = max(3.0, percentile(ds_pool, r2_cfg["min_downstream_touches_pct"]))

    r4_cfg = cfg["R4_core_consensus"]
    eng_pool = [engagement(f) for f in core_eligible]
    eng_thresh = max(4.0, percentile(eng_pool, r4_cfg["engagement_top_pct"]))

    # R6 pioneer set: earliest K merged non-noise core PRs per primary concept
    r6_cfg = cfg["R6_cross_repo_pioneer"]
    k_pioneer = r6_cfg["earliest_k_per_concept_per_repo"]
    concept_to_prs: dict[str, list[dict]] = collections.defaultdict(list)
    for f in core_eligible:
        if f["state"] == "MERGED":
            for ck in f.get("primary_concepts") or []:
                concept_to_prs[ck].append(f)
    pioneer_nums: dict[int, list[str]] = collections.defaultdict(list)
    for ck, plist in concept_to_prs.items():
        plist.sort(key=lambda x: x.get("created_at") or "9999")
        for pr in plist[:k_pioneer]:
            pioneer_nums[pr["number"]].append(ck)

    recalled = []
    graveyard = []
    missed_core = []
    channel_counts = collections.Counter()

    r1_cfg = cfg["R1_rfc_and_competition"]
    r3_cfg = cfg["R3_structural_fanout"]
    r5_cfg = cfg["R5_domain_probe"]
    g_cfg = cfg["graveyard_channel"]

    for f in feats:
        hard_noise = is_hard_noise(f)
        has_core = f["core_files_count"] >= min_core_non_rfc
        channels = []

        if not hard_noise:
            # R1: Explicit RFC or 1-to-N competition
            if r1_cfg["enabled"]:
                is_comp = f["linked_issue_competition_size"] >= r1_cfg["min_competition_prs"] and (has_core or f["is_rfc_explicit"])
                if f["is_rfc_explicit"] or is_comp:
                    if r1_cfg["include_closed"] or f["state"] != "CLOSED":
                        channels.append("R1_rfc_and_competition")

            if has_core:
                # R2: Survival foundation
                if r2_cfg["enabled"] and f["state"] == "MERGED":
                    surv = f.get("created_files_survived_ratio")
                    if (
                        f["new_core_files_count"] >= r2_cfg["min_new_core_files"]
                        and surv is not None
                        and surv >= r2_cfg["min_survival_ratio"]
                        and f["downstream_touch_count_total"] >= ds_thresh
                    ):
                        channels.append("R2_survival_foundation")

                # R3: Structural fanout
                if r3_cfg["enabled"]:
                    if (
                        f["cross_module_fanout"] >= r3_cfg["min_cross_module_fanout"]
                        and f["core_files_count"] >= r3_cfg["min_core_files"]
                    ):
                        channels.append("R3_structural_fanout")

                # R4: Core consensus / citation / decoupling
                if r4_cfg["enabled"]:
                    if (
                        engagement(f) >= eng_thresh
                        or f["in_degree_citations"] >= r4_cfg["min_in_degree_citations"]
                        or f["cochange_decoupling_score"] >= 0.15
                    ):
                        channels.append("R4_core_consensus")

                # R5: Domain/concept probe
                if r5_cfg["enabled"]:
                    if (
                        len(f.get("primary_concepts") or []) >= r5_cfg["min_matched_concepts"]
                        and f["core_files_count"] >= r5_cfg["min_core_files"]
                        and f["log_churn"] >= r5_cfg["min_log_churn"]
                    ):
                        channels.append("R5_domain_probe")

                # R6: Cross-repo pioneer
                if r6_cfg["enabled"] and f["number"] in pioneer_nums:
                    channels.append("R6_cross_repo_pioneer")

        if channels:
            rec = dict(f)
            rec["recall_channels"] = channels
            rec["pioneer_concepts"] = pioneer_nums.get(f["number"], [])
            recalled.append(rec)
            for ch in channels:
                channel_counts[ch] += 1
        elif not hard_noise and has_core:
            missed_core.append(f)

        # Separate graveyard diversion (negative/eliminated architecture pool)
        if not hard_noise and f["core_files_count"] >= g_cfg["min_core_files"]:
            g_reasons = []
            if f["is_revert"]:
                g_reasons.append("revert_title")
            if f["is_deprecation_or_removal"]:
                g_reasons.append("deprecation_or_removal_title")
            if f["delete_ratio"] >= 0.70 and f["deletions"] >= g_cfg["min_deletions_for_removal"]:
                g_reasons.append("mass_deletion")
            surv = f.get("created_files_survived_ratio")
            if (
                f["state"] == "MERGED"
                and surv is not None
                and surv <= 0.20
                and f["new_core_files_count"] >= 2
                and f["age_days"] >= 60
            ):
                g_reasons.append("low_survival_dead_code")
            if g_reasons:
                grec = dict(f)
                grec["graveyard_reasons"] = g_reasons
                graveyard.append(grec)

    write_jsonl(filt_dir / "02_recalled.jsonl", recalled)
    write_jsonl(filt_dir / "02_graveyard.jsonl", graveyard)

    # Audit report
    n_tot = len(feats)
    n_rec = len(recalled)
    multi_ch = sum(1 for r in recalled if len(r["recall_channels"]) >= 2)
    missed_by_eng = sorted(missed_core, key=lambda x: (-engagement(x), -x["core_files_count"]))[:15]
    missed_by_size = sorted(missed_core, key=lambda x: (-x["core_files_count"], -x["log_churn"]))[:15]

    lines = [
        f"# Stage 2 多路召回审计报告：`{name}` (`{repo}`)\n",
        f"- **总 PR**: {n_tot} | **核心非噪音池**: {len(core_eligible)}",
        f"- **总召回 PR**: **{n_rec}** ({100*n_rec/max(1,n_tot):.1f}% of all, {100*n_rec/max(1,len(core_eligible)):.1f}% of core)",
        f"- **多路命中 (≥2 channels)**: {multi_ch} ({100*multi_ch/max(1,n_rec):.1f}%)",
        f"- **架构墓地分流 (`02_graveyard.jsonl`)**: {len(graveyard)} 条",
        f"- **动态阈值**: `ds_thresh={ds_thresh:.1f}`, `eng_thresh={eng_thresh:.1f}`\n",
        "## 1. 各通道召回量分布\n",
        "| 召回通道 | 命中数 | 占召回池比例 |",
        "| :--- | --: | --: |",
    ]
    for ch in [
        "R1_rfc_and_competition",
        "R2_survival_foundation",
        "R3_structural_fanout",
        "R4_core_consensus",
        "R5_domain_probe",
        "R6_cross_repo_pioneer",
    ]:
        cnt = channel_counts[ch]
        lines.append(f"| `{ch}` | {cnt} | {100*cnt/max(1,n_rec):.1f}% |")

    lines.append("\n## 2. 【漏召回抽检】未被召回的高互动核心 PR Top 15\n")
    for x in missed_by_eng:
        lines.append(
            f"- `#{x['number']}` [{x['state']}] eng={engagement(x):.0f} | core={x['core_files_count']} "
            f"| fanout={x['cross_module_fanout']} | {x['title'][:90]}"
        )

    lines.append("\n## 3. 【漏召回抽检】未被召回的大核心文件改动 PR Top 15\n")
    for x in missed_by_size:
        lines.append(
            f"- `#{x['number']}` [{x['state']}] core={x['core_files_count']} | fanout={x['cross_module_fanout']} "
            f"| churn={x['additions']}+/{x['deletions']}- | {x['title'][:90]}"
        )

    (filt_dir / "02_recall_audit.md").write_text(
        provenance_header(ctx, "framework") + "\n".join(lines) + "\n", encoding="utf-8"
    )

    return {
        "name": name,
        "total": n_tot,
        "core": len(core_eligible),
        "recalled": n_rec,
        "multi_ch": multi_ch,
        "graveyard": len(graveyard),
        "channels": dict(channel_counts),
    }


def main() -> None:
    t0 = time.time()
    ctx, selected = parse_funnel_args("Stage 2: Multi-channel recall and graveyard diversion.", require_run_id=True)
    fws = load_repos(ctx.topic_dir, selected, ctx=ctx)
    policy = ctx.load_config_json("ranking_policy.json")

    for fw in fws:
        s = recall_repo(ctx, fw, policy)
        print(
            f"[stage2] {s['name']:<10} recalled={s['recalled']:<4}/{s['total']:<5} "
            f"({100*s['recalled']/max(1,s['total']):4.1f}%) multi={s['multi_ch']:<4} graveyard={s['graveyard']}",
            flush=True,
        )
    print(f"\n[stage2] Done in {time.time() - t0:.2f}s", flush=True)


if __name__ == "__main__":
    main()
