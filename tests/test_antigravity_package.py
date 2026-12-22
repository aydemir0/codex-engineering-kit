"""Behavior contract for the standalone Antigravity package."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BUILDER = ROOT / "scripts" / "package_antigravity.py"
PASSING = "import unittest\n\nclass T(unittest.TestCase):\n    def test_t(self):\n        self.assertEqual(1, 1)\n"


def build(output: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(BUILDER), "--output", str(output)],
        cwd=output.parent, capture_output=True, text=True, timeout=60,
    )


class AntigravityPackageTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.package = self.base / "cek-workflows"
        result = build(self.package)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.scripts = self.package / "skills" / "cek-verify" / "scripts"

    def verify(self, test_source: str | None) -> tuple[int, dict]:
        project = self.base / "project"
        project.mkdir()
        if test_source is not None:
            (project / "test_sample.py").write_text(test_source, encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-B", str(self.scripts / "verify.py"),
             "--project", str(project), "--json", "--require-complete"],
            cwd=self.base, capture_output=True, text=True, timeout=60,
        )
        self.assertTrue(result.stdout, result.stderr)
        return result.returncode, json.loads(result.stdout)

    def test_packaged_verifier_matches_repository_source(self) -> None:
        for source in (ROOT / "verification").glob("*.py"):
            packaged = self.scripts / "verification" / source.name
            self.assertEqual(packaged.read_bytes(), source.read_bytes(), source.name)
        for packaged in (self.scripts / "runtime").glob("*.py"):
            self.assertEqual(packaged.read_bytes(), (ROOT / "runtime" / packaged.name).read_bytes())

    def test_passing_project_exits_zero(self) -> None:
        code, report = self.verify(PASSING)
        self.assertEqual((code, report["status"]), (0, "passed"))

    def test_failing_project_exits_one(self) -> None:
        code, report = self.verify(PASSING.replace("1, 1", "1, 2"))
        self.assertEqual((code, report["status"]), (1, "failed"))

    def test_project_without_tests_is_not_green(self) -> None:
        code, report = self.verify(None)
        self.assertEqual((code, report["status"]), (2, "partial"))

    def test_existing_output_is_preserved(self) -> None:
        marker = self.package / "user-file.txt"
        marker.write_text("keep", encoding="utf-8")
        self.assertEqual(build(self.package).returncode, 1)
        self.assertEqual(marker.read_text(encoding="utf-8"), "keep")

    def test_reviewer_stays_read_only(self) -> None:
        text = (self.package / "agents" / "cek-reviewer.md").read_text(encoding="utf-8")
        frontmatter = text.split("---")[1]
        self.assertIn('commandExecutionPolicy: "off"', frontmatter)
        self.assertIn("inheritMcp: false", frontmatter)
        self.assertEqual([line.strip() for line in frontmatter.splitlines() if line.startswith("  - ")], ["- read_file"])


if __name__ == "__main__":
    unittest.main()
