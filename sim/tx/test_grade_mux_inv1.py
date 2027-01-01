"""Replay the #520 mux qualification and exercise its rejection paths without a simulator."""

import csv
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

RECORD = Path(__file__).resolve().parent / "records/20261231-074500-30b4148a-mux-inv1"
SINE = "grid/cand-s.report.json"
FINE = "r3/r3-fine.report.json"


class ReplayTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.out = Path(scratch.name)
        shutil.copyfile(RECORD / "grade.py", self.out / "grade.py")
        self.archive = ZipFile(RECORD / "reports.zip")
        self.addCleanup(self.archive.close)
        (self.out / "reports.zip").symlink_to(RECORD / "reports.zip")

    def replay(self, replacements=None):
        args = [sys.executable, "-I", str(self.out / "grade.py")]
        if replacements:
            path = self.out / "replay.zip"
            with ZipFile(path, "w") as replay:
                for name, data in replacements.items():
                    replay.writestr(name, data)
                for name in self.archive.namelist():
                    if (name.startswith(("grid/", "r3/")) and name.endswith(".report.json")
                            and name not in replacements):
                        replay.writestr(name, self.archive.read(name))
            args.append(str(path))
        return subprocess.run(args, capture_output=True, text=True)

    def assert_rejected(self, name, report, message):
        result = self.replay({name: json.dumps(report)})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(message, result.stderr)
        for csv_name in ("switching.csv", "r3.csv"):
            self.assertFalse((self.out / csv_name).exists())

    def test_archived_outputs(self):
        result = self.replay()
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in ("switching.csv", "r3.csv"):
            self.assertEqual((self.out / name).read_bytes(), (RECORD / name).read_bytes())
        self.assertIn("candidate sine units=405 pass=405 open=0 worst=5.0709mV", result.stdout)

    def test_swapped_waveform(self):
        self.assert_rejected(SINE, json.loads(self.archive.read("grid/cand-t.report.json")),
                             "deck digest")

    def test_alternate_archive_cannot_relabel_decks(self):
        result = self.replay({SINE: self.archive.read("grid/cand-t.report.json"),
                              "grid/cand-s.sp": self.archive.read("grid/cand-t.sp")})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("grid/cand-s.sp", result.stderr)
        self.assertFalse((self.out / "switching.csv").exists())

    def test_duplicate_grid_corner(self):
        report = json.loads(self.archive.read(SINE))
        report["corners"][-1] = report["corners"][0]
        self.assert_rejected(SINE, report, "duplicate corner")

    def test_inconsistent_supply(self):
        report = json.loads(self.archive.read(SINE))
        report["corners"][0]["supply_v"]["vdd"] = 1.20
        self.assert_rejected(SINE, report, "corner")

    def test_missing_interior_process(self):
        report = json.loads(self.archive.read(FINE))
        report["corners"].pop()
        self.assert_rejected(FINE, report, "missing corner")

    def test_interior_solver_swap(self):
        report = json.loads(self.archive.read("r3/r3-base.report.json"))
        self.assert_rejected(FINE, report, "corner")

    def test_inconsistent_solver_options(self):
        report = json.loads(self.archive.read(FINE))
        report["corners"][0]["options"]["reltol"] = 1e-3
        self.assert_rejected(FINE, report, "corner")

    def test_collector_ceiling(self):
        report = json.loads(self.archive.read(SINE))
        # Both collectors exactly at the limit, then a sub-display-precision excess
        # on each polarity in turn. Each corner still passes all switching cycles.
        peaks = [(1.320, 1.320), (1.3200001, 1.319), (1.319, 1.3200001)]
        for corner, (outp, outn) in zip(report["corners"], peaks):
            values = {m["name"]: m for m in corner["measurements"]}
            values["vc_max_mux_outp"]["value"] = outp
            values["vc_max_mux_outn"]["value"] = outn
        interior = json.loads(self.archive.read(FINE))
        reading = next(m for m in interior["corners"][0]["measurements"] if m["name"] == "vc_mn_c300")
        reading["value"] = 1.3200001
        result = self.replay({SINE: json.dumps(report), FINE: json.dumps(interior)})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("candidate sine units=405 pass=403 open=0", result.stdout)
        self.assertIn("candidate r3 samples=14 over=1", result.stdout)
        with (self.out / "switching.csv").open() as table:
            rows = [r for r in csv.DictReader(table) if (r["cell"], r["waveform"]) == ("candidate", "sine")]
        self.assertEqual([(r["cycles_ok"], r["status"]) for r in rows[:3]],
                         [("20", "pass"), ("20", "miss"), ("20", "miss")])


if __name__ == "__main__":
    unittest.main()
