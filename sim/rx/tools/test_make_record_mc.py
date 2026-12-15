"""Render the per-resistor Monte Carlo record from synthetic reports (issue #349)."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


TOOLS = Path(__file__).resolve().parent
LATCH_VC = {
    "latch": ["latch_xl_qs1_vc_max", "latch_xl_qh1_vc_max", "latch_xl_qs2_vc_max", "latch_xl_qh2_vc_max",
              "latch_xl_qts_vc_max", "latch_xl_qth_vc_max"],
    "clk1": ["clk_xclk_qi1a_vc_max", "clk_xclk_qi1b_vc_max", "clk_xclk_qq1a_vc_max", "clk_xclk_qq1b_vc_max"],
    "clk2": ["clk_xclk_qi2a_vc_max", "clk_xclk_qi2b_vc_max", "clk_xclk_qq2a_vc_max", "clk_xclk_qq2b_vc_max"],
}
CTLE_VC = ["ctle_hi_c7_xdh7_q1_vc_max", "ctle_hi_c7_xdh7_spa2_vc_max"]
LATCH_CORNERS = ["hbt_typ/1.320V/-40C", "hbt_typ/1.320V/27C", "hbt_typ/1.320V/125C", "hbt_bcs/1.320V/125C",
                 "hbt_wcs/1.320V/125C", "hbt_bcs/1.200V/-40C", "hbt_wcs/1.080V/125C"]
CTLE_CORNERS = ["hbt_wcs/1.320V/-40C", "hbt_bcs/1.320V/125C"]


def stats(values):
    n = len(values)
    mean = sum(values) / n
    sd = (sum((v - mean) ** 2 for v in values) / (n - 1)) ** 0.5 if n > 1 else None
    return {"n": n, "errored": 0, "inconclusive": 0, "mean": mean, "stddev": sd, "min": min(values),
            "max": max(values), "quantiles": {"p1": min(values), "p50": mean, "p99": max(values)}}


def report(names, corners, samples, status_of, value_of):
    """A Monte Carlo report: `samples` per corner, one by_corner row per measurement."""
    by_corner = {name: [] for name in names}
    units = []
    for cid in corners:
        for k in range(samples):
            unit = cid + "/mc%d" % k
            st = status_of(cid, k)
            row = {n: value_of(n, cid, k) for n in names}
            units.append({"corner_id": unit, "status": st, "diagnostics": [],
                          "measurements": [{"name": n, "value": None if st == "error" else v, "status": st}
                                           for n, v in row.items()]})
        for n in names:
            vals = [value_of(n, cid, j) for j in range(samples) if status_of(cid, j) != "error"]
            by_corner[n].append(dict(stats(vals) if vals else {"n": 0, "errored": samples, "mean": None,
                                                                "stddev": None, "max": None, "min": None,
                                                                "quantiles": {}}, corner_id=cid))
    meas = [{"name": n, "unit": "V", "status": "error", "limits": {"max": 1.32}, "k_sigma": 3,
             "monte_carlo": dict(stats([value_of(n, c, j) for c in corners for j in range(samples)
                                        if status_of(c, j) != "error"]), by_corner=by_corner[n])}
            for n in names]
    env = {"engine_version": "47", "engine_host": "worker", "backend": {"resolved": "batch"},
           "monte_carlo": {"n": samples, "seed": 20261215, "vary": "mismatch", "quantiles": [1, 5, 50, 95, 99]},
           "remote": {"runner_compatibility": "match", "job_ids": ["a"],
                      "fleet": [{"client_klt_version": "c", "runner_klt_version": "r", "instance_type": "i"}],
                      "run": {"completed_units": len(units), "total_units": len(units)}}}
    return {"status": "error", "corner_count": len(units), "passed": 0, "failed": 0, "errored": len(units),
            "measurements": meas, "corners": units, "environment": env, "provenance": {}}


class RecordTest(unittest.TestCase):
    def test_renders_verdict_tables_and_summary(self):
        latch_names = sum(LATCH_VC.values(), []) + ["latch_input_cm_v", "latch_t_regen_up_lo", "latch_t_regen_up",
                                                     "latch_t_regen_dn", "latch_xl_qs1_vce_max", "latch_xl_qh1_vbe_rev_max"]

        def latch_status(cid, k):
            return "error" if cid.endswith("/-40C") and "1.320V" in cid else "pass"

        def latch_value(n, cid, k):
            if n == "latch_xl_qs1_vc_max" and cid == "hbt_bcs/1.320V/125C":
                return [1.3180, 1.3184, 1.3203][k]
            return 1.2

        ctle_names = CTLE_VC + ["ctle_hi_c7_xdh7_q1_vce_max", "ctle_hi_c7_xdh7_q1_vbe_rev_max"]
        lat = report(latch_names, LATCH_CORNERS, 3, latch_status, latch_value)
        ctl = report(ctle_names, CTLE_CORNERS, 3, lambda c, k: "pass", lambda n, c, k: 1.3167)
        with tempfile.TemporaryDirectory() as scratch:
            d = Path(scratch)
            (d / "latch_regen_mc.report.json").write_text(json.dumps(lat))
            (d / "ctle_tran_mc.report.json").write_text(json.dumps(ctl))
            subprocess.run([sys.executable, "-I", str(TOOLS / "make_record_mc.py"), str(d)],
                           check=True, stdout=subprocess.DEVNULL)
            text = (d / "record.md").read_text()
            summary = json.loads((d / "r3-mc-summary.json").read_text())
        self.assertIn("**1 of 3 samples exceed 1.320 V**", text)
        self.assertIn("mean + 3 sigma is **1.32", text)
        self.assertIn("| 0/18 | not simulated (0/12) / n/s | not simulated (0/12) / n/s |", text)
        self.assertIn("mV margin", text)
        self.assertIn("still unbounded", text)
        self.assertIn("| ['c'] | ['c'] |", text)
        row = summary["latch"]["hbt_bcs/1.320V/125C"]
        self.assertEqual(row["latch"]["over_1p32"], 1)
        self.assertAlmostEqual(row["latch"]["max"], 1.3203)
        self.assertIsNone(summary["latch"]["hbt_typ/1.320V/-40C"]["clk1"]["mean_plus_3sigma"])


if __name__ == "__main__":
    unittest.main()
