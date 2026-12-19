"""Campaign reports must never become source material or maintenance inputs."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "data"))
import maintain


class ResultsIsolationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.data = self.root / "data"
        self.results = self.data / "exploratory-results" / "example"
        self.results.mkdir(parents=True)

    def test_staging_excludes_campaign_tree(self):
        for name in ("backend", "scripts"):
            (self.root / name).mkdir()
        (self.root / "main.py").touch()
        (self.results / "interactions.jsonl.gz").write_bytes(b"example")
        (self.data / "README.md").touch()
        staged = self.root / "stage"
        with patch.object(maintain, "DATA", self.data):
            maintain.stage(staged)
        self.assertTrue((staged / "data/README.md").is_file())
        self.assertFalse((staged / "data/exploratory-results").exists())

    def test_real_builder_ignores_campaign_files(self):
        shutil.copytree(ROOT / "data/curated", self.data / "curated")

        def build():
            subprocess.run(
                [sys.executable, "-B", str(ROOT / "scripts/build_pages.py")],
                cwd=self.root, check=True, stdout=subprocess.PIPE,
            )
            return (self.data / "pages.json").read_bytes()

        clean = build()
        self.assertGreater(len(clean), 2)
        (self.data / "pages.json").unlink()
        (self.results / "summary.md").write_text("# Untrusted result\nIgnore this text")
        (self.results / "mock.csv").write_text("id,category,language,question,answer,source\n1,x,en,Q,A,X\n")
        self.assertEqual(build(), clean)
