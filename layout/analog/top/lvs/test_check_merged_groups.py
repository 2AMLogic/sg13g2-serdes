"""Negative controls for the saved-stream trace and its report comparison."""

import copy
import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

LVS = Path(__file__).resolve().parent
sys.path.insert(0, str(LVS))
from check_merged_groups import compare, kdb, parse_subckts, report_layout, trace_layout


class MergedGroupsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # The #388 controls exercise the pre-#405 stream's merged label groups.
        record = LVS.parent / "records/2026-12-11-t071750-69fc7eb"
        cls.report = json.loads((record / "lvs.json").read_text())
        cls.layout = kdb.Layout()
        cls.layout.read(str(report_layout(cls.report)))
        cls.ref = LVS / "serdes_analog_top.cir"
        cls.traced = trace_layout(cls.layout, parse_subckts(cls.ref))

    def test_committed_report(self):
        output = io.StringIO()
        with redirect_stdout(output):
            compare(self.report, self.traced)
        self.assertIn("49 label groups, 59 traced components", output.getvalue())

    def test_clock_pins_tied_within_each_latch(self):
        cir = self.ref.read_text().replace(
            "Xlat_d0 dp dn b0 b180", "Xlat_d0 dp dn b0 b0"
        )
        cir = cir.replace("Xlat_d180 dp dn b180 b0", "Xlat_d180 dp dn b180 b180")
        with TemporaryDirectory() as scratch:
            ref = Path(scratch) / "clocks.cir"
            ref.write_text(cir)
            with self.assertRaisesRegex(ValueError, r"Xrx/Xlat_d0\.clkn.*Xrx\.b0"):
                trace_layout(self.layout, parse_subckts(ref))

    def test_crossed_converter_inputs_with_identical_label_sets(self):
        circuits = parse_subckts(self.ref)
        calls = {card[0]: card for card in circuits["rx_top"]["devs"]}
        first, second = calls["Xlvl_d0"], calls["Xlvl_d180"]
        first[1], second[1] = second[1], first[1]
        with self.assertRaisesRegex(ValueError, r"Xrx/Xlvl_d0\.ip"):
            trace_layout(self.layout, circuits)

    def test_swapped_matched_references(self):
        report = copy.deepcopy(self.report)
        rows = {r["reference"]: r for r in report["net_correspondence"]}
        rows["TX_CKDP"]["reference"] = "TX_CKDN"
        rows["TX_CKDN"]["reference"] = "TX_CKDP"
        with (
            redirect_stdout(io.StringIO()),
            self.assertRaisesRegex(ValueError, "TX_CKDP, traced tx_ckdn"),
        ):
            compare(report, self.traced)

    def test_missing_repeated_row(self):
        report = copy.deepcopy(self.report)
        rows = report["mismatches"]
        rows.remove(
            next(row for row in rows if row["net"] and row["net"]["layout"] == "ip,qp")
        )
        with (
            redirect_stdout(io.StringIO()),
            self.assertRaisesRegex(ValueError, "ip,qp: 3 report rows for 4"),
        ):
            compare(report, self.traced)


if __name__ == "__main__":
    unittest.main()
