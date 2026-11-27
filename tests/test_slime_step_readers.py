"""Build the draft site and exercise each rollout reader in a desktop browser."""
from functools import partial
import html
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from threading import Thread
import unittest

ROOT = Path(__file__).resolve().parents[1]
MEMORIES = ROOT / "00-repo-reading/repositories/slime/topics"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class SlimeStepReaderTests(unittest.TestCase):
    def test_rendered_task_flows(self):
        hugo = shutil.which("hugo")
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        if not hugo or not chrome:
            self.skipTest("Hugo Extended and Chrome are needed for the rendered reader")
        script = (ROOT / "tests/fixtures/source-reading-flow.js").read_text()
        # Insert the check only into the temporary built pages, after the real deferred reader runs.
        probe = """<script>
          window.addEventListener('load', async () => {
            const out = document.createElement('pre');
            out.id = 'reader-test-result';
            document.body.append(out);
            try { out.textContent = JSON.stringify(await verifySourceReadingFlow()); }
            catch (error) { out.textContent = JSON.stringify({error: error.message}); }
          });
        </script>"""
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "site"
            subprocess.run([hugo, "-D", "--destination", str(dest), "--quiet"], cwd=ROOT, check=True)
            server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=dest))
            self.addCleanup(server.server_close)
            Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.shutdown)
            for number in range(5, 18):
                with self.subTest(step=number):
                    route = f"/projects/source-reading/slime/step-{number:03}/"
                    page = dest / route.strip("/") / "index.html"
                    page.write_text(page.read_text().replace("</body>", f"<script>{script}</script>{probe}</body>"))
                    result = subprocess.run([
                        chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage",
                        "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
                        f"--user-data-dir={tmp}/profile", "--window-size=1440,900", "--virtual-time-budget=2500",
                        "--dump-dom", f"http://127.0.0.1:{server.server_port}{route}",
                    ], check=True, capture_output=True, text=True, timeout=35)
                    match = re.search(r'<pre id="reader-test-result">([^<]+)</pre>', result.stdout)
                    self.assertIsNotNone(match, "Browser did not finish the reader check")
                    report = json.loads(html.unescape(match[1]))
                    self.assertNotIn("error", report, report)
                    memory, = MEMORIES.glob(f"*/steps/step-{number:03}-*/02-short-term-memory")
                    functions = {note.stem for note in (memory / "functions").rglob("*.md")
                                 if note.read_text().strip()}
                    classes = {note.stem for note in (memory / "classes").rglob("*.md")
                               if note.read_text().strip()}
                    self.assertTrue(functions, route)
                    # A section of a function card is valid if the visible label actually names the function.
                    linked = {(link["label"].removesuffix(".remote").split(".")[-1], link["card"])
                              for link in report["links"]}
                    required = {(name.split(".")[-1], name) for name in functions}
                    self.assertLessEqual(required, linked, "A recorded function cannot be opened from its flow")
                    allowed = {name.split(".")[-1] for name in functions | classes}
                    for call in report["calls"]:
                        self.assertIn(call.removesuffix(".remote").split(".")[-1], allowed,
                                      f"Unrecorded function displayed on {route}")
                    # Even without parentheses, a helper mentioned only in Scope or a class
                    # example should not become a separate function in the reading flow.
                    context = (memory.parent / "01-scope.md").read_text()
                    for note in (memory / "classes").rglob("*.md"):
                        context += "\n" + note.read_text()
                    blocks = re.findall(r"(?ms)^```[^\n]*\n(.*?)\n```", context)
                    mentioned = re.findall(r"(?<![.\w])([A-Za-z_]\w*(?:\.\w+)*)\s*\(",
                                           "\n".join(blocks), flags=re.ASCII)
                    scope_only = {call for call in mentioned
                                  if call.removesuffix(".remote").split(".")[-1] not in allowed}
                    self.assertFalse(scope_only.intersection(report["terms"]), route)


if __name__ == "__main__":
    unittest.main()
