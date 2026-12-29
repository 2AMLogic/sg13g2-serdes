"""Exercise partial batch recovery, deck identity and portable archive output."""
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

TX = Path(__file__).resolve().parent
STAGE3 = TX / "records/20261126-094722-5c4eac5-r4sweep-wcs-stage3"
CURRENT = TX / "records/20261228-033952-1a04151d-r4sweep-wcs-current"
HISTORICAL_INPUT = "4a2bb186b7f0a62cb5ce3ce8a77758a65641efcf"
SERIES_INPUT = "1a04151d4e4320b81ac1f45fe7d7d13e7fd6a2c2"
ASSESSMENT_RECORDS = (
    "20261123-211956-ee22e3c-vce",
    "20261228-033952-1a04151d-r4sweep-wcs-current",
    "20261228-033952-1a04151d-r4sweep-typ-current",
    "20261228-033952-1a04151d-r4sweep-bcs-current",
    "20261228-041658-1a04151d-r4sweep-wcs-local",
    "20261228-041658-1a04151d-r4sweep-typ-local",
    "20261228-041658-1a04151d-r4sweep-bcs-local",
    "20261228-051423-5181f54c-r4sweep-wcs-fleet",
    "20261228-053216-5181f54c-r4sweep-wcs-fleet2",
    "20261228-053451-5181f54c-r4sweep-typ-fleet",
    "20261228-053929-5181f54c-r4sweep-bcs-fleet",
    "20261228-054235-5181f54c-r4sweep-bcs-fleet2",
    "20261228-054541-5181f54c-r4sweep-bcs-fleet3",
)


def render(out, *options):
    result = subprocess.run(
        [sys.executable, "-I", TX / "make_record_r4sweep.py", out, "wcs", *options],
        capture_output=True, text=True,
    )
    return result, (out / "record.md").read_text()


def assess(root, out):
    result = subprocess.run(
        [sys.executable, "-I", TX / "make_assessment_r4sweep.py", out, "--input-rev", SERIES_INPUT,
         "--records-root", root],
        capture_output=True, text=True,
    )
    return result, (out / "assessment.md").read_text() if (out / "assessment.md").is_file() else None


def copy_records(destination):
    for name in ASSESSMENT_RECORDS:
        shutil.copytree(TX / "records" / name, destination / name)


