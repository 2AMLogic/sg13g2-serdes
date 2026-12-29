"""Self-test of the R3 record renderer, batch splitter and mux switching comparison (issue #249).

    python3 -I sim/tx/test_r3fix_tools.py

Works on scratch copies of the committed records/*-mux-r3-fix record; nothing in the
checkout is written. Checks: a missing member report and a missing half-window
measurement each leave an INCOMPLETE record naming the case and the measurement (exit 1,
no traceback); the R3 ceiling is inclusive (exactly 1.320 V passes, just above is OPEN);
the batch-set splitter is repeatable (one-argument and two-argument invocations leave the
files byte-identical on a second run, and exit-codes.txt keeps one aggregate line plus one
line per request). The switching comparison rejects invalid edges on either side
and preserves the two low-supply threshold misses. No PDK or fleet is needed.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

TX = pathlib.Path(__file__).resolve().parent
REPO = TX.parent.parent
COMMITTED = sorted((TX / "records").glob("*-mux-r3-fix"))[-1]
CORRECTED_BASE = "corrected/ss_wcs_-40C_290mV_base"
FINE = "corrected/ss_wcs_-40C_290mV_fine"


def run(*args):
    return subprocess.run([sys.executable, "-I", *map(str, args)], capture_output=True, text=True)


def scratch_repo(tmp):
    """A scratch <repo>/sim/tx/records/<id> that the renderer resolves its inputs from."""
    tx = pathlib.Path(tmp) / "sim" / "tx"
    (tx / "records").mkdir(parents=True)
    for f in TX.glob("*.py"):
        shutil.copy(f, tx / f.name)
    shutil.copytree(REPO / "sim" / "tools", tx.parent / "tools")
    shutil.copy(REPO / "sim" / "pdk.json", tx.parent / "pdk.json")
    (pathlib.Path(tmp) / "layout").mkdir()
    shutil.copy(REPO / "layout" / "toolchain.json", pathlib.Path(tmp) / "layout" / "toolchain.json")
    shutil.copytree(REPO / "design" / "tx" / "netlists", pathlib.Path(tmp) / "design" / "tx" / "netlists")
    # the #339 record the renderer reads peaks.csv from, when present
    src = TX / "records" / "20261204-092628-09ffe70-mux-r3-swing"
    if src.exists():
        shutil.copytree(src, tx / "records" / src.name, ignore=shutil.ignore_patterns("*.report.json", "*.sp", "*.request.json"))
    rec = tx / "records" / COMMITTED.name
    shutil.copytree(COMMITTED, rec)
    return tx, rec


def set_measure(report, name, value):
    rep = json.loads(report.read_text())
    ms = rep["corners"][0]["measurements"]
    if value is None:
        rep["corners"][0]["measurements"] = [m for m in ms if m["name"] != name]
    else:
        for m in ms:
            if m["name"] == name:
                m["value"] = value
    report.write_text(json.dumps(rep, indent=2) + "\n")


def set_peak(rec, value):
    """Every corrected collector reading becomes `value` (the worst of the grid is then `value`)."""
    for f in (rec / "corrected").glob("*.report.json"):
        rep = json.loads(f.read_text())
        for m in rep["corners"][0]["measurements"]:
            if m["name"].startswith("vc_max_mux_out"):
                m["value"] = min(m["value"], value)
        # the worst reading of the whole grid: one collector at exactly `value`
        f.write_text(json.dumps(rep, indent=2) + "\n")
    f = rec / f"{CORRECTED_BASE}.report.json"
    set_measure(f, "vc_max_mux_outn", value)


class LoopModel(unittest.TestCase):
    def test_only_the_bypass_branch_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            for folder, flag in (("ideal", []), ("wired", ["--loop"])):
                result = run(TX / "mux_r3_swing.py", root / folder, "ss_wcs", "-40", "290", "fine", *flag)
                self.assertEqual(result.returncode, 0, result.stderr)
            stem = "ss_wcs_-40C_290mV_fine"
            ideal, wired = root / "ideal", root / "wired"
            self.assertEqual((ideal / f"{stem}.request.json").read_bytes(),
                             (wired / f"{stem}.request.json").read_bytes())
            deck = (wired / f"{stem}.sp").read_text()
            self.assertIn("Rloop vlm nloop 155\nLloop nloop vcap 0.4n", deck)
            self.assertEqual(deck.replace("XCvlm vcap vss cap_cmim w=58u l=58u m=1\n"
                                          "Rloop vlm nloop 155\nLloop nloop vcap 0.4n",
                                          "XCvlm vlm vss cap_cmim w=58u l=58u m=1"),
                             (ideal / f"{stem}.sp").read_text())

    def test_missing_plate_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run(TX / "mux_r3_swing.py", tmp, "ss_wcs", "-40", "290", "base", "--loop",
                         "--netlists", TX / "records/20261215-172703-9138a97-mux-r3-fix/baseline-netlists")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("expected exactly one production Cvlm", result.stderr)


class Renderer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.tx, self.rec = scratch_repo(self.tmp)

    def render(self):
        r = run(self.tx / "make_record_r3fix.py", self.rec)
        return r, (self.rec / "record.md").read_text()

    def test_committed_record_renders_and_is_closed(self):
        r, text = self.render()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("stay at or below 1.32 V", text)

    def test_missing_member_report(self):
        (self.rec / f"{CORRECTED_BASE}.report.json").unlink()
        r, text = self.render()
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn("INCOMPLETE", text)
        self.assertIn("corrected/ss_wcs_-40C_290mV_base", text)

    def test_missing_baseline_report(self):
        (self.rec / "baseline/ss_wcs_-40C_290mV_base.report.json").unlink()
        r, text = self.render()
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn("INCOMPLETE: ", text)
        self.assertIn("baseline/ss_wcs_-40C_290mV_base", text)

    def test_missing_measurement(self):
        set_measure(self.rec / f"{FINE}.report.json", "vc_max_mux_outp_p2", None)
        r, text = self.render()
        self.assertEqual(r.returncode, 1)
        self.assertIn("INCOMPLETE", text)
        self.assertIn("ss_wcs_-40C_290mV_fine", text)
        self.assertIn("vc_max_mux_outp_p2", text)
        self.assertNotIn("n/a |", text.split("### Conclusion")[0])  # no half-window table was built

    def test_missing_baseline_measurement(self):
        set_measure(self.rec / "baseline/ss_wcs_-40C_290mV_base.report.json", "vc_max_mux_outn", None)
        r, text = self.render()
        self.assertEqual(r.returncode, 1)
        self.assertIn("baseline/ss_wcs_-40C_290mV_base", text)
        self.assertIn("vc_max_mux_outn", text)

    def test_ceiling_is_inclusive(self):
        set_peak(self.rec, 1.32)
        r, text = self.render()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("OPEN", text)
        self.assertIn("stay at or below 1.32 V", text)

    def test_just_above_ceiling_is_open(self):
        set_peak(self.rec, 1.32001)
        r, text = self.render()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("OPEN: the highest corrected reading is 1320.01 mV", text)

    def test_replay_uses_the_signoff_client(self):
        _, text = self.render()
        pin = json.loads((REPO / "layout" / "toolchain.json").read_text())["klt_signoff_install"]
        self.assertIn(f"uvx --quiet --from {pin} klt", text)
        self.assertNotIn("\nklt sim", text)


class SwitchingComparison(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)
        record = TX / "records" / "20261215-9c4267a-mux-edges"
        self.report = "tx_mos_mux2to1_cml.report.json"
        for cell in ("baseline", "corrected"):
            (self.root / cell).mkdir()
            shutil.copy(record / cell / self.report, self.root / cell)

    def compare(self):
        result = run(TX / "compare_mux_bench.py", self.root / "baseline", self.root / "corrected")
        text = (self.root / "corrected" / "compare-vs-baseline.md").read_text()
        return result.returncode, text

    def set_fall(self, cell, value):
        path = self.root / cell / self.report
        report = json.loads(path.read_text())
        corner = next(c for c in report["corners"] if c["corner_id"] == "tt_typ/1.200V/-40C")
        fall = next(m for m in corner["measurements"] if m["name"] == "fall_pm30mv_s")
        fall["value"] = value
        path.write_text(json.dumps(report))

    def test_paired_edges_and_two_threshold_misses(self):
        code, text = self.compare()
        self.assertEqual(code, 0)
        self.assertIn("regressions (0)", text)
        self.assertIn("86 paired edges", text)
        for temp in ("-40C", "27C"):
            self.assertIn(f"ss_wcs/1.080V/{temp} | error | error", text)

    def test_positive_to_negative_fall_is_incomplete(self):
        self.set_fall("corrected", -188.638e-12)
        code, text = self.compare()
        self.assertEqual(code, 1)
        self.assertIn("tt_typ/1.200V/-40C, new fall_pm30mv_s", text)
        self.assertIn("INCOMPLETE", text)
        self.assertNotIn("regressions (0)", text)

    def test_invalid_baseline_is_not_skipped(self):
        for value in (None, -1e-12, 0, 100e-12):
            with self.subTest(value=value):
                self.set_fall("baseline", value)
                code, text = self.compare()
                self.assertEqual(code, 1)
                self.assertIn("tt_typ/1.200V/-40C, old fall_pm30mv_s", text)

    def test_positive_edge_growth_is_a_regression(self):
        self.set_fall("corrected", 20e-12)
        code, text = self.compare()
        self.assertEqual(code, 1)
        self.assertIn("tt_typ/1.200V/-40C: fall 11.3 -> 20.0 ps", text)


class Splitter(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.tx, self.rec = scratch_repo(self.tmp)

    def snapshot(self):
        return {str(p.relative_to(self.rec)): p.read_bytes() for p in sorted(self.rec.rglob("*")) if p.is_file()}

    def check(self, *extra):
        before = self.snapshot()
        r = run(self.tx / "split_batch_set.py", self.rec, *extra)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.snapshot(), before, "first run on the committed record changed it")
        r = run(self.tx / "split_batch_set.py", self.rec, *extra)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.snapshot(), before, "a second run changed the record")
        lines = (self.rec / "exit-codes.txt").read_text().splitlines()
        env = json.loads((self.rec / "batch-set.json").read_text())
        self.assertEqual(len(lines), 1 + env["request_count"])
        self.assertTrue(lines[0].startswith("batch-set exit="))
        self.assertEqual(len(set(lines)), len(lines))
        self.assertFalse((self.rec / "records").exists())

    def test_one_argument_is_repeatable(self):
        self.check()

    def test_submit_directory_argument_is_repeatable(self):
        self.check(self.tx)

    def test_exit_codes_with_padding_are_rebuilt(self):
        f = self.rec / "exit-codes.txt"
        f.write_text(f.read_text() * 2)   # the stale doubled list the first review found
        r = run(self.tx / "split_batch_set.py", self.rec)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(f.read_text().splitlines()), 43)


if __name__ == "__main__":
    unittest.main(verbosity=1)
