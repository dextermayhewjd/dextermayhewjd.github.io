"""Exercise the white-box upgrade workflow in an independent Git repository."""
import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = (Path(__file__).resolve().parents[1] / ".agents/skills/dependency-upgrade-review"
          / "scripts/review_workspace.py")


class UpgradeWorkspaceTest(unittest.TestCase):
    def test_pinned_source_and_preservation_of_existing_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp) / "caller"
            root = Path(temp) / "review"
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            sample = repo / "caller.py"
            sample.write_text("from example_sdk import sync\n")
            subprocess.run(["git", "-C", str(repo), "add", "caller.py"], check=True)
            subprocess.run(["git", "-C", str(repo), "-c", "user.name=Test", "-c",
                            "user.email=test@example.invalid", "-c", "commit.gpgsign=false",
                            "commit", "-qm", "baseline"], check=True)
            sample.write_text("# uncommitted working tree version\n")

            def cli(*args, check=True):
                return subprocess.run([sys.executable, str(SCRIPT), *args, "--root", str(root)],
                                      capture_output=True, text=True, check=check)

            init = ("init", "--repo", str(repo), "--old", "1", "--new", "2", "--match", "example_sdk")
            cli(*init)
            self.assertFalse(root.exists())
            cli(*init, "--write")
            self.assertEqual({p.name for p in root.iterdir() if p.is_dir()},
                             {"usage", "investigations", "prs", "tools", "archive"})
            self.assertIn("from example_sdk import sync", (root / "usage/candidates.md").read_text())
            usage = ("add", "usage", "--repo", str(repo), "--id", "U01", "--title", "同步",
                     "--site", "caller.py:1")
            cli(*usage, "--write")
            page = root / "usage/U01/README.md"
            self.assertIn("from example_sdk import sync", page.read_text())
            page.write_text(page.read_text() + "\n人工核实后的结论\n")
            evidence = page.read_bytes()
            self.assertNotEqual(cli(*usage, "--write", check=False).returncode, 0)
            self.assertEqual(page.read_bytes(), evidence)

            investigation = ("add", "investigation", "--id", "01", "--title", "同步后可读")
            self.assertNotEqual(cli(*investigation, "--related", "U99", "--write",
                                    check=False).returncode, 0)
            self.assertFalse((root / "investigations/01").exists())
            cli(*investigation, "--related", "U01", "--write")
            cli("add", "pr", "--id", "PR-001", "--related", "01", "--title", "修复交付", "--write")
            self.assertIn("../../investigations/01/README.md", (root / "prs/PR-001/README.md").read_text())
            self.assertIn("../../usage/U01/README.md", (root / "investigations/01/README.md").read_text())

            archive = ("archive", "--source", str(page), "--label", "baseline", "--origin", "U01",
                       "--reason", "保留审核前的材料", "--write")
            cli(*archive)
            snapshot = root / "archive/baseline"
            self.assertEqual((snapshot / "original/README.md").read_bytes(), evidence)
            self.assertIn(hashlib.sha256(evidence).hexdigest(), (snapshot / "README.md").read_text())
            page.write_text("后续判断\n")
            self.assertNotEqual(cli(*archive, check=False).returncode, 0)
            self.assertEqual((snapshot / "original/README.md").read_bytes(), evidence)
