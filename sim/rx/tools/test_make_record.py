"""Render the R10 CTLE table from a saved record and synthetic CTLE AC reports in scratch records."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parent
REPO = TOOLS.parents[2]
SAVED = TOOLS.parent / "records" / "20261123-102613-14d2158"
REPORT = "ctle_ac.report.json"
SUMMARY = "- Corners meeting the first-look R10 check (c0 <= 1 dB, c7 >= 10 dB, monotonic): "
INPUTS = ("sim/tools/record_common.py", "sim/pdk.json", "layout/toolchain.json",
          "sim/rx/latch_regen.request.json", "sim/rx/ctle_tran.sp")
LADDER = (0.0, 1.5, 3.0, 4.5, 6.0, 7.5, 9.0, 10.5)
FAILING = (1.5, 3.0, 2.0, 4.5, 6.0, 7.5, 9.0, 9.5)


def render(record, report):
    """record.md make_record.py writes for a scratch copy of `record` (None: exit codes only)
    holding `report` as its CTLE AC report (None: no report)."""
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        for rel in INPUTS:
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO / rel, root / rel)
        out = root / "sim" / "rx" / "records" / "record"
        if record is None:
            out.mkdir(parents=True)
            (out / "exit-codes.txt").write_text("ctle_ac exit=0\n")
        else:
            shutil.copytree(record, out)
        if report is not None:
            (out / REPORT).write_text(json.dumps(report))
        subprocess.run([sys.executable, "-I", str(TOOLS / "make_record.py"), str(out)],
                       check=True, stdout=subprocess.DEVNULL)
        return (out / "record.md").read_text()


def corner(cid, peaks, absent=(), null=()):
    """A CTLE AC corner peaking `peaks[k]` dB at code k: gain -10 dB at 0.1 GHz, -10 dB plus
    half the peaking at 2.5 GHz and -10 dB plus the peaking at 5 GHz. The measurement
    `ctle_c<k>_<tag>_db` is absent for each name in `absent` and carries a null value for
    each name in `null`."""
    ms = []
    for k, p in enumerate(peaks):
        for tag, v in (("g0p1g", -10.0), ("g2p5g", -10.0 + p / 2), ("g5g", -10.0 + p)):
            name = "ctle_c%d_%s_db" % (k, tag)
            if name not in absent:
                ms.append({"name": name, "value": None if name in null else v, "unit": "dB", "status": "pass"})
    return {"corner_id": cid, "status": "pass", "measurements": ms}


def report(*corners):
    return {"status": "pass", "passed": len(corners), "corner_count": len(corners), "errored": 0,
            "environment": {}, "corners": list(corners)}


def graded(text):
    """{corner_id: check} over the rows of the CTLE AC table."""
    section = text.split("## CTLE AC response", 1)[1].split("\n## ", 1)[0]
    rows = {}
    for line in section.splitlines():
        cells = line.split("|")[1:-1]
        if len(cells) == 12 and cells[0].strip() not in ("corner", "---"):
            rows[cells[0].strip()] = cells[-1].strip()
    return rows


def total(text):
    """(met, graded) counts of the R10 summary bullet."""
    met, of = text.split(SUMMARY, 1)[1].split(".", 1)[0].split(" of ")
    return int(met), int(of)


class RecordTest(unittest.TestCase):
    def assert_total_counts_table(self, text):
        rows = graded(text)
        self.assertEqual(total(text), (sum(c == "ok" for c in rows.values()), len(rows)))

    def test_saved_grid(self):
        text = render(SAVED, None)
        self.assertEqual(total(text), (13, 27))
        self.assertEqual(graded(text)["hbt_wcs/1.080V/-40C"], "c0 > 1 dB; c7 < 10 dB")
        self.assert_total_counts_table(text)

    def test_grading(self):
        text = render(None, report(
            corner("ladder", LADDER),
            corner("endpoints", (1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 10.0)),
            corner("equal-steps", (0.5, 2.0, 2.0, 4.0, 6.0, 8.0, 9.0, 10.0)),
            corner("c0-high", (1.01, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 10.0)),
            corner("c7-low", (0.5, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 9.99)),
            corner("decreasing", (0.5, 3.0, 2.0, 4.5, 6.0, 7.5, 9.0, 10.5)),
            corner("all-three", FAILING),
            corner("absent", LADDER, absent=("ctle_c3_g5g_db",)),
            corner("null", LADDER, null=("ctle_c5_g0p1g_db", "ctle_c6_g5g_db")),
            corner("absent-and-failing", FAILING, null=("ctle_c0_g5g_db",)),
        ))
        self.assertEqual(graded(text), {
            "ladder": "ok", "endpoints": "ok", "equal-steps": "ok",
            "c0-high": "c0 > 1 dB", "c7-low": "c7 < 10 dB", "decreasing": "not monotonic",
            "all-three": "c0 > 1 dB; c7 < 10 dB; not monotonic",
            "absent": "no data", "null": "no data", "absent-and-failing": "no data"})
        self.assertIn("| absent | 0.00 | 1.50 | 3.00 | n/a | 6.00 | 7.50 | 9.00 | 10.50 |"
                      " -10.00 / -10.00 | 0.50 | no data |", text)
        self.assertEqual(total(text), (3, 10))
        self.assert_total_counts_table(text)

    def test_empty_grid(self):
        text = render(None, report())
        self.assertEqual(graded(text), {})
        self.assertEqual(total(text), (0, 0))

    def test_no_report(self):
        text = render(None, None)
        self.assertIn("### ctle_ac", text)
        self.assertNotIn("## CTLE AC response", text)
        self.assertNotIn(SUMMARY, text)


if __name__ == "__main__":
    unittest.main()
