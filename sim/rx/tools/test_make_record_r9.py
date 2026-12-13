"""Render the saved R9 grid, its failed submission and a partial grid in scratch records."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


TOOLS = Path(__file__).resolve().parent
RECORDS = TOOLS.parent / "records"
SAVED = RECORDS / "20261213-064209-2404b48-r9-sdd11"
FAILED = RECORDS / "20261213-063645-2404b48-r9-sdd11"
REPORT = "r9_sdd11.report.json"


def render(report, directory, exit_codes):
    if exit_codes is not None:
        (directory / "exit-codes.txt").write_text(exit_codes)
    if report is not None:
        (directory / REPORT).write_text(json.dumps(report))
    subprocess.run([sys.executable, "-I", str(TOOLS / "make_record_r9.py"), str(directory)],
                   check=True, stdout=subprocess.DEVNULL)
    return (directory / "record.md").read_text()


def saved_parts(record):
    return json.loads((record / REPORT).read_text()), (record / "exit-codes.txt").read_text()


class RecordTest(unittest.TestCase):
    def test_saved_grid(self):
        with tempfile.TemporaryDirectory() as scratch:
            report, exit_codes = saved_parts(SAVED)
            text = render(report, Path(scratch), exit_codes)
        self.assertIn("status **pass** (81/81 corners pass, 0 fail, 0 error)", text)
        self.assertIn("| -18.42 dB | hbt_wcs/1.080V/125C, -10 % resistor | met in simulation at 81 of 81 corners |", text)
        self.assertIn("| -15.29 dB | hbt_wcs/1.080V/125C, +10 % resistor | met in simulation at 81 of 81 corners |", text)
        self.assertIn("Every corner carries a value.", text)
        self.assertIn("27 corners carry an info diagnostic, `dc_homotopy_recovery`", text)
        self.assertIn("largest 0.0005 ohm at `hbt_wcs/1.200V/-40C` over 27 corners.", text)
        self.assertIn("99.894 ohm at 0.1 GHz and 96.489 ohm at 5 GHz", text)
        self.assertIn("- 0 of 81 corners are graded other than `pass`.", text)
        self.assertEqual(text.count("| pass |"), 81)
        self.assertNotIn("NOT met", text)

    def test_failed_submission(self):
        with tempfile.TemporaryDirectory() as scratch:
            report, exit_codes = saved_parts(FAILED)
            text = render(report, Path(scratch), exit_codes)
        self.assertIn("r9_sdd11 exit=4", text)
        self.assertIn("## No corner ran", text)
        self.assertIn("the fleet runner runs klt 0.10.0 but the submitting client is 0.9.0", text)
        self.assertIn("Nothing is graded.", text)
        self.assertNotIn("## Result against R9", text)

    def test_partial_grid(self):
        report, exit_codes = saved_parts(SAVED)
        report = json.loads(json.dumps(report))
        corners = {c["corner_id"]: c for c in report["corners"]}
        weak, dead = "hbt_typ/1.200V/27C/params:r9_rscale=1.1", "hbt_bcs/1.320V/-40C/params:r9_rscale=0.9"
        fail = corners[weak]
        fail["status"] = "fail"
        fail["diagnostics"] = [{"severity": "warning", "code": "limit_exceeded",
                                "message": "r9_sdd11_max_to_5g_db -9.5 dB above -10 dB"}]
        for m in fail["measurements"]:
            if m["name"] == "r9_sdd11_max_to_5g_db":
                m.update(value=-9.5, status="fail")
        corners[dead].update(status="error", measurements=[], diagnostics=[])
        with tempfile.TemporaryDirectory() as scratch:
            text = render(report, Path(scratch), exit_codes)
        self.assertIn("| -9.50 dB | hbt_typ/1.200V/27C, +10 % resistor | NOT met: 1 of 80 corners over -10 dB |", text)
        self.assertIn("| -15.29 dB | hbt_wcs/1.080V/125C, +10 % resistor | met in simulation at 80 of 80 corners |", text)
        self.assertIn("1 carry no value and are not graded: " + dead + ".", text)
        self.assertIn("Margin to the target at the worst corner: -0.50 dB.", text)
        self.assertIn("- 2 of 81 corners are graded other than `pass`.", text)
        self.assertIn(f"| {dead} | n/a | n/a | n/a | n/a | n/a | error |", text)
        self.assertIn("limit_exceeded r9_sdd11_max_to_5g_db -9.5 dB above -10 dB", text)
        self.assertIn("27 corners carry an info diagnostic, `dc_homotopy_recovery`", text)

    def test_no_report(self):
        with tempfile.TemporaryDirectory() as scratch:
            directory = Path(scratch)
            (directory / "r9_sdd11.stderr.txt").write_text("klt sim: error: no fleet capacity\n")
            text = render(None, directory, "r9_sdd11 exit=2\n")
        self.assertIn("NO REPORT: klt sim: error: no fleet capacity", text)
        self.assertIn("## Run", text)
        self.assertNotIn("## Result against R9", text)


if __name__ == "__main__":
    unittest.main()
