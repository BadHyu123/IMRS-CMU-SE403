"""Kiểm thử kho tài liệu: script mô phỏng chạy được, ADR đủ mục, liên kết tương đối không gãy.
Chạy: python -m unittest discover -s tests -v
"""
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ["LAB4/scripts/simulate_rag_verifier.py", "LAB5/scripts/simulate_dynamic_batching.py",
           "LAB6/scripts/simulate_execution_governor.py", "LAB7/scripts/simulate_ks_drift.py"]


class TestScripts(unittest.TestCase):
    def test_scripts_self_check(self):
        env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
        for s in SCRIPTS:
            with self.subTest(script=s):
                r = subprocess.run([sys.executable, str(ROOT / s)], capture_output=True, text=True,
                                   encoding="utf-8", env=env, timeout=120)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn("self-check OK", r.stdout)


class TestDocs(unittest.TestCase):
    def test_adr_sections(self):
        adrs = sorted((ROOT / "adr").glob("*.md"))
        self.assertGreaterEqual(len(adrs), 4)
        for f in adrs:
            text = f.read_text(encoding="utf-8")
            for h in ("Context", "Decision", "Alternatives", "Consequences"):
                self.assertRegex(text, rf"(?m)^## {h}", f"{f.name} thiếu mục {h}")

    def test_relative_links_exist(self):
        md_files = [p for p in ROOT.rglob("*.md") if "SUBMISSION" not in p.parts and ".git" not in p.parts]
        for f in md_files:
            for target in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", f.read_text(encoding="utf-8")):
                if target.startswith(("http://", "https://", "mailto:")):
                    continue
                with self.subTest(file=str(f.relative_to(ROOT)), link=target):
                    self.assertTrue((f.parent / unquote(target)).exists())

    def test_every_puml_rendered(self):
        for p in ROOT.glob("LAB*/diagrams/*.puml"):
            with self.subTest(diagram=str(p.relative_to(ROOT))):
                self.assertTrue(p.with_suffix(".png").exists())
                self.assertTrue(p.with_suffix(".svg").exists())


if __name__ == "__main__":
    unittest.main()
