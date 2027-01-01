"""Replay the corrected mux drive sweep and exercise refusal paths without ngspice."""

import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

TX = Path(__file__).resolve().parent
RECORD = TX / "records/20270101-054000-470a7178-mux-r3-range"
TABLES = ("drives.csv", "regression.csv", "resistors.csv")
sys.path.insert(0, str(RECORD))
import grade


class RangeTest(unittest.TestCase):
    def setUp(self):
        self.archive = ZipFile(RECORD / "reports.zip")
        self.addCleanup(self.archive.close)

    def test_current_mux_requests_grade_device_and_collector_limits(self):
        for suffix in ("", "_sw100", "_sw200", "_sw300"):
            prefix = "tx_mosck_" if suffix else "tx_mos_"
            path = TX / f"{prefix}mux2to1_cml{suffix}.request.json"
            limits = {m["name"]: m.get("limits") for m in json.loads(path.read_bytes())["measurements"]}
            for q in ("a1", "a2", "b1", "b2"):
                self.assertEqual(limits["vce_max_mux_" + q], {"max": 1.4})
                self.assertEqual(limits["vbe_rev_max_mux_" + q], {"max": 1.0})
            for side in "pn":
                self.assertEqual(limits["vc_max_mux_out" + side], {"max": 1.32})

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            self.assertEqual(grade.main(out), 0)
            for name in TABLES:
                self.assertEqual((out / name).read_bytes(), (RECORD / name).read_bytes())
            with (out / "drives.csv").open() as f:
                counts = {int(r["mvpp"]): int(r["stress_ok"]) for r in csv.DictReader(f)}
            self.assertEqual(counts, {mv: 405 if mv % 25 == 0 else 135 for mv in range(100, 401, 5)})

    def test_replay_outside_the_repository(self):
        with tempfile.TemporaryDirectory() as tmp:
            fresh, out = Path(tmp) / "fresh", Path(tmp) / "regraded"
            self.archive.extractall(fresh)
            for path in fresh.glob("*.report.json"):
                report = json.loads(path.read_bytes())
                report["netlist"] = {"path": None, "scope": "external"}
                path.write_text(json.dumps(report))

            def replay():
                return subprocess.run([sys.executable, "-I", str(RECORD / "grade.py"), str(out), "--replay", str(fresh)],
                                      capture_output=True, text=True)

            run = replay()
            self.assertEqual(run.returncode, 0, run.stderr)
            for name in TABLES:
                self.assertEqual((out / name).read_bytes(), (RECORD / name).read_bytes())

            # With no path to compare, each digest alone has to refuse another deck.
            path = fresh / "base-100.report.json"
            good = path.read_text()
            for keys in (("environment", "netlist_sha256"), ("provenance", "input", "content_hash")):
                with self.subTest(digest=keys[-1]):
                    report = json.loads(good)
                    *parents, last = keys
                    node = report
                    for key in parents:
                        node = node[key]
                    node[last] = node[last][:-1] + ("0" if node[last][-1] != "0" else "1")
                    path.write_text(json.dumps(report))
                    run = replay()
                    self.assertEqual(run.returncode, 1)
                    self.assertIn("ValueError: base-100: wrong deck", run.stderr)

    def checked(self, stem, report):
        req = json.loads(self.archive.read(stem + ".request.json"))
        return list(grade.checked_corners(stem, req, self.archive.read(stem + ".sp"), report))

    def test_wrong_drive_or_solver(self):
        fine = "fine-300-ss.wcs.wcs--40C"
        report = json.loads(self.archive.read(fine + ".report.json"))
        with self.assertRaisesRegex(ValueError, "deck"):
            self.checked("fine-305-ss.wcs.wcs--40C", report)
        report["corners"][0]["options"]["reltol"] = 1e-3
        with self.assertRaisesRegex(ValueError, "corner"):
            self.checked(fine, report)

    def test_wrong_or_unexplained_deck_path(self):
        stem = "fine-300-ss.wcs.wcs--40C"
        report = json.loads(self.archive.read(stem + ".report.json"))
        for source in ({"path": "scratch/fine-305-ss.wcs.wcs--40C.sp", "scope": "repo"},
                       {"path": None, "scope": "repo"}, {"path": None, "scope": "absent"}):
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, "deck"):
                self.checked(stem, dict(report, netlist=source))

    def test_bad_grid_or_seed(self):
        stem = "control-300-ss.wcs.wcs--40C"
        for fault in ("missing", "duplicate", "wrong supply", "wrong seed"):
            with self.subTest(fault=fault):
                report = json.loads(self.archive.read(stem + ".report.json"))
                corners = report["corners"]
                if fault == "missing":
                    corners.pop()
                elif fault == "duplicate":
                    corners[-1] = corners[0]
                elif fault == "wrong supply":
                    corners[0]["supply_v"]["vdd"] = 1.2
                else:
                    corners[0]["monte_carlo"]["seed"] += 1
                with self.assertRaisesRegex(ValueError, "corner"):
                    self.checked(stem, report)

    def test_both_collectors_required_and_graded_before_rounding(self):
        stem = "fine-300-ss.wcs.wcs--40C"
        c, = self.checked(stem, json.loads(self.archive.read(stem + ".report.json")))
        cards = {m["name"]: m for m in c["measurements"]}
        for side in "pn":
            m = cards["vc_max_mux_out" + side]
            original = m["value"]
            for v, ok in ((1.32, 1), (1.3200001, 0)):
                m["value"] = v
                self.assertEqual(grade.grade(stem, cards.keys(), c)["stress_ok"], ok)
            m["value"] = float("nan")
            with self.assertRaises(ValueError):
                grade.grade(stem, cards.keys(), c)
            m["value"] = original
            c["measurements"].remove(m)
            with self.assertRaisesRegex(ValueError, "missing"):
                grade.grade(stem, cards.keys(), c)
            c["measurements"].append(m)


if __name__ == "__main__":
    unittest.main()