class RecordTest(unittest.TestCase):
    def test_partial_batch(self):
        with tempfile.TemporaryDirectory(dir=TX / "records") as tmp:
            out = Path(tmp)
            shutil.copy(STAGE3 / "exit-codes.txt", out)
            batch = out / "batch"
            shutil.copytree(STAGE3 / "batch", batch)
            # Both directory conventions occur in real klt manifests.
            manifest_path = batch / "set-manifest.json"
            manifest = json.loads(manifest_path.read_text())
            control = next(item for item in manifest["requests"] if "_ctl_" in item["request"])
            control["dir"] += ".request"
            (batch / "r4sweep_ctl_wcs").rename(batch / Path(control["dir"]).name)
            manifest_path.write_text(json.dumps(manifest))
            shutil.rmtree(batch / "r4sweep_c_p80_r400_wcs")

            path = batch / "r4sweep_c_p80_r600_wcs/report.json"
            report = json.loads(path.read_text())
            error = next(c for c in report["corners"] if c["status"] == "error")
            report["corners"] = [dict(error, corner_id=c["corner_id"]) for c in report["corners"]]
            path.write_text(json.dumps(report))

            path = batch / "r4sweep_c_p80_r300_wcs/report.json"
            report = json.loads(path.read_text())
            cold = report["corners"][0]
            cold["measurements"] = [m for m in cold["measurements"] if m["name"] != "r7_rise_20_80_s"]
            report["corners"].pop(1)
            path.write_text(json.dumps(report))

            result, md = render(out, "--input-rev", HISTORICAL_INPUT)
            self.assertEqual(result.returncode, 2, result.stderr)
            for expected in ("| c_p80_r600 | 0/0/9/0 | n/a | n/a | n/a | n/a |",
                             "| c_p80_r400 | 0/0/0/9 (missing report) |",
                             "c_p80_r300 wcs/1.080V/-40C: missing measurements: r7_rise_20_80_s",
                             "c_p80_r300 wcs/1.080V/27C: missing corner",
                             "| n/a/", "| ctl | +0 | 1.00 | 208.3 |", "timestep_too_small"):
                with self.subTest(expected=expected):
                    self.assertIn(expected, md)

    def test_historical_control_requires_matching_inputs(self):
        with tempfile.TemporaryDirectory(dir=TX / "records") as tmp:
            out = Path(tmp)
            (out / "requests.txt").write_text("r4sweep_ctl_wcs.request.json\n")
            (out / "exit-codes.txt").write_text("batch-set exit=0\n")
            rel = Path("batch/r4sweep_ctl_wcs/report.json")
            archived = out / rel.with_suffix(".json.gz")
            archived.parent.mkdir(parents=True)
            archived.write_bytes(gzip.compress((STAGE3 / rel).read_bytes(), mtime=0))

            result, md = render(out)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("ctl: report deck hash mismatch (selected fc6c0939", md)
            self.assertIn("reported b1550ff2", md)
            self.assertNotIn("208.3", md)

            result, md = render(out, "--input-rev", HISTORICAL_INPUT)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("| ctl | +0 | 1.00 | 208.3 |", md)
            self.assertIn("20261123-022802-fedf656-vce", md)
            self.assertNotIn("fc6c0939", md)

    def test_current_receipt_reports_and_control_baseline(self):
        with tempfile.TemporaryDirectory(dir=TX / "records") as tmp:
            out = Path(tmp)
            shutil.copytree(CURRENT, out, dirs_exist_ok=True)
            result, md = render(out)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("20261123-211956-ee22e3c-vce", md)
            self.assertIn("| tx_sizing_ffe0_wcs | wcs/1.080V/-40C | 194.138 |", md)
            self.assertIn("| tx_sizing_ffe1_typ | typ/1.200V/27C | 257.268 |", md)
            self.assertIn("| dvb_p80 | +80 | 1.00 | 237.8 |", md)
            self.assertIn("| rtk_150 | +0 | 1.50 | 236.5 |", md)

            # A conflicting provenance hash is sufficient to reject the report.
            path = out / "batch/r4sweep_dvb_p80_wcs/report.json"
            report = json.loads(path.read_text())
            report["provenance"]["input"]["content_hash"] = "sha256:" + "0" * 64
            path.write_text(json.dumps(report))
            result, md = render(out)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("dvb_p80: report deck hash mismatch", md)
            self.assertNotIn("237.8", md)
            self.assertIn("| rtk_150 | +0 | 1.50 | 236.5 |", md)

    def test_archive_validates_stdout_and_keeps_partial_results(self):
        with tempfile.TemporaryDirectory(dir=TX / "records") as tmp:
            out = Path(tmp)
            rel = Path("batch/r4sweep_dvb_p80_wcs/report.json")
            report = out / rel
            report.parent.mkdir(parents=True)
            shutil.copy(CURRENT / rel, report)
            repo_path = f"sim/tx/records/{out.name}/{rel}"
            abs_path = f"/home/worker/repo/.loom/worktrees/pr-288/{repo_path}"
            request = "r4sweep_dvb_p80_wcs.request.json"
            manifest = out / "batch/set-manifest.json"
            manifest.write_text(json.dumps({
                "schema_version": 1,
                "requests": [{"request": request, "dir": str(Path(abs_path).parent)}],
            }))
            stdout = out / "envelope.stdout.txt"
            stdout.write_text('{"schema_version": 1, "requests":')

            command = [sys.executable, "-I", TX / "archive_r4sweep.py", out]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn("no envelope published", result.stdout)
            self.assertFalse((out / "envelope.json").exists())
            self.assertTrue(stdout.is_file())
            self.assertTrue(report.is_file())
            self.assertEqual(json.loads(manifest.read_text())["requests"][0]["dir"], str(Path(repo_path).parent))

            stdout.write_text(json.dumps({
                "schema_version": 1, "request_count": 1,
                "requests": [{"request": request, "report": abs_path}],
            }))
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertEqual(json.loads((out / "envelope.json").read_text())["requests"][0]["report"], repo_path)
            self.assertFalse(stdout.exists())

    def test_assessment_accounts_for_the_grid(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "assessment"
            result, md = assess(TX / "records", out)
            self.assertEqual(result.returncode, 2, result.stderr)
            for expected in ("**172 pass, 3 fail, 14 error** over 189 pairs",
                             "15 fleet jobs were staged but never launched",
                             "`klt-sim-73c5cdaf9ecf`", "`klt-sim-56216f14646e`",
                             "| wcs/1.080V/-40C | 194.138 | 194.138 | +0.000 | 193.822 | 123.788 |",
                             "| typ/1.200V/27C | 402.155 | 402.155 | +0.000 | 401.416 | 257.268 |",
                             "| c_p80_r300 | +80 | 3.00 | wcs | 370.019 / 446.376 / 438.862 | 370.019 (wcs/1.080V/-40C) | 369.610 | -129.981 | +70.019 |",
                             "| ctl | control | 4.299 | 4.312 | 96.265 |",
                             "| dvb_p120 | bias only | 5.673 | 6.043 | 81.628 |",
                             "**Best supported operating point on this grid: `c_p80_r300`**",
                             "clears the 300 mVppd fallback at 9 of its 9 completed 1.08 V corners",
                             "| c_p80_r300 | 370.019 (wcs/1.080V/-40C) | -129.981 | +70.019 | 0.3445 (`vc_max_drv_out_n`, wcs/1.320V/-40C) | 0.0092 (`vc_max_pre_main_outn`, wcs/1.320V/-40C) |",
                             "| c_p80_r400 | bcs/1.320V/-40C | fail | `vc_max_pre_post_outp` 1.34396 V (margin -23.960 mV)",
                             "| c_p80_r300 | bcs/1.320V/125C | error |",
                             "| c_p80_r300 | predriver | 1.3108 (`vc_max_pre_main_outn`, wcs/1.320V/-40C) | -0.5051 (`vbe_rev_max_pre_post_p`, typ/1.320V/125C) |"):
                with self.subTest(expected=expected):
                    self.assertIn(expected, md)

    def test_assessment_refuses_a_report_that_does_not_match_its_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "records"
            root.mkdir()
            copy_records(root)
            out = Path(tmp) / "assessment"
            rel = Path("20261228-053216-5181f54c-r4sweep-wcs-fleet2/batch/r4sweep_c_p80_r300_wcs")

            receipt = root / rel / "batch-receipt.json"
            data = json.loads(receipt.read_text())
            data["job_id"] = "klt-sim-000000000000"
            receipt.write_text(json.dumps(data))
            result, md = assess(root, out)
            self.assertEqual(result.returncode, 1)
            self.assertIn("20261228-053216-5181f54c-r4sweep-wcs-fleet2/c_p80_r300: receipt does not match the report's job klt-sim-67793e3806fe", result.stderr)
            self.assertIsNone(md)
            data["job_id"] = "klt-sim-67793e3806fe"
            receipt.write_text(json.dumps(data))

            report_path = root / rel / "report.json"
            report = json.loads(report_path.read_text())
            report["provenance"]["input"]["content_hash"] = "sha256:" + "0" * 64
            report_path.write_text(json.dumps(report))
            result, md = assess(root, out)
            self.assertEqual(result.returncode, 1)
            self.assertIn("report deck hash", result.stderr)
            self.assertIsNone(md)

            report = json.loads((TX / "records" / rel / "report.json").read_text())
            report["environment"]["remote"]["ami_id"] = "ami-00000000000000000"
            report_path.write_text(json.dumps(report))
            result, md = assess(root, out)
            self.assertEqual(result.returncode, 1)
            self.assertIn("do not share one runner image", result.stderr)
            self.assertIsNone(md)

            shutil.copy(TX / "records" / rel / "report.json", report_path)
            (root / "20261228-054541-5181f54c-r4sweep-bcs-fleet3/batch/r4sweep_c_p80_r300_bcs/report.json").unlink()
            result, md = assess(root, out)
            self.assertEqual(result.returncode, 1)
            self.assertIn("expected the 21 candidate/process reports 21, found 20", result.stderr)
            self.assertIsNone(md)


if __name__ == "__main__":
    unittest.main()
