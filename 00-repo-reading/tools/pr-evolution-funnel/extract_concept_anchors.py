#!/usr/bin/env python3
"""Extract per-concept PR evidence pools from raw/filtered funnel data and search reports."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

TOPIC_ROOT = Path(__file__).resolve().parents[2] / "topics" / "post-training-infra"
FRAMEWORKS_DIR = TOPIC_ROOT / "frameworks"
SNAPSHOT_DIR = TOPIC_ROOT / "snapshots" / "2026-12-04"
V1_DIR = SNAPSHOT_DIR / "runs" / "v1-baseline"
SEARCHES_DIR = SNAPSHOT_DIR / "searches"
ANCHORS_RAW_DIR = SNAPSHOT_DIR / "anchors" / "raw"

RE_URL = re.compile(r"https://github\.com/([^/]+/[^/]+)/(pull|issues)/(\d+)")


def load_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def parse_readme_catalog() -> dict[str, dict]:
    text = (TOPIC_ROOT / "README.md").read_text(encoding="utf-8")
    catalog = {}
    current_domain_num = None
    current_domain_label = None
    for line in text.splitlines():
        m_dom = re.match(r"^### Domain (\d+) · (.+)$", line)
        if m_dom:
            current_domain_num = m_dom[1]
            current_domain_label = m_dom[2].strip()
            continue
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.removeprefix("|").rstrip().removesuffix("|").split("|")]
        if len(cells) < 5:
            continue
        m_anchor = re.search(r'<a name="mechanism-([a-z0-9_]+)"></a>(.+)$', cells[1])
        if not m_anchor:
            continue
        cid = m_anchor[1]
        display_label = m_anchor[2].strip()
        coverage = cells[2].strip("*")
        catalog[cid] = {
            "domain_num": current_domain_num,
            "domain_label": current_domain_label,
            "display_label": display_label,
            "coverage": coverage,
            "source_col": cells[-2] if len(cells) == 14 else cells[-3],
        }
    return catalog


def parse_diffusion_matrix() -> dict[str, dict]:
    path = V1_DIR / "comparison" / "05_diffusion_matrix.md"
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    header_idx = next(i for i, l in enumerate(lines) if l.startswith("| 概念 |"))
    headers = [c.strip().strip("`") for c in lines[header_idx].strip("|").split("|")]
    fw_cols = headers[5:]  # ['verl', 'slime', ...]

    result = {}
    for line in lines[header_idx + 2 :]:
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) != len(headers):
            continue
        cid = cells[0].split("<br>", 1)[0].strip("` ")
        first_merged = {}
        for fw, cell in zip(fw_cols, cells[5:]):
            if cell == "—":
                continue
            m_url = RE_URL.search(cell)
            m_date = re.search(r"\[(\d{4}-\d{2}-\d{2})\]", cell)
            if m_url:
                first_merged[fw] = {
                    "number": int(m_url[3]),
                    "date": m_date[1] if m_date else None,
                    "url": m_url[0],
                }
        result[cid] = {
            "originator": cells[3].replace("`", ""),
            "diffusion_lag": cells[4],
            "first_merged": first_merged,
        }
    return result


def parse_search_docs(repo_to_fw: dict[str, str]) -> dict[str, list[dict]]:
    """Map the 10 newer blind-spot concepts to PRs/Issues explicitly cited in searches/*.md."""
    hits: dict[str, list[dict]] = defaultdict(list)

    def add_urls_from_text(cid: str, chunk: str, source_name: str):
        seen = set()
        for m in RE_URL.finditer(chunk):
            repo, kind, num_s = m.group(1), m.group(2), int(m.group(3))
            fw = repo_to_fw.get(repo)
            if not fw:
                continue
            key = (fw, kind, num_s)
            if key in seen:
                continue
            seen.add(key)
            hits[cid].append({
                "framework": fw,
                "repo": repo,
                "kind": kind,
                "number": num_s,
                "url": m.group(0),
                "search_source": source_name,
            })

    # 1. eval-repro-sandbox.md
    eval_text = (SEARCHES_DIR / "2026-12-04-eval-repro-sandbox.md").read_text(encoding="utf-8")
    sec1 = eval_text.split("## 一、自动化评估体系", 1)[1].split("## 二、实验复现与全链路", 1)[0]
    sec2 = eval_text.split("## 二、实验复现与全链路", 1)[1].split("## 三、沙箱编排", 1)[0]
    sec3 = eval_text.split("## 三、沙箱编排", 1)[1].split("## 四、与漏斗推荐", 1)[0]
    add_urls_from_text("automated_eval_and_judge", sec1, "2026-12-04-eval-repro-sandbox.md#一")
    add_urls_from_text("repro_and_observability_trace", sec2, "2026-12-04-eval-repro-sandbox.md#二")
    add_urls_from_text("sandbox_orchestration_governance", sec3, "2026-12-04-eval-repro-sandbox.md#三")

    # 2. unlabeled-cluster-discovery.md
    cluster_text = (SEARCHES_DIR / "2026-12-04-unlabeled-cluster-discovery.md").read_text(encoding="utf-8")
    cluster_map = {
        "1": "score_centering_and_sampling_replay",
        "2": "inflight_rollout_recovery",
        "3": "shared_prefix_tree_training",
        "4": "offload_and_colocation_scheduling",
        "5": "pd_disaggregation_and_routing",
        "7": "megatron_bridge_unified_adapter",
    }
    for line in cluster_text.splitlines():
        if not line.startswith("| **"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        num = cells[0].strip("* ")
        if num in cluster_map:
            add_urls_from_text(cluster_map[num], line, f"2026-12-04-unlabeled-cluster-discovery.md#cluster-{num}")

    # 3. mega-kernel-and-fused-ops.md
    mega_text = (SEARCHES_DIR / "2026-12-04-mega-kernel-and-fused-ops.md").read_text(encoding="utf-8")
    add_urls_from_text("fused_rl_kernels", mega_text, "2026-12-04-mega-kernel-and-fused-ops.md")

    return hits


def main() -> None:
    ANCHORS_RAW_DIR.mkdir(parents=True, exist_ok=True)
    domains_cfg = json.loads((TOPIC_ROOT / "funnel_config" / "domains.json").read_text(encoding="utf-8"))
    repos_cfg = json.loads((TOPIC_ROOT / "funnel_config" / "repos.json").read_text(encoding="utf-8"))

    fw_list = [r["name"] for r in repos_cfg["frameworks"]]
    repo_to_fw = {r["repo"]: r["name"] for r in repos_cfg["frameworks"]}
    fw_to_repo = {r["name"]: r["repo"] for r in repos_cfg["frameworks"]}

    concepts = domains_cfg["concepts"]
    domain_meta = domains_cfg["domains"]
    catalog = parse_readme_catalog()
    diffusion = parse_diffusion_matrix()
    search_hits = parse_search_docs(repo_to_fw)

    compiled_pats = {
        cid: [re.compile(p, re.I) for p in cfg.get("patterns", [])]
        for cid, cfg in concepts.items()
    }

    # Load per-framework datasets once
    raw_prs: dict[str, dict[int, dict]] = {}
    raw_issues: dict[str, dict[int, dict]] = {}
    feat_by_fw: dict[str, dict[int, dict]] = {}
    rank_by_fw: dict[str, dict[int, dict]] = {}
    shortlist_by_fw: dict[str, dict[int, dict]] = {}

    # Also build global concept -> list of (fw, pr_num) for fast aggregation & cross-concept lookup
    concept_to_prs: dict[str, list[tuple[str, int]]] = defaultdict(list)
    pr_all_concepts: dict[tuple[str, int], set[str]] = defaultdict(set)

    for fw in fw_list:
        raw_prs[fw] = {row["number"]: row for row in load_jsonl(FRAMEWORKS_DIR / fw / "raw" / "prs.jsonl")}
        raw_issues[fw] = {row["number"]: row for row in load_jsonl(FRAMEWORKS_DIR / fw / "raw" / "issues.jsonl")}
        feats = load_jsonl(FRAMEWORKS_DIR / fw / "filtered" / "01_features.jsonl")
        ranks = load_jsonl(FRAMEWORKS_DIR / fw / "filtered" / "03_ranked.jsonl")
        shorts = load_jsonl(V1_DIR / "frameworks" / fw / "04_shortlist.jsonl")

        feat_by_fw[fw] = {r["number"]: r for r in feats}
        rank_by_fw[fw] = {r["number"]: r for r in ranks}
        shortlist_by_fw[fw] = {r["number"]: r for r in shorts}

        for r in feats:
            num = r["number"]
            title = r.get("title", "")
            pcs = set(r.get("primary_concepts", []))
            for cid in pcs:
                concept_to_prs[cid].append((fw, num))
                pr_all_concepts[(fw, num)].add(cid)
            # For the 10 newer concepts not in v1-baseline primary_concepts, match title patterns
            for cid, pats in compiled_pats.items():
                if cid in diffusion:
                    continue
                if any(p.search(title) for p in pats):
                    concept_to_prs[cid].append((fw, num))
                    pr_all_concepts[(fw, num)].add(cid)

    # Ensure search_hits also register into pr_all_concepts (for pull requests)
    for cid, items in search_hits.items():
        for item in items:
            if item["kind"] == "pull":
                pr_all_concepts[(item["framework"], item["number"])].add(cid)

    def make_record(fw: str, kind: str, num: int, cid: str) -> dict | None:
        if kind == "issues":
            row = raw_issues[fw].get(num)
            if not row:
                return None
            return {
                "framework": fw,
                "repo": fw_to_repo[fw],
                "kind": "issues",
                "number": num,
                "url": row["url"],
                "title": row["title"],
                "state": row["state"],
                "date": (row.get("closed_at") or row.get("created_at") or "")[:10],
                "arch_score": None,
                "rank_in_repo": None,
                "in_shortlist": False,
                "is_diffusion_first": False,
                "touched_core_modules": [],
                "primary_concepts": [],
                "all_concepts": [cid],
            }
        feat = feat_by_fw[fw].get(num)
        raw = raw_prs[fw].get(num)
        base = feat or raw
        if not base:
            return None
        rk = rank_by_fw[fw].get(num)
        sh = shortlist_by_fw[fw].get(num)
        diff_first = diffusion.get(cid, {}).get("first_merged", {}).get(fw, {}).get("number") == num
        return {
            "framework": fw,
            "repo": fw_to_repo[fw],
            "kind": "pull",
            "number": num,
            "url": base["url"],
            "title": base["title"],
            "state": base["state"],
            "date": (base.get("merged_at") or base.get("closed_at") or base.get("created_at") or "")[:10],
            "arch_score": round(rk["arch_score"], 4) if rk and "arch_score" in rk else None,
            "rank_in_repo": rk.get("rank_in_repo") if rk else None,
            "in_shortlist": sh is not None,
            "is_diffusion_first": diff_first,
            "touched_core_modules": (feat or {}).get("touched_core_modules", []),
            "primary_concepts": (feat or {}).get("primary_concepts", []),
            "all_concepts": sorted(pr_all_concepts.get((fw, num), {cid})),
        }

    summary = []
    for cid, cfg in concepts.items():
        cat = catalog[cid]
        diff = diffusion.get(cid)
        is_v1_concept = diff is not None

        # Collect full stats from concept_to_prs
        per_fw_stats: dict[str, dict[str, int]] = {fw: {"total": 0, "merged": 0, "open": 0, "closed": 0, "shortlist": 0} for fw in fw_list}
        all_items_by_fw: dict[str, list[dict]] = defaultdict(list)
        seen_keys: set[tuple[str, str, int]] = set()

        # 1) Add search_hits first
        search_sources_map: dict[tuple[str, str, int], list[str]] = defaultdict(list)
        for sh_item in search_hits.get(cid, []):
            key = (sh_item["framework"], sh_item["kind"], sh_item["number"])
            search_sources_map[key].append(sh_item["search_source"])
            if key not in seen_keys:
                rec = make_record(sh_item["framework"], sh_item["kind"], sh_item["number"], cid)
                if rec:
                    rec["in_searches"] = search_sources_map[key]
                    all_items_by_fw[sh_item["framework"]].append(rec)
                    seen_keys.add(key)

        # 2) Add diffusion first_merged PRs
        if diff:
            for fw, d_item in diff["first_merged"].items():
                key = (fw, "pull", d_item["number"])
                if key not in seen_keys:
                    rec = make_record(fw, "pull", d_item["number"], cid)
                    if rec:
                        rec["in_searches"] = []
                        all_items_by_fw[fw].append(rec)
                        seen_keys.add(key)

        # 3) Collect all 01_features / 03_ranked / 04_shortlist hits
        total_ranked = 0
        total_shortlist = 0
        for fw, num in concept_to_prs.get(cid, []):
            feat = feat_by_fw[fw][num]
            st = feat["state"].lower()
            per_fw_stats[fw]["total"] += 1
            if st in per_fw_stats[fw]:
                per_fw_stats[fw][st] += 1
            if num in rank_by_fw[fw]:
                total_ranked += 1
            if num in shortlist_by_fw[fw]:
                total_shortlist += 1
                per_fw_stats[fw]["shortlist"] += 1

            key = (fw, "pull", num)
            if key not in seen_keys:
                rec = make_record(fw, "pull", num, cid)
                if rec:
                    rec["in_searches"] = search_sources_map.get(key, [])
                    all_items_by_fw[fw].append(rec)
                    seen_keys.add(key)

        # Also check shortlist PRs that might only be in matched_concepts if primary is sparse (e.g., prefix_cache)
        for fw in fw_list:
            for num, sh in shortlist_by_fw[fw].items():
                if cid in sh.get("matched_concepts", []):
                    key = (fw, "pull", num)
                    if key not in seen_keys:
                        rec = make_record(fw, "pull", num, cid)
                        if rec:
                            rec["in_searches"] = search_sources_map.get(key, [])
                            rec["matched_only"] = True
                            all_items_by_fw[fw].append(rec)
                            seen_keys.add(key)

        # Select top candidates per framework: always keep search hits, diffusion first, shortlist; plus top MERGED/OPEN/Revert
        selected_by_fw = {}
        for fw in fw_list:
            items = all_items_by_fw.get(fw, [])
            if not items:
                continue
            def sort_key(r: dict):
                return (
                    1 if r.get("in_searches") else 0,
                    1 if r.get("is_diffusion_first") else 0,
                    1 if (r.get("in_shortlist") and not r.get("matched_only")) else 0,
                    1 if r["state"] == "MERGED" else (0.5 if r["state"] == "OPEN" else 0),
                    r["arch_score"] if r["arch_score"] is not None else -1.0,
                    r["number"],
                )
            items_sorted = sorted(items, key=sort_key, reverse=True)
            must_keep = [r for r in items_sorted if r.get("in_searches") or r.get("is_diffusion_first") or (r.get("in_shortlist") and not r.get("matched_only"))]
            rest = [r for r in items_sorted if r not in must_keep]
            # Keep up to 10 total per framework (or more if must_keep > 10)
            chosen = must_keep + rest[: max(0, 10 - len(must_keep))]
            selected_by_fw[fw] = chosen

        # Compute cross-concept PRs grouped by other concept
        cross_groups: dict[str, list[dict]] = defaultdict(list)
        for fw, items in selected_by_fw.items():
            for r in items:
                for other_cid in r.get("all_concepts", []):
                    if other_cid != cid:
                        cross_groups[other_cid].append(r)

        # Also scan full concept_to_prs for high-score cross hits even if not in top 10
        for fw, num in concept_to_prs.get(cid, []):
            for other_cid in pr_all_concepts.get((fw, num), set()):
                if other_cid != cid:
                    if not any(x["framework"] == fw and x["number"] == num for x in cross_groups[other_cid]):
                        rec = make_record(fw, "pull", num, cid)
                        if rec:
                            cross_groups[other_cid].append(rec)

        cross_summary = {}
        for other_cid, recs in sorted(cross_groups.items(), key=lambda kv: len(kv[1]), reverse=True)[:6]:
            recs_sorted = sorted(
                recs,
                key=lambda r: (1 if r["state"] == "MERGED" else 0, r["arch_score"] or -1.0, r["number"]),
                reverse=True,
            )[:4]
            cross_summary[other_cid] = {
                "other_label": catalog[other_cid]["display_label"],
                "total_shared": len(recs),
                "top_prs": [
                    {
                        "framework": r["framework"],
                        "number": r["number"],
                        "url": r["url"],
                        "state": r["state"],
                        "title": r["title"],
                        "arch_score": r["arch_score"],
                    }
                    for r in recs_sorted
                ],
            }

        payload = {
            "concept_id": cid,
            "domain": cfg["domain"],
            "domain_num": cat["domain_num"],
            "domain_label": cat["domain_label"],
            "display_label": cat["display_label"],
            "coverage": cat["coverage"],
            "is_v1_concept": is_v1_concept,
            "reading_topic": cfg.get("reading_topic"),
            "topic_status": cfg.get("topic_status"),
            "diffusion": diff,
            "stats": {
                "total_hits_01": sum(v["total"] for v in per_fw_stats.values()),
                "total_ranked_03": total_ranked,
                "total_shortlist_04": total_shortlist,
                "search_citations": len(search_hits.get(cid, [])),
                "per_framework": {fw: s for fw, s in per_fw_stats.items() if s["total"] > 0 or fw in selected_by_fw},
            },
            "candidates_by_framework": selected_by_fw,
            "cross_concept_prs": cross_summary,
        }
        out_path = ANCHORS_RAW_DIR / f"{cid}.json"
        out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        cand_count = sum(len(v) for v in selected_by_fw.values())
        summary.append((cat["domain_num"], cid, cand_count, payload["stats"]["total_hits_01"], payload["stats"]["search_citations"], len(cross_summary)))

    print(f"Generated {len(summary)} raw anchor JSONs in {ANCHORS_RAW_DIR}:")
    for dom, cid, cands, hits01, sc, cross in summary:
        print(f"  D{dom} {cid:40s} cands={cands:3d} hits01={hits01:4d} search={sc:2d} cross={cross}")


if __name__ == "__main__":
    main()
