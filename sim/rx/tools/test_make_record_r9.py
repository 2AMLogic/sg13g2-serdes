"""Render complete and incomplete R9 reports in scratch records."""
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


def mark_not_reached(corner, *names):
    for measurement in corner["measurements"]:
        if measurement["name"] in names:
            measurement.update(value=None, status="not_reached")


class RecordTest(unittest.TestCase):
    def test_saved_grid(self):
        with tempfile.TemporaryDirectory() as scratch:
            report, exit_codes = saved_parts(SAVED)
            text = render(report, Path(scratch), exit_codes)
        self.assertIn("status **pass** (81/81 corners pass, 0 fail, 0 error)", text)
        full_coverage = "| 81 with values, 0 missing | met in simulation at 81 of 81 corners with values |"
        self.assertIn("| -18.42 dB | hbt_wcs/1.080V/125C, -10 % resistor " + full_coverage, text)
        self.assertIn("| -15.29 dB | hbt_wcs/1.080V/125C, +10 % resistor " + full_coverage, text)
        self.assertIn("| 1 MHz " + full_coverage, text)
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
        self.assertIn("## No simulation values", text)
        self.assertIn("the fleet runner runs klt 0.10.0 but the submitting client is 0.9.0", text)
        self.assertIn("Nothing is graded.", text)
        self.assertEqual(text.count("| 0 with values, 81 missing | ungraded |"), 5)

    def test_partial_grid(self):
        report, exit_codes = saved_parts(SAVED)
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
        self.assertIn("| -9.50 dB | hbt_typ/1.200V/27C, +10 % resistor | 80 with values, 1 missing |"
                      " NOT met: 1 of 80 corners with values over -10 dB |", text)
        self.assertIn("| -15.29 dB | hbt_wcs/1.080V/125C, +10 % resistor | 80 with values, 1 missing |"
                      " met in simulation at 80 of 80 corners with values |", text)
        self.assertIn("Margin to the target at the worst corner: -0.50 dB.", text)
        self.assertIn("- 2 of 81 corners are graded other than `pass`.", text)
        self.assertIn(f"| {dead} | n/a | n/a | n/a | n/a | n/a | error |", text)
        self.assertIn("limit_exceeded r9_sdd11_max_to_5g_db -9.5 dB above -10 dB", text)
        self.assertIn("27 corners carry an info diagnostic, `dc_homotopy_recovery`", text)

    def test_partial_secondary_measurements(self):
        report, exit_codes = saved_parts(SAVED)
        mark_not_reached(report["corners"][0], "r9_sdd11_max_to_7p5g_db", "r9_zdiff_1m_ohm")
        mark_not_reached(report["corners"][1], "r9_zdiff_1m_ohm")
        with tempfile.TemporaryDirectory() as scratch:
            text = render(report, Path(scratch), exit_codes)
        self.assertRegex(text, r"\| Termination return loss, target \|[^\n]+81 with values, 0 missing \|")
        self.assertRegex(text, r"\| Termination return loss, stretch \|[^\n]+80 with values, 1 missing \|"
                               r" met in simulation at 80 of 80 corners with values \|")
        self.assertRegex(text, r"\| Termination resistance, fallback \|[^\n]+79 with values, 2 missing \|"
                               r" met in simulation at 79 of 79 corners with values \|")

    def test_missing_secondary_measurements(self):
        report, exit_codes = saved_parts(SAVED)
        for corner in report["corners"]:
            mark_not_reached(corner, "r9_sdd11_max_to_7p5g_db", "r9_zdiff_1m_ohm")
        with tempfile.TemporaryDirectory() as scratch:
            text = render(report, Path(scratch), exit_codes)
        self.assertRegex(text, r"\| Termination return loss, fallback \|[^\n]+81 with values, 0 missing \|")
        for clause in ("return loss, stretch", "resistance, target", "resistance, fallback"):
            with self.subTest(clause=clause):
                self.assertRegex(text, rf"\| Termination {clause} \|[^\n]+0 with values, 81 missing \| ungraded \|")

    def test_secondary_measurements_without_target(self):
        report, exit_codes = saved_parts(SAVED)
        for corner in report["corners"]:
            mark_not_reached(corner, "r9_sdd11_max_to_5g_db")
        for measurement in report["corners"][0]["measurements"]:
            if measurement["name"] == "r9_sdd11_max_to_7p5g_db":
                measurement["value"] = -9.5
            if measurement["name"] == "r9_zdiff_1m_ohm":
                measurement["value"] = 84.0
        with tempfile.TemporaryDirectory() as scratch:
            text = render(report, Path(scratch), exit_codes)
        self.assertRegex(text, r"\| Termination return loss, target \|[^\n]+0 with values, 81 missing \| ungraded \|")
        self.assertRegex(text, r"\| Termination return loss, stretch \|[^\n]+81 with values, 0 missing \|"
                               r" NOT met: 1 of 81 corners with values over -10 dB \|")
        self.assertRegex(text, r"\| Termination resistance, fallback \|[^\n]+81 with values, 0 missing \|"
                               r" NOT met: 1 of 81 corners with values outside the window at 1 MHz \|")
        self.assertNotIn("## No simulation values", text)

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
