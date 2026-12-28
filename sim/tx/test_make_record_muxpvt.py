"""Renderer tests for sim/tx/make_record_muxpvt.py (issue #336).

    python3 -I sim/tx/test_make_record_muxpvt.py

Feeds synthetic klt corners (made-up numbers, no simulation) to the cycle
grading, then renders the committed 45-corner record into a scratch directory:
the record is append-only evidence, so its verdict has to follow from the two
reports, including when the candidate report is missing, covers another grid,
or was staged from another deck.
"""
import csv
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import make_record_muxpvt as mr  # noqa: E402

TX = pathlib.Path(__file__).resolve().parent
SAVED = TX / "records" / "20261227-162959-0ad7e272-mux-w6-pvt"
RENDERED = ("record.md", "comparison.csv")   # what the renderer writes


def corner(cid, high, low, extra=None):
    """A klt corner with 20 cycles that all reach `high` and `low` (V), plus optional cards."""
    meas = [{"name": f"sw400_max_{i:02}", "value": high, "status": "pass"} for i in range(20)]
    meas += [{"name": f"sw400_min_{i:02}", "value": low, "status": "pass"} for i in range(20)]
    for name, value in {"vc_max_mux_outp": 1.1, "vc_max_mux_outn": 1.09, "idd_avg": 4e-3,
                        "out_diff_max": 0.04, "out_diff_min": -0.035, **(extra or {})}.items():
        meas.append({"name": name, "value": value, "status": "pass"})
    return {"corner_id": cid, "process": cid.split("/")[0], "supply_v": {"vdd": 1.08}, "temperature_c": -40,
            "status": "pass", "measurements": meas, "diagnostics": []}


class GradeTest(unittest.TestCase):
    def test_margin_is_the_worst_polarity_minus_33mv(self):
        g = mr.grade(corner("p/1.080V/-40C", 0.040, -0.036))
        self.assertAlmostEqual(g["margin"], 0.003)
        self.assertEqual(g["cycles"], 20)
        self.assertAlmostEqual(g["out_pp"], 0.075)
        self.assertAlmostEqual(g["pwr"], 4e-3 * 1.08)

    def test_cycles_count_each_period(self):
        k = corner("p/1.080V/-40C", 0.040, -0.036)
        k["measurements"][3]["value"] = 0.030          # one period misses +33 mV
        k["measurements"][25]["value"] = -0.031        # another misses -33 mV
        g = mr.grade(k)
        self.assertEqual(g["cycles"], 18)
        self.assertAlmostEqual(g["margin"], -0.003)

    def test_missing_cycle_values_give_no_margin(self):
        k = corner("p/1.080V/-40C", 0.040, -0.036)
        k["measurements"][0]["value"] = None
        g = mr.grade(k)
        self.assertIsNone(g["margin"])
        self.assertIsNone(g["cycles"])
        self.assertIsNone(g["vbe_rev_max"])            # the synthetic corner carries no reverse-Vbe cards


class RecordTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.record = pathlib.Path(scratch.name) / SAVED.name
        shutil.copytree(SAVED, self.record, ignore=shutil.ignore_patterns(*RENDERED))

    def render(self):
        return subprocess.run([sys.executable, "-I", str(TX / "make_record_muxpvt.py"), str(self.record)],
                              capture_output=True, text=True)

    def read_report(self, tag):
        return json.loads((self.record / f"{tag}.report.json").read_text())

    def write_report(self, tag, report):
        (self.record / f"{tag}.report.json").write_text(json.dumps(report))

    def assert_saved_outputs(self):
        for name in RENDERED:
            self.assertEqual((SAVED / name).read_bytes(), (self.record / name).read_bytes(), name)

    def assert_refused(self, message):
        proc = self.render()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn(message, proc.stderr)
        for name in RENDERED:
            self.assertFalse((self.record / name).exists())

    def test_saved_record(self):
        proc = self.render()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assert_saved_outputs()
        text = (self.record / "record.md").read_text()
        self.assertIn("| control | 8 | 43 of 45 | 2 | 0 | 0.6529 (`fs_typ/1.080V/-40C`) | -31.3099 (`ss_wcs/1.080V/-40C`) |", text)
        self.assertIn("| w6 | 6 | 45 of 45 | 0 | 0 | 4.1707 (`ss_wcs/1.080V/-40C`) | 4.1707 (`ss_wcs/1.080V/-40C`) |", text)
        self.assertIn("0 candidate corners exceed the 1.32 V collector ceiling (control 0)", text)
        self.assertIn("0.5646 mW mean and 1.4291 mW largest additional loaded-bench power; output swing is never below the control's.", text)
        self.assertIn("fleet weakest high 37.8468 against archived 37.8468 mV, weakest low -37.1707 against archived -37.1707 mV (20/20 archived)", text)
        self.assertIn("| w6 | 6 | 45 of 45 | 0 | 0 |", text)
        self.assertIn("control fails `ss_wcs/1.080V/-40C`: 0/20 cycles, weakest high 1.9312 mV, weakest low -1.6901 mV, margin -31.3099 mV", text)
        self.assertIn("control fails `ss_wcs/1.080V/27C`: 0/20 cycles, weakest high 14.2997 mV, weakest low -13.0149 mV, margin -19.9851 mV", text)
        self.assertIn("The comparison supports adoption.", text)
        self.assertNotIn("NO REPORT", text)

    def test_missing_candidate_after_complete_render(self):
        proc = self.render()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue((self.record / "comparison.csv").exists())
        (self.record / "w6.report.json").unlink()
        proc = self.render()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        text = (self.record / "record.md").read_text()
        self.assertIn("- w6: NO REPORT: ", text)
        self.assertIn("no `w6` attempt returned a report.", text)
        self.assertIn("## No paired comparison", text)
        self.assertNotIn("## What the comparison supports", text)
        self.assertFalse((self.record / "comparison.csv").exists())

    def test_report_order_does_not_change_pairing(self):
        rep = self.read_report("w6")
        rep["corners"].reverse()
        self.write_report("w6", rep)
        proc = self.render()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assert_saved_outputs()

    def test_missing_corner(self):
        rep = self.read_report("w6")
        rep["corners"].pop()
        self.write_report("w6", rep)
        self.assert_refused("sf_typ/1.320V/125C")

    def test_same_duplicate_in_both_reports(self):
        for tag in mr.TAGS:
            rep = self.read_report(tag)
            rep["corners"][-1] = rep["corners"][-2]
            self.write_report(tag, rep)
        self.assert_refused("duplicate corner")

    def test_unrequested_corner_with_valid_label(self):
        rep = self.read_report("control")
        rep["corners"][-1]["temperature_c"] = 150
        self.write_report("control", rep)
        self.assert_refused("unexpected corner")

    def test_mislabeled_corner(self):
        rep = self.read_report("control")
        rep["corners"][0]["corner_id"] = rep["corners"][1]["corner_id"]
        self.write_report("control", rep)
        self.assert_refused("corner_id")

    def test_report_must_match_staged_deck(self):
        shutil.copy(self.record / "control.report.json", self.record / "w6.report.json")
        self.assert_refused("staged deck hash")

    def test_swapped_deck_and_report(self):
        for ext in ("sp", "report.json"):
            shutil.copy(self.record / f"w6.{ext}", self.record / f"control.{ext}")
        self.assert_refused("batch/control.sp")

    def test_foreign_request(self):
        shutil.copy(self.record / "control.request.json", self.record / "w6.request.json")
        self.assert_refused("batch/w6.request.json")

    def test_unavailable_cold_tail_diagnostic(self):
        rep = self.read_report("w6")
        cold = next(c for c in rep["corners"] if c["corner_id"] == mr.COLD)
        card = next(m for m in cold["measurements"] if m["name"] == "sw400_b_tail_avg")
        card.update(status="error", value=None)
        self.write_report("w6", rep)
        proc = self.render()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        text = (self.record / "record.md").read_text()
        self.assertIn("candidate n/a uA", text)
        self.assertIn("The comparison supports adoption.", text)

    def test_incomplete_measurements_withhold_decision(self):
        # Each defect alone must withhold the decision, including a numeric value with error status.
        for tag, name, status, value, column in (
            ("control", "sw400_max_19", "error", None, "margin_mV"),
            ("w6", "vc_max_mux_outp", "error", None, "vc_max_mV"),
            ("control", "vce_max_mux_a2", "error", 1.0, "vce_max_mV"),
            ("w6", "vbe_rev_max_mux_b1", "pass", float("nan"), "vbe_rev_max_mV"),
            ("w6", "idd_avg", "error", None, "pwr_mW"),
            ("control", "out_diff_min", "absent", None, "out_mVpp"),
        ):
            with self.subTest(tag=tag, name=name):
                path = self.record / f"{tag}.report.json"
                rep = json.loads((SAVED / path.name).read_text())
                corner = rep["corners"][0]
                cards = corner["measurements"]
                card = next(m for m in cards if m["name"] == name)
                if status == "absent":
                    cards.remove(card)
                else:
                    card.update(status=status, value=value)
                self.write_report(tag, rep)
                proc = self.render()
                shutil.copy(SAVED / path.name, path)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                text = (self.record / "record.md").read_text()
                self.assertIn("INCOMPLETE", text)
                self.assertIn(f"{tag} `{corner['corner_id']}`", text)
                self.assertIn(f"`{name}`", text)
                self.assertNotIn("comparison supports adoption", text)
                self.assertNotIn("no collector, reverse-Vbe or Vce limit exceeded", text)
                with (self.record / "comparison.csv").open() as f:
                    rows = list(csv.DictReader(f))
                self.assertEqual(len(rows), 90)
                row = next(r for r in rows if r["cell"] == tag and r["corner"] == corner["corner_id"])
                self.assertEqual(row[column], "")


if __name__ == "__main__":
    unittest.main()
