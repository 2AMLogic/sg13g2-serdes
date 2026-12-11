"""Replay the foundry resistor check on a localized assembly and its RX source."""

import csv
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

RX = Path(__file__).resolve().parent
RECORD = RX.parent / "top/records/2026-12-11-t100504-fc4b089"


@unittest.skipUnless(os.environ.get("PDK_ROOT"), "source scripts/env.sh for foundry extraction")
class ResistorStreamTest(unittest.TestCase):
    def test_assembly_matches_source_core(self):
        sources = json.loads((RECORD / "summary.json").read_text())["sources"]
        core = next(source["stream"] for source in sources if "ctle" in source["top_cells"])

        def read_rows(stream):
            result = subprocess.run(
                [sys.executable, "-I", RX / "check_resistors.py", stream],
                text=True, capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr[-3000:])
            return list(csv.DictReader(result.stdout.splitlines()))

        assembled = read_rows(RECORD / "serdes_analog_top.gds")
        self.assertEqual(len(assembled), 30)
        self.assertEqual(assembled, read_rows(RX.parents[2] / core))


if __name__ == "__main__":
    unittest.main()
