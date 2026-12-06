#!/usr/bin/env python3
"""Stage 5: Cross-Repo Concept Diffusion Matrix, Convergence vs Divergence, & Global Funnel Audit.

Reads all configured frameworks' filtered/{01_features,02_recalled,02_graveyard,04_shortlist}.jsonl
and emits into comparison/:
  - 05_diffusion_matrix.md
  - 05_convergence_vs_divergence.md
  - 05_global_funnel_audit.md
"""

from __future__ import annotations

import collections
import datetime as dt
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RunContext, get_engine_git_commit, load_repos, parse_funnel_args, provenance_header

GENERIC_DISCOVERY_STOP = {
    "feat", "fix", "add", "refactor", "support", "for", "and", "the", "with", "into",
    "from", "make", "move", "enable", "update", "chore", "perf", "docs", "doc", "tests",
    "test", "cfg", "config", "model", "models", "training", "train", "via", "more", "all",
    "per", "not", "only", "one", "two", "new", "use", "using", "wip", "misc", "core",
    "examples", "example", "script", "scripts", "api", "backend", "engine", "worker",
    "workers", "data", "batch", "async", "code", "file", "files", "path", "mode", "run",
}


def write_unlabeled_discovery(
    ctx: RunContext,
    fw_names: list[str],
    per_fw: dict[str, dict],
    policy: dict,
    comp_hdr: str,
) -> Path:
    """Emit domain-agnostic 05_unlabeled_discovery.md clustering unlabeled high-score shortlist PRs."""
    disc_cfg = policy.get("stage5_discovery", {})
    min_repos = int(disc_cfg.get("min_repos", 2))
    top_tokens = int(disc_cfg.get("top_tokens", 35))
    top_prs = int(disc_cfg.get("top_prs", 30))
    extra_stop = {str(w).lower() for w in (disc_cfg.get("extra_stopwords") or [])}
    repo_stop = {n.lower() for n in fw_names} | {n.lower().replace("-", "_") for n in fw_names}
    stop_words = GENERIC_DISCOVERY_STOP | extra_stop | repo_stop

    unlabeled: list[dict] = []
    overview_rows: list[str] = []
    tot_sl = tot_un = 0
    for name in fw_names:
        sl = per_fw[name]["shortlist"]
        un = [r for r in sl if not (r.get("primary_concepts") or [])]
        tot_sl += len(sl)
        tot_un += len(un)
        for r in un:
            rec = dict(r)
            rec["_fw"] = name
            unlabeled.append(rec)
        pct = 100.0 * len(un) / max(1, len(sl))
        overview_rows.append(f"| `{name}` | {len(sl)} | {len(un)} | {pct:.1f}% |")
    overview_rows.append(
        f"| **合计** | **{tot_sl}** | **{tot_un}** | **{100.0 * tot_un / max(1, tot_sl):.1f}%** |"
    )

    tok_repos: dict[str, set[str]] = collections.defaultdict(set)
    tok_prs: dict[str, list[dict]] = collections.defaultdict(list)
    for r in unlabeled:
        toks = set(re.findall(r"[a-z][a-z0-9_-]{2,}", (r.get("title") or "").lower()))
        for t in toks:
            if t in stop_words or t.isdigit():
                continue
            tok_repos[t].add(r["_fw"])
            tok_prs[t].append(r)

    ranked_toks = sorted(
        [(len(repos), len(tok_prs[t]), t) for t, repos in tok_repos.items() if len(repos) >= min_repos],
        key=lambda x: (-x[0], -x[1], x[2]),
    )

    lines = [
        "# Stage 5 词表外高分 PR 盲区自动聚类发现\n",
        f"- **统计范围**：全部 {len(fw_names)} 仓 `04_shortlist.jsonl` 中未命中任何预设主概念（`primary_concepts == []`）的高分 PR（共 **{tot_un}/{tot_sl}**，占 **{100.0 * tot_un / max(1, tot_sl):.1f}%**）。",
        f"- **聚类口径**：跨仓文档频率 `repos >= {min_repos}`（仅使用通用工程停用词 + `repos.json` 仓库名 + `stage5_discovery.extra_stopwords`）。\n",
        "## 一、各框架词表外高分 PR 占比总览\n",
        "| 框架 | 精读榜总数 | 无主概念 PR 数 | 盲区占比 |",
        "| :--- | --: | --: | --: |",
        *overview_rows,
        f"\n## 二、跨仓高频无监督候选词元（Top {top_tokens}，命中仓数 ≥ {min_repos}）\n",
        "| 候选词元 | 命中仓数 | PR 数 | 命中框架 | Top 3 代表高分 PR |",
        "| :--- | --: | --: | :--- | :--- |",
    ]

    for n_rep, n_pr, tok in ranked_toks[:top_tokens]:
        fws_str = ", ".join(f"`{x}`" for x in sorted(tok_repos[tok]))
        reps = sorted(tok_prs[tok], key=lambda x: -float(x.get("arch_score") or 0.0))[:3]
        rep_str = " · ".join(
            f"`{r['_fw']}` [#{r['number']}]({r['url']}) ({r['title'].replace('|', '/')[:42]})"
            for r in reps
        )
        lines.append(f"| `{tok}` | **{n_rep}/{len(fw_names)}** | {n_pr} | {fws_str} | {rep_str} |")

    if not ranked_toks:
        lines.append("| *(当前无跨仓共现词元)* | — | — | — | — |")

    lines.append(f"\n## 三、全局最高分词表外 PR 总榜（Top {top_prs}，防漏单仓先发大 PR）\n")
    lines.append("| Rank | 框架 | PR | 状态 | 架构分 | 标题 |")
    lines.append("| --: | :--- | :--- | :---: | --: | :--- |")
    unlabeled_sorted = sorted(unlabeled, key=lambda x: -float(x.get("arch_score") or 0.0))
    for idx, r in enumerate(unlabeled_sorted[:top_prs], start=1):
        t_clean = (r.get("title") or "").replace("|", "/")[:85]
        lines.append(
            f"| {idx} | `{r['_fw']}` | [#{r['number']}]({r['url']}) | {r.get('state', '')} "
            f"| **{float(r.get('arch_score') or 0.0):.4f}** | {t_clean} |"
        )

    out_path = ctx.comparison_dir / "05_unlabeled_discovery.md"
    out_path.write_text(comp_hdr + "\n".join(lines) + "\n", encoding="utf-8")
    return out_path


