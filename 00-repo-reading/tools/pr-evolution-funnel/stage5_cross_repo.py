#!/usr/bin/env python3
"""Stage 5: Cross-Repo Concept Diffusion Matrix, Convergence vs Divergence, & Global Funnel Audit.

Reads all configured frameworks' filtered/{01_features,02_recalled,02_graveyard,04_shortlist}.jsonl
and emits into comparison/:
  - 05_diffusion_matrix.md
  - 05_convergence_vs_divergence.md
  - 05_global_funnel_audit.md
"""

from __future__ import annotations

import datetime as dt
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import load_repos, parse_topic_args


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
    topic_dir, selected = parse_topic_args("Stage 5: Cross-repo diffusion & convergence synthesis.")
    fws = load_repos(topic_dir, selected)
    domains_cfg = json.loads((topic_dir / "funnel_config" / "domains.json").read_text(encoding="utf-8"))
    comp_dir = topic_dir / "comparison"
    comp_dir.mkdir(parents=True, exist_ok=True)

    fw_names = [f["name"] for f in fws]
    per_fw = {}
    for fw in fws:
        name = fw["name"]
        fd = topic_dir / "frameworks" / name / "filtered"
        per_fw[name] = {
            "repo": fw["repo"],
            "features": load_jsonl(fd / "01_features.jsonl"),
            "recalled": load_jsonl(fd / "02_recalled.jsonl"),
            "graveyard": load_jsonl(fd / "02_graveyard.jsonl"),
            "shortlist": load_jsonl(fd / "04_shortlist.jsonl"),
        }

    # 1. Compute earliest merged core PR per (concept, repo) + total merged primary count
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
                first = matches[0]
                concept_timeline[ck][name] = {
                    "first_pr": first,
                    "count": len(matches),
                    "date": (first.get("merged_at") or first.get("created_at") or "")[:10],
                    "dt": parse_dt(first.get("merged_at") or first.get("created_at")),
                }

    # Write 05_diffusion_matrix.md
    diff_lines = [
        "# Stage 5 跨框架概念扩散时滞矩阵（Originator → 吸收顺序）\n",
        f"- **统计口径**：仅统计已合入（`MERGED`）、含核心代码修改、且标题/标签/核心路径精准命中（`primary_concepts`）的 PR，按合并时间排序。\n",
        "## 一、20 个核心机制的首次落地时间轴（跨 9 框架）\n",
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

    (comp_dir / "05_diffusion_matrix.md").write_text("\n".join(diff_lines) + "\n", encoding="utf-8")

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

    (comp_dir / "05_convergence_vs_divergence.md").write_text("\n".join(cd_lines) + "\n", encoding="utf-8")

    # Write 05_global_funnel_audit.md
    ga_lines = [
        "# Stage 5 全局漏斗转化与质量审计总表\n",
        "| 框架 | Stage 0 总 PR | Stage 1 核心非噪音 | Stage 2 召回池 (%) | Stage 4 精读清单 (压缩比) | 架构墓地池 | 单仓产物入口 |",
        "| :--- | --: | --: | --: | --: | --: | :--- |",
    ]
    tot0 = tot1 = tot2 = tot4 = totg = 0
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
        ga_lines.append(
            f"| `{name}` | {n0} | {n1} | {n2} ({100*n2/max(1,n0):.1f}%) | **{n4}** ({ratio:.1f}:1) | {ng} "
            f"| [shortlist](../frameworks/{name}/filtered/04_shortlist.md) · [audit](../frameworks/{name}/filtered/04_rerank_audit.md) |"
        )
    ga_lines.append(
        f"| **合计** | **{tot0}** | **{tot1}** | **{tot2} ({100*tot2/max(1,tot0):.1f}%)** | **{tot4} ({tot0/max(1,tot4):.1f}:1)** | **{totg}** | — |"
    )
    (comp_dir / "05_global_funnel_audit.md").write_text("\n".join(ga_lines) + "\n", encoding="utf-8")

    print(f"[stage5] Wrote 05_diffusion_matrix.md, 05_convergence_vs_divergence.md, 05_global_funnel_audit.md in {time.time() - t0:.2f}s", flush=True)


if __name__ == "__main__":
    main()
