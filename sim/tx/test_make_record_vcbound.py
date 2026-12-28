"""Replay the archived collector-bound reports and exercise the renderer's refusals without fleet jobs."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


TX = Path(__file__).resolve().parent
REPO = TX.parents[1]
DECK = "tx_mos_mux2to1_cml.sp"
BASELINE = Path("records/20261123-211956-ee22e3c-vce/tx_mos_mux2to1_cml.report.json")
ARCHIVE = TX / "records/20261201-005047-addc0c5-mux-vc-bound"


class CollectorBoundTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        # The runner names the record after HEAD. Populate only its inputs in the scratch checkout.
        subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(REPO), str(self.root)], check=True)
        self.tx = self.root / "sim/tx"
        for source in (TX / "make_record_vcbound.py", TX / "run_sizing.sh", TX / BASELINE,
                       TX / DECK, REPO / "scripts/klt-lib.sh", REPO / "sim/tools/record-dir.sh",
                       REPO / "sim/tools/record_common.py", REPO / "layout/toolchain.json", REPO / "sim/pdk.json"):
            dest = self.root / source.relative_to(REPO)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, dest)
        self.inputs = self.tx / "vcbound"
        shutil.copytree(TX / "vcbound", self.inputs)
        self.calls = self.root / "calls"
        klt = self.root / "klt"
        klt.write_text("""#!/usr/bin/env bash
set -eu
while [[ "$1" != --report-out ]]; do shift; done
echo "$PWD/$3" >> "$VCBOUND_CALLS"
test -f "$3"
cp "$VCBOUND_ARCHIVE/${3%.request.json}.report.json" "$2"
""")
        klt.chmod(0o755)

    def run_sweep(self):
        env = dict(os.environ, PATH=f"{self.root}:{os.environ['PATH']}", PDK_ROOT=str(self.root),
                   VCBOUND_ARCHIVE=str(ARCHIVE), VCBOUND_CALLS=str(self.calls))
        return subprocess.run([self.tx / "run_sizing.sh", "vcbound"], env=env, text=True, capture_output=True)

    def test_replay(self):
        result = self.run_sweep()
        self.assertEqual(result.returncode, 0, result.stderr)
        requests = sorted(self.inputs.glob("*.request.json"))
        self.assertEqual(len(requests), 5)
        self.assertCountEqual(self.calls.read_text().splitlines(), [str(path) for path in requests])
        record, = (self.tx / "records").glob("*-mux-vc-bound/record.md")
        text = record.read_text()
        self.assertIn("spread (0.07 mV)", text)
        self.assertIn("1.52 mV margin", text)
        self.assertIn("highest stored value is 1321.58 mV", text)

    def assert_refused_before_submit(self, message):
        result = self.run_sweep()
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn(message, result.stderr)
        self.assertFalse(self.calls.exists())
        self.assertEqual(list((self.tx / "records").glob("*-mux-vc-bound")), [])

    def test_production_deck_substituted(self):
        shutil.copyfile(self.tx / DECK, self.inputs / DECK)
        self.assert_refused_before_submit("staged deck SHA-256")

    def test_last_request_redirected_to_production(self):
        path = self.inputs / "tx_mosvc_mux2to1_cml_tmax0p1.request.json"
        request = json.loads(path.read_text())
        request["netlist"] = "../" + DECK
        path.write_text(json.dumps(request))
        self.assert_refused_before_submit("expected netlist")

    def test_mixed_reports_or_missing_staged_hash_have_no_bound(self):
        out = self.root / "replay"
        shutil.copytree(ARCHIVE, out, ignore=shutil.ignore_patterns("record.md"))
        path = out / "tx_mosvc_mux2to1_cml_tmax0p1.report.json"
        report = json.loads(path.read_text())
        production_hash = hashlib.sha256((self.tx / DECK).read_bytes()).hexdigest()
        for digest in (production_hash, None):
            with self.subTest(digest=digest):
                if digest is None:
                    del report["environment"]["netlist_sha256"]
                else:
                    report["environment"]["netlist_sha256"] = digest
                path.write_text(json.dumps(report))
                result = subprocess.run([sys.executable, "-I", self.tx / "make_record_vcbound.py", out],
                                        text=True, capture_output=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("tx_mosvc_mux2to1_cml_tmax0p1: staged deck SHA-256", result.stderr)
                self.assertFalse((out / "record.md").exists())

    def test_empty_report_has_no_bound(self):
        out = self.root / "empty"
        shutil.copytree(ARCHIVE, out, ignore=shutil.ignore_patterns("record.md"))
        path = out / "tx_mosvc_mux2to1_cml_rt.report.json"
        report = json.loads(path.read_text())
        report["corners"] = []
        path.write_text(json.dumps(report))
        result = subprocess.run([sys.executable, "-I", self.tx / "make_record_vcbound.py", out],
                                text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("tx_mosvc_mux2to1_cml_rt: report lists no corners", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertFalse((out / "record.md").exists())


if __name__ == "__main__":
    unittest.main()
