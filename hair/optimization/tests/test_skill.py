"""Exercise the copied package in isolation, through its documented CLI."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote, urlsplit


SOURCE = Path(__file__).resolve().parents[1] / "optimize-sculpted-hair"
HEADER = "row,y,x,left,right\n"


def linked_files(doc, root):
    for url in re.findall(r"\[[^\]]*]\(([^)]+)\)", doc.read_text(encoding="utf-8")):
        parts = urlsplit(url.strip("<>"))
        if parts.scheme == "https":
            continue
        target = (doc.parent / unquote(parts.path)).resolve()
        if not target.is_relative_to(root) or not target.is_file():
            raise AssertionError(f"Unusable packaged reference from {doc.name} to {url}")
        yield target


class InstalledSkill(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.tmp = Path(tmp.name).resolve()
        cls.root = shutil.copytree(SOURCE, cls.tmp / SOURCE.name)

    def invoke(self, text):
        trace = self.tmp / "trace.csv"
        trace.write_text(text, encoding="utf-8-sig")
        return subprocess.run(
            [sys.executable, "-I", "scripts/trace_seam.py", str(trace)],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8",
            env={**os.environ, "PYTHONUTF8": "1"}, timeout=10,
        )

    def analyze(self, rows, header=HEADER):
        result = self.invoke(header + rows)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_all_packaged_resources_reachable(self):
        pending = [self.root / "SKILL.md"]
        visited = set()
        while pending:
            path = pending.pop()
            if path in visited:
                continue
            visited.add(path)
            if path.suffix == ".md":
                pending.extend(linked_files(path, self.root))
        expected = {p for p in self.root.rglob("*") if p.suffix in {".md", ".py"}}
        self.assertEqual(visited, expected)

    def test_documented_example(self):
        doc = (self.root / "references/seams.md").read_text(encoding="utf-8")
        csv = doc.split("```csv\n", 1)[1].split("```", 1)[0]
        result = self.invoke(csv)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual((data["empty"], data["ambiguous"], data["skipped_ranges"]),
                         ([3], [4], [[5, 5]]))
        self.assertEqual([r["rows"] for r in data["runs"]], [[0, 2], [6, 6]])
        first = data["runs"][0]
        self.assertEqual((first["max_chord_offset"], first["peak_row"]), (1, 1))
        self.assertEqual(first["changes"][0]["rows"], [1, 2])

    def test_piece_changes_on_straight_line(self):
        data = self.analyze("4,0,-2,A,B\n5,1,0,A,B\n6,2,2,C,B\n7,3,4,C,D")
        run, = data["runs"]
        self.assertEqual(run["max_chord_offset"], 0)
        self.assertIsNone(run["peak_row"])
        self.assertEqual([c["rows"] for c in run["changes"]], [[5, 6], [6, 7]])

    def test_reverse_scan_with_bend(self):
        run, = self.analyze("1,5,0,B,A\n2,4,1,B,A\n3,3,0,B,A")["runs"]
        self.assertEqual(run["peak_row"], 2)
        self.assertEqual(run["max_chord_offset"], 1)

    def test_slanted_chord_perpendicular_distance(self):
        run, = self.analyze("1,0,0,B,A\n2,1,1,B,A\n3,4,3,B,A")["runs"]
        self.assertAlmostEqual(run["max_chord_offset"], 0.2)

    def test_only_empty_stations(self):
        data = self.analyze("0,0,,,\n1,1,,,")
        self.assertEqual(data["runs"], [])
        self.assertEqual(data["empty"], [0, 1])

    def test_never_bridge_missing_or_ambiguous_points(self):
        data = self.analyze(
            "0,0,2,A,B\n1,1,3,A,B\n1,1,5,A,B\n2,2,4,D,C\n3,3,,,\n6,6,5,A,D\n7,7,6,A,D"
        )
        self.assertEqual(data["ambiguous"], [1])
        self.assertEqual(data["skipped_ranges"], [[4, 5]])
        self.assertEqual([r["rows"] for r in data["runs"]], [[0, 0], [2, 2], [6, 7]])

    def test_optional_height_and_ids(self):
        header = "row,y,x,left,right,left_height,right_height\n"
        run, = self.analyze("0,0,0,甲,乙,7,8\n1,1,-1,甲,丙,1,3", header)["runs"]
        self.assertEqual(run["changes"][0]["after"], ["甲", "丙"])

    def test_invalid_input_is_rejected(self):
        cases = {
            "x not finite": "1,0,nan,A,B",
            "y not finite": "1,inf,2,A,B",
            "row decreases": "3,0,1,A,B\n2,1,1,A,B",
            "row revisited": "1,0,1,A,B\n2,1,1,A,B\n1,0,3,A,C",
            "zero step": "1,0,1,A,B\n2,0,3,B,C",
            "scan turns back": "0,1,1,A,B\n1,3,3,A,B\n2,2,2,A,B",
            "same side": "1,1,1,A,A",
            "one side": "1,2,1,A,",
            "empty mixed with hit": "1,1,,,\n1,1,1,A,B",
            "no rows": "",
            "inconsistent y": "1,2,0,A,B\n1,3,0,A,B",
            "truncated": "1,1",
            "extra value": "1,1,3,A,B,C",
            "unterminated quote": '1,0,1,A,"B',
        }
        for name, rows in cases.items():
            with self.subTest(case=name):
                result = self.invoke(HEADER + rows)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertNotIn("Traceback", result.stderr)

    def test_invalid_header_is_rejected(self):
        for header in ["row,y,x,left", "row,y,x,left,right,left"]:
            with self.subTest(header=header):
                self.assertEqual(self.invoke(header + "\n0,0,0,A,B,A\n").returncode, 2)


if __name__ == "__main__":
    unittest.main()
