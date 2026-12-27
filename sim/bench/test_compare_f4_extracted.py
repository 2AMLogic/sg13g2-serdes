#!/usr/bin/env python3
"""Tests for sim/bench/compare_f4_extracted.py (issue #484).

    uv run --no-project --with "numpy==2.3.4" -- python -I sim/bench/test_compare_f4_extracted.py

The committed extraction record is the fixture: build() must replay its comparison.json and
record.md from the archived inputs, and every tampering with an archived input,
the report's provenance or a surviving output must be refused.
"""
import json
import math
import os
import pathlib
import shutil
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import compare_f4_extracted as ce  # noqa: E402
import make_record_f4 as f4  # noqa: E402

RECORD = pathlib.Path(__file__).resolve().parents[2] / "sim/rx/records/20261227-080947-9cc6ccd-ctle-extracted"


def code(re, im, g01, g5):
    """One make_record_f4.ctle_codes entry: 23 complex samples plus the two vdb figures."""
    return dict(H=np.array([complex(r, i) for r, i in zip(re, im)]), g01=g01, g5=g5, peak=g5 - g01)


def flat(gain_db, phase_deg=0.0, n=len(ce.FREQ_GHZ)):
    magnitude = 10 ** (gain_db / 20.0)
    return code(magnitude * np.cos(np.radians(phase_deg)) * np.ones(n),
                magnitude * np.sin(np.radians(phase_deg)) * np.ones(n), gain_db, gain_db)


class DifferenceTest(unittest.TestCase):
    def test_pure_gain_change_has_no_phase(self):
        gain, phase = ce.response_diff(flat(-20.0)["H"], flat(-18.0)["H"])
        self.assertTrue(np.allclose(gain, 2.0) and np.allclose(phase, 0.0))

    def test_pure_phase_change_has_no_gain_and_keeps_its_sign(self):
        gain, phase = ce.response_diff(flat(-10.0)["H"], flat(-10.0, -7.0)["H"])
        self.assertTrue(np.allclose(gain, 0.0) and np.allclose(phase, -7.0))
        _, wrapped = ce.response_diff(flat(0.0, 170.0)["H"], flat(0.0, -170.0)["H"])
        self.assertTrue(np.allclose(wrapped, 20.0))

    def test_code_diff_reads_the_r10_frequencies_and_the_sweep(self):
        d = ce.code_diff(flat(-10.0), flat(-8.0, 3.0))
        self.assertEqual((d["g0p1g_db"], d["g5g_db"], d["peaking_db"]), (2.0, 2.0, 0.0))
        self.assertEqual((round(d["max_abs_gain_db"], 9), round(d["max_abs_phase_deg"], 9)), (2.0, 3.0))
        self.assertEqual((len(d["gain_db"]), len(d["phase_deg"])), (23, 23))
        self.assertLess(d["vdb_agreement_db"], 1e-12)
        self.assertIsNone(ce.code_diff(dict(H=None, g01=None, g5=None, peak=None), flat(0.0)))

    def test_extrema_name_corner_code_and_frequency(self):
        d = dict(max_abs_gain_db=0.5, max_abs_gain_at_ghz=5.0, max_abs_phase_deg=9.0, max_abs_phase_at_ghz=15.0)
        ext = ce.extrema([("a", "0", d), ("b", "3", dict(d, max_abs_phase_deg=4.0))])
        self.assertEqual(ext["max_abs_gain_db"], dict(value=0.5, corner="a", code=0, at_ghz=5.0))
        self.assertEqual(ext["max_abs_phase_deg"], dict(value=9.0, corner="a", code=0, at_ghz=15.0))

    def test_judge_applies_each_criterion(self):
        ext = dict(max_abs_gain_db=dict(value=0.9, corner="c", code=0), max_abs_phase_deg=dict(value=4.9, corner="c", code=0))
        self.assertEqual(ce.judge([], ext)["verdict"], "not material")
        self.assertEqual(ce.judge(["c1"], ext)["reasons"], ["R10 outcome changed at 1 corner(s)"])
        hot = dict(ext, max_abs_gain_db=dict(value=1.2, corner="c", code=2))
        self.assertEqual(ce.judge([], hot)["reasons"], ["Gain difference 1.200 dB exceeds 1.0 at c code 2"])
        hot = dict(ext, max_abs_phase_deg=dict(value=6.0, corner="c", code=1))
        self.assertEqual(ce.judge([], hot)["reasons"], ["Phase difference 6.000 ° exceeds 5.0 at c code 1"])

    def test_by_temperature_follows_the_silicon_coefficient(self):
        info = dict(model_sections_added=dict(resistor_models=dict(temperature_coefficients=dict(
            rsil=dict(tc1_per_c=0.0031, tc2_per_c2=3e-7)))))
        corners = {f4.cid_of(k): dict(codes={"0": dict(g0p1g_db=0.1 * (k[2] - 27), max_abs_gain_db=abs(0.1 * (k[2] - 27)),
                                                     max_abs_phase_deg=0.0)}) for k in f4.GRID}
        rows = ce.by_temperature(corners, info)
        self.assertAlmostEqual(rows["-40"]["rsil_resistance_shift_db"], 20 * math.log10(1 - 67 * 0.0031 + 67 ** 2 * 3e-7))
        self.assertAlmostEqual(rows["125"]["rsil_resistance_shift_db"], 20 * math.log10(1 + 98 * 0.0031 + 98 ** 2 * 3e-7))
        self.assertEqual(rows["27"]["rsil_resistance_shift_db"], 0.0)
        self.assertEqual(rows["-40"]["measured_c0_gain_0p1g_db"], [-6.7, -6.7])
        self.assertEqual((rows["-40"]["max_abs_gain_db"], rows["-40"]["max_abs_phase_deg"]), (6.7, 0.0))


class RecordTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grade = ce.build(RECORD)

    def test_committed_record_replays(self):
        ce.verify_existing(RECORD / ce.COMPARISON, f4.grade_json(self.grade))
        rendered = ce.render(self.grade)
        self.assertEqual(rendered, (RECORD / ce.RECORD).read_text())
        self.assertIn("simulated code-0 gain at 0.1 GHz", rendered)

    def test_replay_only_allows_float_roundoff(self):
        grade = dict(sha="abc", best=[1, 0], isi=0.25, passed=True)
        self.assertTrue(ce.replay_matches(grade, dict(grade, isi=0.25 + 1e-15)))
        for change in (dict(isi=0.25 + 1e-10), dict(best=[1, 1]), dict(best=[1]), dict(sha="xyz"),
                       dict(passed=1), dict(extra=None)):
            self.assertFalse(ce.replay_matches(grade, dict(grade, **change)))

    def test_grade_shape(self):
        g, s = self.grade, self.grade["summary"]
        self.assertEqual(list(g["corners"]), [f4.cid_of(k) for k in f4.GRID])
        self.assertEqual((s["corners"], s["codes"], s["frequencies"]), (dict(schematic=27, extracted=27), 8, 23))
        self.assertEqual(s["r10_pass"], dict(schematic=27, extracted=19))
        self.assertEqual(len(s["r10_outcome_changes"]), 8)
        self.assertTrue(set(s["r10_outcome_changes"]) <= {f4.cid_of(k) for k in f4.GRID if k[2] == -40})
        self.assertEqual(g["material"]["verdict"], "material")
        self.assertEqual(g["failed_or_missing"], dict(schematic=[], extracted=[]))
        for row in g["corners"].values():
            self.assertEqual(len(row["codes"]), 8)
            for d in row["codes"].values():
                self.assertEqual((len(d["gain_db"]), len(d["phase_deg"])), (23, 23))
                self.assertLess(d["vdb_agreement_db"], 1e-3)
            for side in ce.SIDES:
                self.assertEqual(row["composed"][side]["pairs"], 32)
        self.assertEqual(g["run"]["job"], "klt-sim-e9f4c636b4f6")

    def test_tampered_inputs_are_refused(self):
        out = pathlib.Path(tempfile.mkdtemp()) / RECORD.name
        shutil.copytree(RECORD, out)
        report, info, receipt = out / (ce.MEMBER + ".report.json"), out / ce.xc.INFO, out / ce.RECEIPT

        def read(path):
            return json.loads(path.read_bytes())

        def patch(path, change):
            data = read(path)
            change(data)
            path.write_text(json.dumps(data))

        def verify():
            ce.verify_extracted(out, read(info), read(report))

        def restore(*paths):
            for path in paths:
                shutil.copy(RECORD / path.name, path)

        verify()
        patch(info, lambda d: d["simulator_input"]["deck"].__setitem__("sha256", "0" * 64))
        with self.assertRaisesRegex(ValueError, "netlist_sha256"):
            verify()
        restore(info)
        (out / ce.xc.SUBCKT).write_text((out / ce.xc.SUBCKT).read_text().replace("XQ1 ", "XQ1x "))
        with self.assertRaisesRegex(ValueError, "sha256 differs"):
            verify()
        restore(out / ce.xc.SUBCKT)
        (out / ce.xc.DECK).write_text((out / ce.xc.DECK).read_text() + "* a stray comment\n")
        digest = ce.xc.sha(out / ce.xc.DECK)        # every record of the deck hash agrees on the stray deck
        patch(info, lambda d: d["simulator_input"]["deck"].__setitem__("sha256", digest))
        patch(report, lambda d: d["environment"].__setitem__("netlist_sha256", digest))
        patch(report, lambda d: d["environment"]["netlist_closure"][0].__setitem__("sha256", digest))
        patch(receipt, lambda d: d.__setitem__("netlist_sha256", digest))
        with self.assertRaisesRegex(ValueError, "include line swapped"):
            verify()
        restore(out / ce.xc.DECK, info, report, receipt)
        patch(report, lambda d: d["environment"]["netlist_closure"][1].__setitem__("sha256", "0" * 64))
        with self.assertRaisesRegex(ValueError, "netlist_closure"):
            verify()
        restore(report)
        patch(report, lambda d: d["environment"].__setitem__("osdi_preload_runner_resolved", []))
        with self.assertRaisesRegex(ValueError, "r3_cmc.osdi"):
            verify()
        restore(report)
        patch(receipt, lambda d: d.__setitem__("job_id", "klt-sim-other"))
        with self.assertRaisesRegex(ValueError, "does not describe the reported job"):
            verify()


class PublishTest(unittest.TestCase):
    def test_survivors_are_verified_not_rewritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp)
            outputs = {"comparison.json": "1\n", "record.md": "text\n"}
            ce.publish(out, outputs)
            ce.publish(out, outputs)
            self.assertEqual((out / "record.md").read_text(), "text\n")
            (out / "record.md").write_text("text\n\nErratum (2026-12-27): later note\n")
            ce.publish(out, outputs)
            self.assertIn("Erratum", (out / "record.md").read_text())
            (out / "record.md").write_text("text\n\nAn undated note\n")
            with self.assertRaisesRegex(ValueError, "append-only"):
                ce.publish(out, outputs)
            (out / "record.md").write_text("text\n")
            with self.assertRaisesRegex(ValueError, "append-only"):
                ce.publish(out, dict(outputs, **{"comparison.json": "2\n"}))
            with self.assertRaisesRegex(ValueError, "append-only"):
                ce.publish(out, dict(outputs, **{"record.md": "other\n"}))

    def test_complete_record_is_not_rebuilt(self):
        with self.assertRaisesRegex(FileExistsError, "append-only"):
            ce.main(RECORD)


if __name__ == "__main__":
    unittest.main()
