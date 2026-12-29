"""Compare the R9 pad benches across a CTLE change, and the refusals that keep the comparison honest."""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

TOOLS = pathlib.Path(__file__).resolve().parent
PAD = ("pad_idiff_0p1g_a", "pad_idiff_5g_a")
SDD = ("r9_sdd11_max_to_5g_db", "r9_sdd11_5g_db")


def report(deck, ctle, rows):
    return {"status": "pass", "corners": [{"corner_id": cid, "status": "pass",
                                           "measurements": [{"name": n, "value": v} for n, v in zip(names, values)]}
                                          for cid, names, values in rows],
            "environment": {"netlist_closure": [{"path": deck[0], "sha256": deck[1]},
                                                {"path": "design/rx/netlists/ctle.spice", "sha256": ctle}]}}


class CompareR9(unittest.TestCase):
    def run_compare(self, old_pad, new_pad, old_sdd, new_sdd, output):
        with tempfile.TemporaryDirectory() as tmp:
            paths = []
            for name, rep in (("old_pad", old_pad), ("new_pad", new_pad), ("old_sdd", old_sdd), ("new_sdd", new_sdd)):
                p = pathlib.Path(tmp) / f"{name}.report.json"
                p.write_text(json.dumps(rep))
                paths.append(p)
            out = pathlib.Path(tmp) / output
            cmd = [sys.executable, "-I", str(TOOLS / "compare_r9.py"), *map(str, paths), "--output", str(out)]
            r = subprocess.run(cmd, capture_output=True, text=True)
            return r, (out.read_text() if out.exists() else None)

    def test_same_deck_and_corners_give_the_before_and_after_values(self):
        deck = ("sim/rx/pad_ac.sp", "a" * 64)
        sdeck = ("sim/rx/r9_sdd11.sp", "b" * 64)
        old = report(deck, "1" * 64, [("c1", PAD, (0.01, 0.02)), ("c2", PAD, (0.01, 0.025))])
        new = report(deck, "2" * 64, [("c2", PAD, (0.01, 0.0105)), ("c1", PAD, (0.01, 0.0106))])
        old_sdd = report(sdeck, "1" * 64, [("c1/params:r9_rscale=0.9", SDD, (-19.0, -19.0)),
                                           ("c1/params:r9_rscale=1.1", SDD, (-9.5, -9.5))])
        new_sdd = report(sdeck, "2" * 64, [("c1/params:r9_rscale=0.9", SDD, (-18.5, -18.5)),
                                           ("c1/params:r9_rscale=1.1", SDD, (-11.0, -11.0))])
        r, text = self.run_compare(old, new, old_sdd, new_sdd, "comparison.md")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("| c1 | 100.000 -> 100.000 | 50.000 -> 94.340 |", text)
        self.assertIn("| c2 | 100.000 -> 100.000 | 40.000 -> 95.238 |", text)
        self.assertIn("|Zdiff| at 5 GHz over 2 corners", text)
        self.assertIn("40.000-50.000 ohm -> 94.340-95.238 ohm", text)
        self.assertIn("inside the -10 dB target through 5 GHz: 1/2 -> 2/2", text)
        self.assertIn("worst -9.500 dB (c1/params:r9_rscale=1.1) -> -11.000 dB (c1/params:r9_rscale=1.1)", text)
        self.assertIn("| c1/params:r9_rscale=0.9 | -19.000 -> -18.500 | -19.000 -> -18.500 |", text)
        self.assertIn("| **all cases inside -10 dB** | **1/2 -> 2/2** | |", text)
        self.assertIn("1" * 64 + " (pre-#475 records) -> " + "2" * 64 + " (revised)", text)

    def test_a_changed_deck_is_refused(self):
        deck = ("sim/rx/pad_ac.sp", "a" * 64)
        sdeck = ("sim/rx/r9_sdd11.sp", "b" * 64)
        old = report(deck, "1" * 64, [("c1", PAD, (0.01, 0.02))])
        new = report(("sim/rx/pad_ac.sp", "c" * 64), "2" * 64, [("c1", PAD, (0.01, 0.02))])
        sdd = report(sdeck, "1" * 64, [("c1", SDD, (-19.0, -19.0))])
        r, text = self.run_compare(old, new, sdd, sdd, "comparison.md")
        self.assertEqual((r.returncode, text), (1, None))
        self.assertIn("the deck changed", r.stderr)

    def test_different_corner_sets_are_refused(self):
        deck = ("sim/rx/pad_ac.sp", "a" * 64)
        sdeck = ("sim/rx/r9_sdd11.sp", "b" * 64)
        old = report(deck, "1" * 64, [("c1", PAD, (0.01, 0.02)), ("c2", PAD, (0.01, 0.02))])
        new = report(deck, "2" * 64, [("c1", PAD, (0.01, 0.02))])
        sdd = report(sdeck, "1" * 64, [("c1", SDD, (-19.0, -19.0))])
        r, text = self.run_compare(old, new, sdd, sdd, "comparison.md")
        self.assertEqual((r.returncode, text), (1, None))
        self.assertIn("corner sets differ (2 vs 1 corners)", r.stderr)

    def test_an_existing_output_is_never_overwritten(self):
        deck = ("sim/rx/pad_ac.sp", "a" * 64)
        sdeck = ("sim/rx/r9_sdd11.sp", "b" * 64)
        pad = report(deck, "1" * 64, [("c1", PAD, (0.01, 0.02))])
        sdd = report(sdeck, "1" * 64, [("c1", SDD, (-19.0, -19.0))])
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "comparison.md"
            out.write_text("saved evidence\n")
            paths = [pathlib.Path(tmp) / f"{i}.report.json" for i in range(4)]
            for p, rep in zip(paths, (pad, pad, sdd, sdd)):
                p.write_text(json.dumps(rep))
            r = subprocess.run([sys.executable, "-I", str(TOOLS / "compare_r9.py"), *map(str, paths),
                                "--output", str(out)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertIn("already exists", r.stderr)
            self.assertEqual(out.read_text(), "saved evidence\n")


if __name__ == "__main__":
    unittest.main()
