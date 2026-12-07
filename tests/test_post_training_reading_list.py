"""Check the Post-Training Infra mechanism map and reading list against the catalog."""

import json
import re
import unittest
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1] / "00-repo-reading/topics/post-training-infra"
READING_COLUMNS = ["进度", "#", "机制", "阅读深度", "本岗位重点看什么", "优先阅读入口"]
READING_DEPTHS = ("P0", "P1", "深度有分歧", "单方推荐")
MAP_COLUMNS = [
    "Domain", "总表序号", "功能 / 机制", "跨仓覆盖", "一句话白板原理",
    "工业难点", "代表 PR / Issue", "老系统类比", "精读入口",
]
LINK = re.compile(r"\[[^\]\n]+\]\(([^)\n]+)\)")
CONCEPT_ANCHOR = r"mechanism-([a-z0-9_]+)"
MAP_LINK = re.compile(r"\[([^\]]+)\]\(\.\./README\.md#" + CONCEPT_ANCHOR + r"\)")


def table_cells(markdown):
    return [
        [cell.strip() for cell in line.removeprefix("|").rstrip().removesuffix("|").split("|")]
        for line in markdown.splitlines() if line.startswith("|")
    ]


def domain_tables(markdown):
    """Read only the tables under Domain headings, excluding historical snapshots."""
    for section in re.split(r"(?m)(?=^#{2,3} )", markdown):
        heading, _, body = section.partition("\n")
        match = re.match(r"### Domain (\d+) · ", heading)
        if match:
            header, _, *rows = table_cells(body)
            yield match[1], heading, header, rows


