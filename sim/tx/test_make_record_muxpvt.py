"""Renderer tests for sim/tx/make_record_muxpvt.py (issue #336).

    python3 -I sim/tx/test_make_record_muxpvt.py

Feeds synthetic klt corners (made-up numbers, no simulation) to the cycle
grading, then renders the committed 45-corner record into a scratch directory:
the record is append-only evidence, so its verdict has to follow from the two
reports, including when the candidate report is missing, covers another grid,
or was staged from another deck.
"""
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
    def render(self, directory, without=(), edit=None):
        """Copy every saved input and report except `without` into `directory`, optionally edit, then render."""
        for path in sorted(SAVED.iterdir()):
            if path.is_file() and path.name not in RENDERED and path.name not in without:
                shutil.copy(path, directory / path.name)
        if edit:
            edit(directory)
        proc = subprocess.run([sys.executable, "-I", str(TX / "make_record_muxpvt.py"), str(directory)],
                              capture_output=True, text=True)
        return proc, (directory / "record.md").read_text() if (directory / "record.md").exists() else ""

    def test_saved_record(self):
        with tempfile.TemporaryDirectory() as scratch:
            proc, text = self.render(pathlib.Path(scratch))
            csv_text = (pathlib.Path(scratch) / "comparison.csv").read_text()
        self.assertEqual(proc.returncode, 0, proc.stderr)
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
        # 45 corners x two cells, one CSV row each
        self.assertEqual(csv_text.count("\n"), 91)

    def test_missing_candidate(self):
        with tempfile.TemporaryDirectory() as scratch:
            proc, text = self.render(pathlib.Path(scratch), without=("w6.report.json",))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("- w6: NO REPORT: ", text)
            self.assertIn("no `w6` attempt returned a report.", text)
            self.assertIn("## No paired comparison", text)
            self.assertNotIn("## What the comparison supports", text)
            self.assertFalse((pathlib.Path(scratch) / "comparison.csv").exists())

    def test_refuses_another_grid(self):
        def drop_last(d):
            rep = json.loads((d / "w6.report.json").read_text())
            rep["corners"] = rep["corners"][:-1]
            (d / "w6.report.json").write_text(json.dumps(rep))
        with tempfile.TemporaryDirectory() as scratch:
            proc, _ = self.render(pathlib.Path(scratch), edit=drop_last)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("do not cover the same corners", proc.stderr)
            self.assertFalse((pathlib.Path(scratch) / "record.md").exists())

    def test_refuses_another_deck(self):
        def edit_deck(d):
            deck = d / "w6.sp"
            deck.write_text(deck.read_text().replace("w=6u", "w=7u"))
        with tempfile.TemporaryDirectory() as scratch:
            proc, _ = self.render(pathlib.Path(scratch), edit=edit_deck)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("staged deck hash", proc.stderr)
            self.assertFalse((pathlib.Path(scratch) / "record.md").exists())


if __name__ == "__main__":
    unittest.main()