def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def parse_dt(s: str | None) -> dt.datetime | None:
    if not s:
        return None
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None


def main() -> None:
    t0 = time.time()
    ctx, selected = parse_funnel_args("Stage 5: Cross-repo diffusion & convergence synthesis.", require_run_id=True)
    fws = load_repos(ctx.topic_dir, selected, ctx=ctx)
    domains_cfg = ctx.load_config_json("domains.json")
    policy = ctx.load_config_json("ranking_policy.json")
    comp_dir = ctx.comparison_dir
    comp_dir.mkdir(parents=True, exist_ok=True)

    fw_names = [f["name"] for f in fws]
    per_fw = {}
    for fw in fws:
        name = fw["name"]
        fd = ctx.fw_out_dir(name)
        per_fw[name] = {
            "repo": fw["repo"],
            "features": load_jsonl(fd / "01_features.jsonl"),
            "recalled": load_jsonl(fd / "02_recalled.jsonl"),
            "graveyard": load_jsonl(fd / "02_graveyard.jsonl"),
            "shortlist": load_jsonl(fd / "04_shortlist.jsonl"),
        }

    # 1. Compute earliest substantive merged core PR per (concept, repo) + total merged primary count
    syn_cfg = policy.get("stage5_synthesis", {})
    orig_min_core = int(syn_cfg.get("originator_min_core_files", 2))
    orig_min_churn = float(syn_cfg.get("originator_min_log_churn", 3.5))

    concept_timeline: dict[str, dict[str, dict]] = {}
    for ck in domains_cfg["concepts"].keys():
        concept_timeline[ck] = {}
        for name in fw_names:
            matches = [
                f for f in per_fw[name]["features"]
                if f["state"] == "MERGED"
                and f["core_files_count"] >= 1
                and not f.get("is_bot")
                and not f.get("is_cosmetic_chore")
                and ck in (f.get("primary_concepts") or [])
            ]
            if matches:
                matches.sort(key=lambda x: x.get("merged_at") or x.get("created_at") or "9999")
                substantive = [
                    m for m in matches
                    if (m.get("core_files_count", 0) >= orig_min_core and float(m.get("log_churn") or 0.0) >= orig_min_churn)
                    or bool(m.get("is_rfc_explicit"))
                ]
                first = substantive[0] if substantive else matches[0]
                concept_timeline[ck][name] = {
                    "first_pr": first,
                    "count": len(matches),
                    "substantive": bool(substantive),
                    "date": (first.get("merged_at") or first.get("created_at") or "")[:10],
                    "dt": parse_dt(first.get("merged_at") or first.get("created_at")),
                }

    # Write 05_diffusion_matrix.md
    diff_lines = [
        "# Stage 5 跨框架概念扩散时滞矩阵（Originator → 吸收顺序）\n",
        f"- **统计口径**：仅统计已合入（`MERGED`）、含核心代码修改、且标题/标签/核心路径精准命中（`primary_concepts`）的 PR；首创锚点优先取满足实质规模（`core_files >= {orig_min_core}` 且 `log_churn >= {orig_min_churn}`，或显式 RFC）的最早合入 PR，无达标项时优雅回退至最早合入 PR。\n",
        f"## 一、{len(domains_cfg['concepts'])} 个核心机制的首次落地时间轴（跨 {len(fw_names)} 框架）\n",
        "| 概念 | 归属 | 覆盖 | Originator（首创仓） | 扩散时滞(1st→4th) | " + " | ".join(f"`{n}`" for n in fw_names) + " |",
        "| :--- | :---: | :---: | :--- | --: | " + " | ".join(":---:" for _ in fw_names) + " |",
    ]

    convergence_rows = []
    divergence_rows = []

    for ck, cv in domains_cfg["concepts"].items():
        rmap = concept_timeline[ck]
        ordered = sorted(rmap.items(), key=lambda x: x[1]["date"])
        n_cov = len(ordered)
        if ordered:
            orig_name, orig_info = ordered[0]
            orig_str = f"`{orig_name}` ({orig_info['date']})"
            if len(ordered) >= 4 and ordered[0][1]["dt"] and ordered[3][1]["dt"]:
                lag_days = f"{(ordered[3][1]['dt'] - ordered[0][1]['dt']).days}d"
            else:
                lag_days = "—"
        else:
            orig_str = "—"
            lag_days = "—"

        cells = []
        for n in fw_names:
            if n in rmap:
                info = rmap[n]
                pr = info["first_pr"]
                cells.append(f"[{info['date']}]({pr['url']})<br>`#{pr['number']}` ({info['count']})")
            else:
                cells.append("—")

        diff_lines.append(
            f"| `{ck}`<br>{cv['label']} | `{cv['domain'][:2]}` | **{n_cov}/{len(fw_names)}** | {orig_str} | {lag_days} | "
            + " | ".join(cells) + " |"
        )

        entry = (ck, cv, ordered, lag_days)
        if n_cov >= 6:
            convergence_rows.append(entry)
        else:
            divergence_rows.append(entry)

    comp_hdr = provenance_header(ctx, "comparison")
    (comp_dir / "05_diffusion_matrix.md").write_text(comp_hdr + "\n".join(diff_lines) + "\n", encoding="utf-8")

    # Write 05_convergence_vs_divergence.md
    cd_lines = [
        "# Stage 5 跨框架共性收敛 vs 特异性分叉与架构墓地综合报告\n",
        f"## 一、强共性收敛机制（≥6/{len(fw_names)} 框架已合入核心实现，行业必然趋势）\n",
    ]
    for ck, cv, ordered, lag_days in sorted(convergence_rows, key=lambda x: (-len(x[2]), x[0])):
        seq = " → ".join(
            f"`{rn}` ([#{info['first_pr']['number']}]({info['first_pr']['url']}), {info['date']}, {info['count']} PRs)"
            for rn, info in ordered
        )
        cd_lines.append(f"### `{ck}` · {cv['label']}（{len(ordered)}/{len(fw_names)} 仓，1st→4th 扩散时滞：{lag_days}）")
        cd_lines.append(f"- **跨仓吸收时间线**：{seq}\n")

    cd_lines.append(f"\n## 二、局部先行 / 分叉探索机制（<6/{len(fw_names)} 框架核心合入，需区分超前创新 vs 私有定制）\n")
    for ck, cv, ordered, lag_days in sorted(divergence_rows, key=lambda x: (-len(x[2]), x[0])):
        seq = " → ".join(
            f"`{rn}` ([#{info['first_pr']['number']}]({info['first_pr']['url']}), {info['date']}, {info['count']} PRs)"
            for rn, info in ordered
        ) or "暂无精准合入命中"
        cd_lines.append(f"### `{ck}` · {cv['label']}（{len(ordered)}/{len(fw_names)} 仓）")
        cd_lines.append(f"- **落地现状**：{seq}\n")

    cd_lines.append("\n## 三、跨框架「架构墓地」精选（被淘汰 / 回滚 / 大规模移除的旧路径）\n")
    for name in fw_names:
        gpool = [g for g in per_fw[name]["graveyard"] if g["state"] == "MERGED"]
        gpool.sort(key=lambda x: (-(len(x["graveyard_reasons"])), -(x["deletions"] + x["additions"])))
        cd_lines.append(f"### `{name}`（共 {len(per_fw[name]['graveyard'])} 条墓地候选，Top 5 已合入淘汰/重构）")
        for g in gpool[:5]:
            dt_s = (g.get("merged_at") or g.get("created_at") or "")[:10]
            cd_lines.append(
                f"- [#{g['number']}]({g['url']}) ({dt_s}, `-{g['deletions']}/+{g['additions']}`, "
                f"`{','.join(g['graveyard_reasons'])}`) — {g['title'][:85]}"
            )
        cd_lines.append("")

    (comp_dir / "05_convergence_vs_divergence.md").write_text(comp_hdr + "\n".join(cd_lines) + "\n", encoding="utf-8")

    # Write 05_global_funnel_audit.md
    ga_lines = [
        "# Stage 5 全局漏斗转化与质量审计总表\n",
        "| 框架 | Stage 0 总 PR | Stage 1 核心非噪音 | Stage 2 召回池 (%) | Stage 4 精读清单 (压缩比) | 架构墓地池 | 单仓产物入口 |",
        "| :--- | --: | --: | --: | --: | --: | :--- |",
    ]
    tot0 = tot1 = tot2 = tot4 = totg = 0
    meta_rows = []
    for name in fw_names:
        d = per_fw[name]
        n0 = len(d["features"])
        n1 = sum(
            1 for f in d["features"]
            if not (f["is_bot"] or f["is_docs_only"] or f["is_ci_only"] or f["is_deps_only"] or f["is_cosmetic_chore"])
            and f["core_files_count"] > 0
        )
        n2 = len(d["recalled"])
        n4 = len(d["shortlist"])
        ng = len(d["graveyard"])
        tot0 += n0; tot1 += n1; tot2 += n2; tot4 += n4; totg += ng
        ratio = n0 / max(1, n4)
        fw_rel_prefix = f"../frameworks/{name}" if ctx.is_versioned else f"../frameworks/{name}/filtered"
        ga_lines.append(
            f"| `{name}` | {n0} | {n1} | {n2} ({100*n2/max(1,n0):.1f}%) | **{n4}** ({ratio:.1f}:1) | {ng} "
            f"| [shortlist]({fw_rel_prefix}/04_shortlist.md) · [audit]({fw_rel_prefix}/04_rerank_audit.md) |"
        )
        meta_rows.append(
            f"| `{name}` | {n0} | {n1} | {n2} ({100*n2/max(1,n0):.1f}%) | **{n4}** ({ratio:.1f}:1) | {ng} "
            f"| [推荐榜](frameworks/{name}/04_shortlist.md) · [未召回](frameworks/{name}/02_recall_audit.md) · [重排进出](frameworks/{name}/04_rerank_audit.md) |"
        )
    ga_lines.append(
        f"| **合计** | **{tot0}** | **{tot1}** | **{tot2} ({100*tot2/max(1,tot0):.1f}%)** | **{tot4} ({tot0/max(1,tot4):.1f}:1)** | **{totg}** | — |"
    )
    (comp_dir / "05_global_funnel_audit.md").write_text(comp_hdr + "\n".join(ga_lines) + "\n", encoding="utf-8")

    # Write 05_unlabeled_discovery.md (automatic unsupervised blind-spot clustering)
    write_unlabeled_discovery(ctx, fw_names, per_fw, policy, comp_hdr)

    # Auto-generate run_meta.md when running in versioned blueprint mode
    if ctx.is_versioned and ctx.run_meta_path is not None:
        engine_sha = get_engine_git_commit()
        w = policy["stage3_ranking"]["weights"]
        lw = policy["stage3_ranking"]["low_review_repo_override"]["weights"]
        cs = policy["stage3_ranking"]["cold_start"]
        rr = policy["stage4_reranking"]
        mmr_cfg = rr.get("mmr", {})
        diff_note = ctx.diff_from_prev or "—"
        meta_lines = [
            "> [← 返回 Post-Training Infra 导航页](../../../../README.md) · [← 返回本周期运行对比表](../README.md)\n",
            f"# Run 元信息与转化总览 · `{ctx.run_id}`\n",
            "## 一、可追溯元信息（Provenance）\n",
            "| 字段 | 值 |",
            "| :--- | :--- |",
            f"| **推荐版本号 (`run_id`)** | `{ctx.run_id}` |",
            f"| **生成时间 (`generated_at`)** | `{ctx.generated_at}` |",
            f"| **绑定抓取底座 (`snapshot_date`)** | `{ctx.snapshot_date}`（[crawl_summary.md](../../crawl_summary.md) · [repos_manifest.json](../../repos_manifest.json)） |",
            f"| **漏斗引擎代码 Commit (`engine_git_commit`)** | `{engine_sha}` |",
            f"| **相对上版改动 (`diff_from_prev_run`)** | {diff_note} |",
            "| **当次冻结配置副本** | [repos.json](config/repos.json) · [domains.json](config/domains.json) · [noise_rules.json](config/noise_rules.json) · [ranking_policy.json](config/ranking_policy.json) |",
            "| **跨仓自动报表** | [01_global_feature_audit.md](comparison/01_global_feature_audit.md) · [05_global_funnel_audit.md](comparison/05_global_funnel_audit.md) · [05_diffusion_matrix.md](comparison/05_diffusion_matrix.md) · [05_convergence_vs_divergence.md](comparison/05_convergence_vs_divergence.md) · [05_unlabeled_discovery.md](comparison/05_unlabeled_discovery.md) |",
            "\n### 关键策略参数摘录",
            f"- **概念探针数**：{len(domains_cfg['concepts'])}（`domains.json` v{domains_cfg.get('version', '?')}）",
            f"- **四因子权重**：`impact={w['impact']}, survival={w['survival']}, consensus={w['consensus']}, diffusion={w['diffusion']}`（低 Review 覆盖：`{lw['impact']} / {lw['survival']} / {lw['consensus']} / {lw['diffusion']}` + 下游引用替代共识）",
            f"- **冷启动保护**：近 {cs['recent_days']} 天 `survival_floor={cs['survival_floor_for_recent']}`、`boost_multiplier_max={cs['boost_multiplier_max']}`、重排预留 `{rr['cold_start_reserved_slots']}` 槽",
            f"- **重排去重**：`max_per_concept_cluster={rr['max_per_concept_cluster']}` · 真 MMR `enabled={mmr_cfg.get('enabled', False)}` (`lambda={mmr_cfg.get('lambda', 0.78)}`, `hard_cap={mmr_cfg.get('max_similarity_hard_cap', 0.55)}`)\n",
            f"## 二、全局漏斗转化指标与 {len(fw_names)} 仓直达入口\n",
            "| 框架 | Stage 0 总 PR | Stage 1 非噪音 | Stage 2 召回池 (%) | Stage 4 精读清单 (压缩比) | 墓地池 | 单仓产物直达 |",
            "| :--- | --: | --: | --: | --: | --: | :--- |",
            *meta_rows,
            f"| **合计** | **{tot0}** | **{tot1}** | **{tot2} ({100*tot2/max(1,tot0):.1f}%)** | **{tot4} ({tot0/max(1,tot4):.1f}:1)** | **{totg}** | — |",
        ]
        ctx.run_meta_path.write_text("\n".join(meta_lines) + "\n", encoding="utf-8")

    print(f"[stage5] Wrote 05_diffusion_matrix.md, 05_convergence_vs_divergence.md, 05_global_funnel_audit.md, 05_unlabeled_discovery.md in {time.time() - t0:.2f}s", flush=True)


if __name__ == "__main__":
    main()