class PostTrainingReadingList(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        config = ROOT / "funnel_config"
        taxonomy = json.loads((config / "domains.json").read_text())
        cls.concepts = taxonomy["concepts"]
        cls.domains = taxonomy["domains"]
        repos = json.loads((config / "repos.json").read_text())
        cls.frameworks = [repo["name"] for repo in repos["frameworks"]]
        cls.catalog = (ROOT / "README.md").read_text()
        cls.reading = (ROOT / "current-reading-list.md").read_text()
        cls.mechanisms = (ROOT / "mechanisms/README.md").read_text()

    def assert_concept_domain(self, concept_id, domain):
        self.assertIn(concept_id, self.concepts)
        configured = self.concepts[concept_id]["domain"]
        self.assertIn(configured, self.domains, concept_id)
        self.assertEqual(configured.split("-", 1)[0], domain, concept_id)

    def catalog_rows(self):
        """Associate each ID with its physical row within its Domain."""
        seen_domains = set()
        for domain, heading, header, rows in domain_tables(self.catalog):
            self.assertNotIn(domain, seen_domains, heading)
            seen_domains.add(domain)
            self.assertEqual(header[:3], ["序号", "功能 / 机制", "覆盖"], heading)
            self.assertEqual(header[-3:], ["来源（底座 · 检索）", "PR 锚点", "精读"], heading)
            self.assertCountEqual(header[3:-3], [f"`{repo}`" for repo in self.frameworks], heading)
            for ordinal, row in enumerate(rows, 1):
                self.assertEqual(len(row), len(header), f"{heading} 第 {ordinal} 项")
                anchors = re.findall(r'<a name="' + CONCEPT_ANCHOR + r'"></a>', row[1])
                self.assertEqual(len(anchors), 1, row[1])
                concept_id = anchors[0]
                self.assertEqual(row[0], str(ordinal), f"{concept_id} 应在 Domain {domain} 第 {ordinal} 项")
                self.assert_concept_domain(concept_id, domain)
                yield concept_id, domain, ordinal, row

    def test_catalog_ids_coverage_and_topic_links(self):
        seen_ids = []
        registered_topics = set()
        for concept_id, _, _, row in self.catalog_rows():
            with self.subTest(concept=concept_id):
                seen_ids.append(concept_id)
                states = Counter(row[3:-3])
                self.assertLessEqual(set(states), {"✅", "🚧", "—"})
                coverage = f"{states['✅']}/{len(self.frameworks)}"
                if states["🚧"]:
                    coverage = f"{states['✅']}✅+{states['🚧']}🚧"
                self.assertEqual(row[2].strip("*"), coverage)

                anchor_rel = f"snapshots/2026-12-04/anchors/{concept_id}.md"
                self.assertTrue((ROOT / anchor_rel).is_file(), f"缺少 PR 锚点页：{anchor_rel}")
                self.assertIn(anchor_rel, LINK.findall(row[-2]), f"{concept_id} 缺少 PR 锚点入口")

                concept = self.concepts[concept_id]
                topic = concept.get("reading_topic")
                if topic:
                    self.assertIn(concept.get("topic_status", "published"), {"draft", "published"})
                    self.assertNotIn(topic, registered_topics, "一个专题只登记到一个机制 ID")
                    registered_topics.add(topic)
                    self.assertTrue((ROOT / topic).is_file(), topic)
                    self.assertIn(topic, LINK.findall(row[-1]), f"{concept_id} 缺少专题入口")
                else:
                    self.assertNotIn("topic_status", concept, f"{concept_id} 尚未登记专题")
                    self.assertEqual(row[-1], "—", f"{concept_id} 尚未建精读专题，精读列应留空（—）")

        self.assertCountEqual(seen_ids, list(self.concepts), "总表的机制 ID 缺失、重复或未注册")
        topics_on_disk = {
            (folder / "README.md").relative_to(ROOT).as_posix()
            for folder in (ROOT / "mechanisms").iterdir()
            if folder.is_dir() and not folder.name.startswith(".") and folder.name != "reference"
        }
        self.assertSetEqual(registered_topics, topics_on_disk, "reading_topic 与专题目录不一致")

    def test_mechanism_map_positions_coverage_and_topics(self):
        catalog = {
            concept_id: (domain, str(ordinal), row[1].split("</a>", 1)[1].strip(), row[2].strip("*"))
            for concept_id, domain, ordinal, row in self.catalog_rows()
        }
        domain_headings = [heading.removeprefix("### ") for _, heading, _, _ in domain_tables(self.catalog)]
        topics = {key: entry["reading_topic"] for key, entry in self.concepts.items() if "reading_topic" in entry}
        tables = re.findall(r"(?m)(?:^\|[^\n]*\|[ \t]*(?:\n|$))+", self.mechanisms)
        self.assertEqual(len(tables), 1, "所有 Domain 分组须在同一张连续的 Markdown 宽表中")
        header, separator, *rows = table_cells(tables[0])
        self.assertEqual(header, MAP_COLUMNS)
        self.assertEqual(len(separator), len(header))
        for cell in separator:
            self.assertRegex(cell, r"^:?-+:?$")
        seen_groups = []
        seen_ids = set()
        domain = None
        previous_ordinal = 0
        for row in rows:
            with self.subTest(mechanism=row[:3]):
                self.assertEqual(len(row), len(header))
                if row[0]:
                    group = re.fullmatch(r"\*\*(Domain (\d+) · .+?)\*\*", row[0])
                    self.assertIsNotNone(group, "分组行首列应为总表的 Domain 标题")
                    self.assertFalse(any(row[1:]), "Domain 分组行的其余列应留空")
                    seen_groups.append(group[1])
                    domain = group[2]
                    previous_ordinal = 0
                    continue

                self.assertIsNotNone(domain, "机制行必须位于对应的 Domain 分组下")
                link = MAP_LINK.fullmatch(row[2])
                self.assertIsNotNone(link, "每行用机制名称链接到总表的一项")
                label, concept_id = link.groups()
                self.assertIn(concept_id, catalog)
                self.assertNotIn(concept_id, seen_ids, "一个机制只能占一行")
                seen_ids.add(concept_id)
                self.assertEqual((domain, row[1], label, row[3]), catalog[concept_id],
                                 f"{concept_id} 的 Domain、序号、名称或覆盖与总表不符")
                ordinal = int(row[1])
                self.assertGreater(ordinal, previous_ordinal, "同一 Domain 可跳号，须按总表序号递增")
                previous_ordinal = ordinal

                entries = LINK.findall(row[-1])
                self.assertTrue(entries, "精读入口应指向专题、局部实现或检索底稿")
                navs = {
                    f"mechanisms/{target}" for target in entries
                    if re.fullmatch(r"[^./][^/]*/README\.md", target)
                }
                expected_topic = topics.get(concept_id)
                self.assertSetEqual(navs, {expected_topic} if expected_topic else set(),
                                    f"{concept_id} 的专题导航与 reading_topic 不符")
                if expected_topic and self.concepts[concept_id].get("topic_status", "published") == "published":
                    slug = Path(expected_topic).parent.name
                    self.assertIn(f"{slug}/{slug}-mechanism.md", entries, f"{concept_id} 缺少机制正文")
        self.assertEqual(seen_groups, domain_headings, "请按总表顺序保留所有 Domain，包括暂时无机制的组")
        self.assertFalse(topics.keys() - seen_ids, "机制页遗漏已登记的独立专题")

    def test_reading_selection_and_counts(self):
        seen_ids = set()
        numbers = set()
        depths = Counter()
        for domain, heading, header, rows in domain_tables(self.reading):
            self.assertEqual(header, READING_COLUMNS, heading)
            self.assertRegex(heading, rf"（{len(rows)} 项(?:，全选)?）$")
            if "全选" in heading:
                domain_size = sum(c["domain"].split("-", 1)[0] == domain for c in self.concepts.values())
                self.assertEqual(len(rows), domain_size, heading)
            for row in rows:
                with self.subTest(item=row[:3]):
                    self.assertEqual(len(row), len(header))
                    number, label, depth = row[1:4]
                    self.assertRegex(number, r"^[1-9]\d*$")
                    self.assertNotIn(number, numbers)
                    numbers.add(number)
                    link = re.fullmatch(r"\[[^\]]+\]\(README\.md#" + CONCEPT_ANCHOR + r"\)", label)
                    self.assertIsNotNone(link, "机制名称须链接到总表对应行")
                    concept_id = link[1]
                    self.assert_concept_domain(concept_id, domain)
                    anchor_rel = f"snapshots/2026-12-04/anchors/{concept_id}.md"
                    self.assertIn(anchor_rel, LINK.findall(row[-1]), f"{concept_id} 在阅读清单缺少 PR 锚点")
                    concept = self.concepts[concept_id]
                    if concept.get("topic_status") == "draft":
                        self.assertIn(concept["reading_topic"], LINK.findall(row[-1]))
                    self.assertNotIn(concept_id, seen_ids)
                    seen_ids.add(concept_id)
                    self.assertIn(depth, READING_DEPTHS)
                    depths[depth] += 1

        summary = next(line for line in self.reading.splitlines() if line.startswith("> **筛选口径**"))
        self.assertIn(f"共 {len(seen_ids)} 项", summary)
        for depth in READING_DEPTHS:
            self.assertRegex(summary, rf"{depth} {depths[depth]} 项\b")

    def test_reading_order_includes_every_selected_item_once(self):
        headings = re.findall(r"^## (.+)$", self.reading, re.M)
        self.assertEqual(headings, ["一、按 Domain 归类的岗位阅读机制", "二、表外两项硬性基础补充（两方共同提醒）", "三、推荐阅读顺序"])
        route = self.reading.split("## 三、推荐阅读顺序\n", 1)[1]
        stages = re.split(r"(?m)^### 阶段 (\d+) · .+$", route)
        self.assertEqual(stages[1::2], ["0", "1", "2", "3", "4"])

        selected = {}
        for domain, _, _, rows in domain_tables(self.reading):
            for row in rows:
                number = row[1]
                self.assertIn(f'<a name="reading-{number}"></a>', row[-1])
                selected[number] = (domain, row[3])
        ordered_items = []
        for stage in stages[2::2]:
            links = re.findall(
                r"^\*\*(\d+)\. \[#(\d+) [^\]]+\]\(#reading-(\d+)\)\*\*\s*\[D(\d+) · ([^·\]]+)", stage, re.M
            )
            self.assertTrue(links, "每个阶段至少包含一个清单条目")
            for position, label, target, domain, depth in links:
                self.assertEqual(position, f"{len(ordered_items):02d}")
                self.assertEqual(label, target)
                self.assertIn(target, selected)
                self.assertEqual((domain, depth.strip()), selected[target], f"#{target} 的 Domain 或深度与主表不符")
                ordered_items.append(target)
        self.assertCountEqual(ordered_items, list(selected), "阅读顺序与 Domain 主表存在遗漏或重复")

    def test_walkthrough_and_tito_have_distinct_reading_entries(self):
        scenario = "scenarios/trajectory-management/README.md"
        tito = "mechanisms/tito-token-continuity/README.md"
        harness = "mechanisms/agent-sandbox-harness/README.md"
        self.assertEqual(self.concepts["tito_token_continuity"]["reading_topic"], tito)
        self.assertEqual(self.concepts["agent_sandbox_harness"]["reading_topic"], harness)
        reading_row = next(line for line in self.reading.splitlines() if '<a name="reading-3">' in line)
        self.assertIn(tito, LINK.findall(reading_row))
        self.assertIn(scenario, LINK.findall(reading_row))
        self.assertIn("scenarios/README.md", LINK.findall(self.catalog))
        self.assertIn("trajectory-management/README.md", LINK.findall((ROOT / "scenarios/README.md").read_text()))
        scenario_links = LINK.findall((ROOT / scenario).read_text())
        for topic in (tito, harness):
            self.assertIn(f"../../{topic}", scenario_links)
        section = "trajectory-management-mechanism.md#match-second-request"
        self.assertIn(f"../../scenarios/trajectory-management/{section}", LINK.findall((ROOT / tito).read_text()))
        walkthrough = (ROOT / scenario).parent / section.split("#")[0]
        self.assertIn('<a id="match-second-request"></a>', walkthrough.read_text())

    def test_local_navigation_and_anchors(self):
        documents = [("README.md", self.catalog), ("current-reading-list.md", self.reading),
                     ("mechanisms/README.md", self.mechanisms)]
        for concept in self.concepts.values():
            if concept.get("topic_status") != "draft":
                continue
            nav = ROOT / concept["reading_topic"]
            contents = nav.read_text()
            reports = sorted((nav.parent / "reports").glob("*.md"))
            indexed = {urlsplit(link).path for link in LINK.findall(contents) if link.startswith("reports/")}
            self.assertSetEqual(indexed, {path.relative_to(nav.parent).as_posix() for path in reports},
                                f"{nav} 中的采证索引与已建报告不一致")
            documents.append((nav.relative_to(ROOT).as_posix(), contents))
            documents.extend((p.relative_to(ROOT).as_posix(), p.read_text()) for p in reports)
        anchors_dir = ROOT / "snapshots/2026-12-04/anchors"
        documents.extend(
            (p.relative_to(ROOT).as_posix(), p.read_text())
            for p in sorted(anchors_dir.glob("*.md"))
        )
        for name, markdown in documents:
            for target in LINK.findall(markdown):
                url = urlsplit(target)
                if url.scheme or url.netloc:
                    continue
                with self.subTest(document=name, link=target):
                    source = ROOT / name
                    path = (source.parent / unquote(url.path)).resolve() if url.path else source
                    self.assertTrue(path.is_file(), f"本地链接目标不存在：{path}")
                    if url.fragment.startswith("mechanism-"):
                        self.assertEqual(path, ROOT / "README.md")
                        self.assertEqual(self.catalog.count(f'<a name="{url.fragment}"></a>'), 1)
        for line in self.catalog.splitlines():
            if "current-reading-list.md" in LINK.findall(line):
                self.assertNotRegex(line, r"\d+\s*项", "入选数只在阅读清单维护")


if __name__ == "__main__":
    unittest.main()
