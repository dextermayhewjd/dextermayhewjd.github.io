from pathlib import Path
import html
import re
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
PREVIEW = ROOT / "content/projects"


class SourceReadingPreviewTests(unittest.TestCase):
    def test_harbor_batch_task_flow_preserves_scope_tree(self):
        step = ROOT / "00-repo-reading/repositories/dressage/topics/02-harbor-integration/steps/step-010-harbor-rollout-entry"
        scope = (step / "01-scope.md").read_text().split("### 3.2 ", 1)[1]
        task = (step / "05-task-flow.md").read_text().split("## 2. ", 1)[1]
        fence = re.compile(r"(?ms)^```text\n(.*?)\n^```$")
        tree = fence.search(scope)[1]
        self.assertEqual(fence.search(task)[1], tree)
        labels = [line.split("\t", 1)[0] for line in tree.splitlines() if line]
        stops = [label.strip() for label in labels if re.match("[①-⑧]", label)]
        self.assertEqual([label[0] for label in stops], list("①②③④⑤⑥⑦⑧"))
        page = (PREVIEW / "dressage/step-010/index.md").read_text()
        overview = re.compile(r"(?ms)^#{3,4} 3\.1 .*?^```text\n(.*?)\n^```$")
        batch_map = overview.search(page)[1]
        self.assertEqual(batch_map, overview.search((step / "01-scope.md").read_text())[1])
        trial_map = overview.search((PREVIEW / "dressage/step-011/index.md").read_text())[1]
        batch_rows = [line.split("\t") for line in batch_map.splitlines()[1:]]
        trial_rows = [line.split("\t") for line in trial_map.splitlines()[1:]]
        self.assertEqual([(r[1].strip(), r[2].rstrip()) for r in batch_rows],
                         [(r[0].strip(), r[1].rstrip()) for r in trial_rows])
        marks = {r[2].strip(" │├└─"): r[0].strip() for r in batch_rows if r[0].strip()}
        self.assertEqual(len(marks), 7)
        self.assertEqual(marks["_run_harbor_rollout"], "★ ③ ⑥ ⑦")
        self.assertEqual(marks["return RolloutFnTrainOutput(...)"], "★ ⑧")
        for row in batch_rows:
            if len(row) == 4:
                self.assertNotRegex(row[3], r"[★①-⑳]|本步")
        entries = re.findall(r"^\| ([①-⑧][^|]*?) \| \[[^]]+\]\(([^)]+)\)", page, re.M)
        self.assertEqual([label for label, _ in entries], stops)
        self.assertTrue(entries[0][1].endswith(".sh#L67"))
        self.assertEqual(len({target for _, target in entries}), 8)
        for label, target in entries[1:]:
            self.assertIn(f'id="{target[1:]}" tabindex="-1">{label[0]}', page)

    def test_harbor_trial_overview_preserves_the_scope_handoffs(self):
        step = ROOT / "00-repo-reading/repositories/dressage/topics/02-harbor-integration/steps/step-011-harbor-trial-lifecycle"
        scope = (step / "01-scope.md").read_text()
        page = (PREVIEW / "dressage/step-011/index.md").read_text()
        overview = re.compile(r"(?ms)^#{3,4} 3\.1 .*?^```text\n(.*?)\n^```$")
        tree = overview.search(scope)[1]
        self.assertEqual(overview.search(page)[1], tree)
        stage = re.search(r'step-reading-panes stage="([^"]+)"', page)[1]
        rows = [row.split("\t") for row in tree.splitlines() if stage in row]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0].strip(), "Harbor 执行任务")
        self.assertIn("result = await job.run()", rows[0][1])

    def test_harbor_trial_page_shows_the_whole_stage_and_both_local_trees(self):
        hugo = shutil.which("hugo")
        if not hugo:
            self.skipTest("Hugo required to render the reading panes")
        source = ROOT / "00-repo-reading/repositories/dressage/topics/02-harbor-integration/steps/step-011-harbor-trial-lifecycle/01-scope.md"
        scope = source.read_text()
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run([hugo, "-D", "--quiet", "--destination", directory], cwd=ROOT, check=True)
            page = (Path(directory) / "projects/dressage/step-011/index.html").read_text()

        outline = re.search(r'<ol class="scope-code scope-columns">(.*?)</ol>', page, re.S)[1]
        active, = re.findall(r'<li aria-current="step">(.*?)</li>', outline, re.S)
        calls = [html.unescape(call) for call in re.findall(r"<code>(.*?)</code>", active)]
        overview = re.search(r"(?ms)^### 3\.1 .*?^```text\n(.*?)\n^```$", scope)[1]
        stage = [line.split("\t")[1].rstrip() for line in overview.splitlines() if line]
        start = next(i for i, call in enumerate(stage) if "result = await job.run()" in call)
        end = next(i for i, call in enumerate(stage) if "return self._job_result" in call)
        self.assertEqual(calls, stage[start:end+1])

        excerpt = scope.split("<!-- scope-trees:start -->")[1].split("<!-- scope-trees:end -->")[0]
        blocks = re.findall(r"(?ms)^```text\n(.*?)\n^```$", excerpt)
        self.assertEqual(len(blocks), 2)
        expected = []
        for block in blocks:
            for row in filter(None, block.splitlines()):
                label, call, *notes = row.split("\t")
                expected.append((label.strip(), call.rstrip(), "".join(notes).removeprefix("# ")))
        rendered = re.findall(r'<div class="reading-handoff-row[^"]*"><span>(.*?)</span>\s*<code>(.*?)</code>\s*<span class="reading-call-note">(.*?)</span>', page)
        self.assertEqual([tuple(map(html.unescape, row)) for row in rendered], expected * 2)

        panel = page.split("<div data-call-tree", 1)[1]
        before_trial, after_trial = panel.split("<strong>B · 一次 Trial 怎样完成并返回</strong>", 1)
        entry_items = re.search(r"<ul>(.*?)</ul>", before_trial, re.S)[1]
        self.assertEqual(re.findall(r"<li><strong>(.*?)</strong>", entry_items),
                         ["★ 从 A 树选一个 Task", "队列准备 Trial", "进入 B 树"])
        self.assertIn("src/harbor/trial/queue.py#L194", entry_items)
        self.assertNotIn("跟入其中一个 Task。队列沿", before_trial)
        return_items = re.search(r"<ul>(.*?)</ul>", after_trial, re.S)[1]
        self.assertEqual(re.findall(r"<li><strong>(.*?)</strong>", return_items),
                         ["一次 Trial 完成", "整批 Task 完成", "Dressage 接手"])

    def test_harbor_creation_scope_tracks_the_same_stages_and_reading_positions_on_the_web(self):
        step = "dressage/topics/02-harbor-integration/steps/step-012-task-agent-verifier"
        scope = (ROOT / "00-repo-reading/repositories" / step / "01-scope.md").read_text()
        page = (PREVIEW / "dressage/step-012/index.md").read_text()
        overview = re.compile(r"(?ms)^#{3,4} 3\.1 .*?^```text\n(.*?)\n^```$")
        self.assertEqual(overview.search(page)[1], overview.search(scope)[1])
        batch_page = (PREVIEW / "dressage/step-010/index.md").read_text()
        def outline_rows(content):
            return [line.split("\t", 1) for line in overview.search(content)[1].splitlines()]
        rows = outline_rows(page)
        self.assertEqual([body for _, body in rows], [body for _, body in outline_rows(batch_page)])
        marks = {mark.strip(): body.split("\t")[1].strip(" │├└─")
                 for mark, body in rows[1:] if mark.strip()}
        self.assertEqual(marks, {"★ A": "_run_round → _run_partition", "★ B": "_run_trials_with_queue"})
        self.assertIn('readingPositions="true"', page)
        self.assertIn(f'reading-scope-handoffs "{step}"', page)
        self.assertIn(f'scopeHandoffs="{step}"', page)

        local = scope.split("<!-- scope-trees:start -->", 1)[1].split("<!-- scope-trees:end -->", 1)[0]
        tree_a, tree_b = re.findall(r"(?ms)^```text\n(.*?)\n^```$", local)
        positions = lambda tree: re.findall(r"^\[([\d.]+)\]", tree, re.M)
        self.assertEqual(positions(tree_a), [str(n) for n in range(1, 10)])
        self.assertEqual(positions(tree_b), ["10", "11", "12", "12.1", "13"])
        self.assertLess(tree_b.index("self._init_agent_environment()"), tree_b.index("return trial"))
        self.assertLess(tree_b.index("return trial"), tree_b.index("self._setup_hooks(trial)"))
        self.assertEqual(local.count("\n- **"), 6)

    def test_harbor_environment_scope_separates_preparation_and_cleanup(self):
        step = "dressage/topics/02-harbor-integration/steps/step-013-harbor-kubernetes-environment"
        scope = (ROOT / "00-repo-reading/repositories" / step / "01-scope.md").read_text()
        page = (PREVIEW / "dressage/step-013/index.md").read_text()
        template = (PREVIEW / "dressage/step-010/index.md").read_text()
        overview = re.compile(r"(?ms)^#{3,4} 3\.1 .*?^```text\n(.*?)\n^```$")
        self.assertEqual(overview.search(scope)[1], overview.search(page)[1])
        def rows(text):
            return [line.split("\t", 1) for line in overview.search(text)[1].splitlines()]
        self.assertEqual([body for _, body in rows(page)], [body for _, body in rows(template)])
        self.assertEqual([body.split("\t")[1].strip(" │├└─") for mark, body in rows(page)
                          if mark.strip() == "★"], ["_prepare", "… → Environment.start"])
        self.assertIn(f'scopeHandoffs="{step}"', page)
        excerpt = scope.split("<!-- scope-trees:start -->")[1].split("<!-- scope-trees:end -->")[0]
        origin, preparation, interfaces = re.findall(r"(?ms)^```text\n(.*?)\n^```$", excerpt)
        self.assertIn("self.agent_environment = EnvironmentFactory.", origin)
        main_rows = [line.split("\t") for line in preparation.splitlines()[1:] if line]
        self.assertEqual([row[0].strip() for row in main_rows if row[0].strip()],
                         ["启动环境", "检查就绪", "上传技能", "交给 Agent"])
        self.assertEqual(re.findall(r"\[([\d.AB]+)\]", "\n".join(row[1] for row in main_rows)),
                         ["2", "2.1", "3", "3A.0", "3A", "3B.0", "3B"])
        self.assertIn("self.agent_environment.upload_dir(...)", preparation)
        self.assertNotIn("self.agent_environment.stop(", preparation)
        self.assertIn("SingleStepTrial._run", interfaces)
        self.assertIn("self.agent_environment.stop(delete=...)", interfaces)

    def test_dressage_step_picker_marks_the_harbor_boundary(self):
        hugo = shutil.which("hugo")
        if not hugo:
            self.skipTest("Hugo required to render the step picker")
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run([hugo, "-D", "--quiet", "--destination", directory], cwd=ROOT, check=True)
            project = Path(directory) / "projects/dressage"
            labels = {"009": "原生黑盒 rollout", "010": "Harbor 接入"}
            available = {page.parent.name for page in project.glob("step-*/index.html")}
            for number, label in labels.items():
                with self.subTest(step=number):
                    page = (project / f"step-{number}/index.html").read_text()
                    picker = re.search(r'<details class="reading-step-picker"[^>]*>(.*?)</details>', page, re.S)[1]
                    self.assertIn(f">{label} · {number}</summary>", picker)
                    self.assertEqual(picker.count('aria-current="page"'), 1)
                    self.assertIn(f'step-{number}/" aria-current="page"', picker)
                    groups = dict(re.findall(r"<h2>(.*?)</h2>(.*?)</section>", picker, re.S))
                    self.assertEqual(list(groups), list(labels.values()))
                    for step, group in labels.items():
                        self.assertIn(f"step-{step}/", groups[group])
                    links = re.findall(r'href="[^"]*/(step-\d+)/"', picker)
                    self.assertCountEqual(links, available)

    def test_scope_depth_and_reading_order_keep_the_call_tree_visible(self):
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        if not chrome:
            self.skipTest("Chrome required for the desktop reader")
        with tempfile.TemporaryDirectory() as directory:
            page = Path(directory) / "reader.html"
            css = (ROOT / "assets/css/extended/source-reading.css").read_text()
            script = (ROOT / "assets/js/source-reading-cards.js").read_text()
            page.write_text(f"<style>{css}</style>" + """
              <article><header class="post-header"></header><div class="post-content">
              <h2>Scope</h2><h4>3.2 请求入口</h4><p>HTTP</p><h4>3.3 函数主线</h4><p>生成</p><h4>3.4 阅读顺序</h4>
              <section class="step-context"><div class="scope-overview">
              <ol><li aria-current="step">harness.run</li></ol></div></section>
              <div data-call-tree data-source-tree data-card-aliases="collect_metrics=ClaudeCodeHarness.collect_metrics,agent_metrics=card-metrics-result"><pre>_generate  generate.py
├─ collect_metrics(...)    调用：296；harness/claude_code.py:111–120
└─ agent_metrics</pre>
              <div data-flow-columns><pre>_generate
├─ collect_metrics(...)    收集本轮统计
│  └─ agent_metrics        交回调用方</pre></div></div>
              <p data-reading-note>两次阅读定位到同一张函数卡。</p>
              <div data-reading-outline></div><table><thead><tr><th>入口</th><th>接到哪里</th></tr></thead>
              <tbody><tr><td><a href="#card-collect_metrics">收集统计</a></td><td>回到调用方</td></tr></tbody></table>
              <h2>函数卡</h2><details><summary id="card-baseadapter-_run_turn">入口</summary></details>
              <details><summary id="card-collect_metrics">ClaudeCodeHarness.collect_metrics</summary>
              <strong id="card-metrics-result" tabindex="-1">返回值</strong></details>
              </div></article>""" + f"<script>{script}</script>" + """
              <script>
                const context = document.querySelector('.step-context');
                const tree = document.querySelector('[data-call-tree]');
                const pane = document.querySelector('.step-card');
                if (!context.offsetWidth || !tree.offsetWidth || pane.offsetWidth) throw Error('Initial layout');
                const notes = tree.querySelectorAll('[data-flow-columns] .tree-explanation');
                if (notes.length !== 2 || notes[0].textContent !== '收集本轮统计' ||
                    Math.abs(notes[0].getBoundingClientRect().left - notes[1].getBoundingClientRect().left) > 1 ||
                    !notes[1].parentElement.querySelector('a[href="#card-metrics-result"]')) {
                  throw Error('Call-tree explanations must align beside the linked calls');
                }
                const depth = context.querySelector('select');
                depth.value = '3';
                depth.dispatchEvent(new Event('change'));
                for (const number of ['2','3']) {
                  if (!context.querySelector('[data-scope-section="' + number + '"]').offsetWidth) {
                    throw Error('Missing cumulative level ' + number);
                  }
                }
                const order = context.querySelector('li[aria-current="step"] > .scope-reading-order');
                order.addEventListener('toggle', () => {
                  if (!order.querySelector('[data-reading-note]').offsetWidth) throw Error('Missing reading note');
                  if (!pane.offsetWidth || !tree.offsetWidth || location.hash !== '#card-collect_metrics') {
                    throw Error('Reading order did not open the function card');
                  }
                  const call = tree.querySelector('.tree-row a[aria-current="true"]');
                  if (call?.textContent !== 'collect_metrics' ||
                      !call.closest('.tree-row').querySelector('small').title.includes('harness/claude_code.py:111–120')) {
                    throw Error('Call or source position missing from structured tree row');
                  }
                  const hint = order.querySelector('.outline-hint');
                  if (hint.open || !hint.textContent.includes('回到调用方')) throw Error('Hint missing or expanded');
                  hint.querySelector('summary').click();
                  if (!hint.open || !hint.querySelector('dl').offsetWidth) throw Error('Hint inaccessible');
                  tree.querySelector('a[href="#card-metrics-result"]').click();
                  if (document.activeElement.id !== 'card-metrics-result' ||
                      !document.activeElement.closest('details').open) throw Error('Result section inaccessible');
                  document.querySelector('.step-return').click();
                  if (pane.offsetWidth || depth.value !== '3') throw Error('Lost Scope position');
                  document.body.dataset.result = 'passed';
                }, {once: true});
                order.querySelector('summary').click();
              </script>""")
            result = subprocess.run([
                chrome, "--headless", "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage",
                f"--user-data-dir={directory}/profile", "--window-size=1440,900",
                "--virtual-time-budget=1000", "--dump-dom", page.as_uri(),
            ], capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr[-1000:])
            self.assertIn('<body data-result="passed">', result.stdout)

    def test_step_pages_have_only_the_two_public_sections(self):
        for project in ("dressage", "slime"):
            pages = list((PREVIEW / project).glob("step-*/index.md"))
            self.assertTrue(pages, project)
            for page in pages:
                with self.subTest(page=page):
                    source = page.read_text()
                    # Ignore headings that occur inside quoted source code.
                    prose = re.sub(r"(?ms)^[ \t]*`{3}[^\n]*\n.*?^[ \t]*`{3}[ \t]*$", "", source)
                    self.assertEqual(re.findall(r"^## (.+)$", prose, re.M), [
                        "阅读范围（Scope）", "短期记忆（Short-term memory）",
                    ])
                    self.assertEqual(source.count("<details>"), source.count("</details>"))
                    for private_marker in ("我的直接表述", "我的理解（原话）", "最近认识更新",
                                           "03-long-term-memory", "04-flow.md", "/home/hongshi/"):
                        self.assertNotIn(private_marker, source)

    def test_local_preview_and_historical_exceptions(self):
        for page in [*PREVIEW.glob("slime/**/*.md"), *PREVIEW.glob("dressage/**/*.md")]:
            with self.subTest(page=page):
                self.assertNotIn("draft: true", page.read_text().split("---", 2)[1].splitlines())
        self.assertFalse((PREVIEW / "dressage/step-017").exists())
        overview = (PREVIEW / "slime/step-000/index.md").read_text()
        self.assertNotIn("<summary>", overview)
        self.assertNotIn("<code>Semaphore.release</code>", (PREVIEW / "slime/step-010/index.md").read_text())

    def test_step_four_tree_and_scope_link_to_the_same_cards(self):
        page = (PREVIEW / "slime/step-004/index.md").read_text()
        scope, memory = page.split("## 短期记忆", 1)
        flow = re.search(r'flow="([^"]+)"', scope).group(1)
        task = (ROOT / "00-repo-reading/repositories" / flow / "05-task-flow.md").read_text()
        tree = task.split("```text\n", 1)[1].split("```", 1)[0]
        aliases = dict(item.split("=") for item in re.search(r'aliases="([^"]+)"', scope).group(1).split(","))
        cards = {title: anchor for anchor, title in re.findall(
            r'<summary id="([^"]+)"><code>([^<]+)</code></summary>', memory)}
        for call in ("BaseAdapter.finish_session", "self.shutdown_session", "self.store.pop",
                     "self.manager.get_trajectory", "s.response", "samples"):
            with self.subTest(call=call):
                self.assertIn(call, tree)
                name = aliases.get(call, call)
                anchor = cards.get(name, name)
                self.assertIn(f'id="{anchor}"', memory)
                self.assertIn(f'](#{anchor})', scope)


if __name__ == "__main__":
    unittest.main()
