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
                 "hbt_wcs/1.320V/-40C", "hbt_wcs/1.320V/125C", "hbt_bcs/1.200V/-40C", "hbt_wcs/1.080V/125C"]
CTLE_CORNERS = ["hbt_wcs/1.320V/-40C", "hbt_bcs/1.320V/125C"]


def stats(values):
    n = len(values)
    if not n:
        return {"n": 0, "mean": None, "stddev": None, "min": None, "max": None}
    mean = sum(values) / n
    sd = (sum((v - mean) ** 2 for v in values) / (n - 1)) ** 0.5 if n > 1 else None
    return {"n": n, "errored": 0, "inconclusive": 0, "mean": mean, "stddev": sd, "min": min(values),
            "max": max(values), "quantiles": {"p1": min(values), "p50": mean, "p99": max(values)}}


def report(names, corners, samples, status_of, value_of):
    """A Monte Carlo report: `samples` per corner, one by_corner row per measurement."""
    limits = {name: 100e-12 if name.startswith("latch_t_regen_") else 1.32 for name in names}
    by_corner = {name: [] for name in names}
    units = []
    for cid in corners:
        values_by_card = {name: [] for name in names}
        errored = 0
        for k in range(samples):
            unit = cid + "/mc%d" % k
            st = status_of(cid, k)
            errored += st == "error"
            measurements = []
            for name in names:
                value = None if st == "error" else value_of(name, cid, k)
                card_status, margin = st, None
                if st != "error" and value is None:
                    card_status = "not_reached"
                if value is not None:
                    values_by_card[name].append(value)
                    margin = limits[name] - value
                    card_status = "fail" if margin < 0 else "pass"
                    if card_status == "fail":
                        st = "fail"
                measurements.append({"name": name, "value": value, "status": card_status, "margin": margin})
            units.append({"corner_id": unit, "status": st, "diagnostics": [], "measurements": measurements})
        for name, values in values_by_card.items():
            row = stats(values)
            by_corner[name].append(dict(row, corner_id=cid, errored=errored))
    meas = [{"name": n, "unit": "V", "status": "error", "limits": {"max": limits[n]}, "k_sigma": 3,
             "monte_carlo": dict(stats([value_of(n, c, j) for c in corners for j in range(samples)
                                        if status_of(c, j) != "error" and value_of(n, c, j) is not None]),
                                 by_corner=by_corner[n])}
            for n in names]
    env = {"engine_version": "47", "engine_host": "worker", "backend": {"resolved": "batch"},
           "monte_carlo": {"n": samples, "seed": 20261215, "vary": "mismatch", "quantiles": [1, 5, 50, 95, 99]},
           "remote": {"runner_compatibility": "match", "job_ids": ["a"],
                      "fleet": [{"client_klt_version": "c", "runner_klt_version": "r", "instance_type": "i"}],
                      "run": {"completed_units": len(units), "total_units": len(units)}}}
    counts = {status: sum(unit["status"] == status for unit in units) for status in ("pass", "fail", "error")}
    return {"status": "error" if counts["error"] else ("fail" if counts["fail"] else "pass"), "corner_count": len(units), "passed": counts["pass"], "failed": counts["fail"],
            "errored": counts["error"],
            "measurements": meas, "corners": units, "environment": env, "provenance": {}}


LATCH_NAMES = sum(LATCH_VC.values(), []) + ["latch_input_cm_v", "latch_t_regen_up_lo", "latch_t_regen_dn_lo",
                                            "latch_t_regen_up", "latch_t_regen_dn",
                                            "latch_q_max_v", "latch_xl_qs1_vce_max", "latch_xl_qh1_vbe_rev_max"]
CTLE_NAMES = CTLE_VC + ["ctle_hi_c7_xdh7_q1_vce_max", "ctle_hi_c7_xdh7_q1_vbe_rev_max"]


def render(lat, ctl, numerics_note=None):
    """Run the renderer on two reports; return (record text, summary)."""
    with tempfile.TemporaryDirectory() as scratch:
        d = Path(scratch)
        (d / "latch_regen_mc.report.json").write_text(json.dumps(lat))
        (d / "ctle_tran_mc.report.json").write_text(json.dumps(ctl))
        if numerics_note is not None:
            (d / "numerics-note.md").write_text(numerics_note)
        subprocess.run([sys.executable, "-I", str(TOOLS / "make_record_mc.py"), str(d)],
                       check=True, stdout=subprocess.DEVNULL)
        return (d / "record.md").read_text(), json.loads((d / "r3-mc-summary.json").read_text())


def bullet(text, start):
    """The verdict bullet that begins with `start`."""
    return next(line for line in text.splitlines() if line.startswith(start))


class RecordTest(unittest.TestCase):
    def test_ctle_exceedance_is_not_reported_as_a_pass(self):
        # One converged sample has a collector at 1.325 V: the verdict derives from it.
        ctl = report(CTLE_NAMES, CTLE_CORNERS, 6, lambda c, k: "pass",
                     lambda n, c, k: 1.325 if (k == 0 and n == CTLE_VC[0]) else 1.3167)
        lat = report(LATCH_NAMES, LATCH_CORNERS, 3, lambda c, k: "pass", lambda n, c, k: 1.2)
        text, summary = render(lat, ctl)
        line = bullet(text, "- **Driven CTLE")
        self.assertIn("R3 is not met", line)
        self.assertNotIn("within R3", line)
        self.assertIn("10 of 12 converged samples", line)     # 2 of 12: one per corner
        self.assertNotIn("12 of 12", line)
        self.assertEqual(summary["coverage"]["ctle_samples_over_1p32"], 2)

    def test_clean_latch_is_not_reported_as_a_failure(self):
        lat = report(LATCH_NAMES, LATCH_CORNERS, 3, lambda c, k: "pass", lambda n, c, k: 1.2)
        ctl = report(CTLE_NAMES, CTLE_CORNERS, 3, lambda c, k: "pass", lambda n, c, k: 1.3167)
        text, summary = render(lat, ctl)
        self.assertIn("within R3 at the campaign timestep", bullet(text, "- **Latch:"))
        self.assertNotIn("Latch: R3 is not met", text)
        self.assertIn("within R3 at the campaign timestep", bullet(text, "- **Driven CTLE"))
        self.assertEqual(summary["coverage"]["latch_violating_corners"], [])
        self.assertNotIn("non-zero", text)
        self.assertNotIn("singular_matrix", text)
        self.assertNotIn("Aborted samples in this run", text)

    def test_collector_verdict_discloses_time_basis_and_only_its_own_probe(self):
        lat = report(LATCH_NAMES, LATCH_CORNERS, 3, lambda c, k: "pass", lambda n, c, k: 1.325)
        ctl = report(CTLE_NAMES, CTLE_CORNERS, 3, lambda c, k: "pass", lambda n, c, k: 1.2)
        note = "This draw peaked at 130 ps during start-up."
        with_note, _ = render(lat, ctl, numerics_note=note)
        verdict = with_note.split("## Verdict")[1].split("## Provenance")[0]
        self.assertIn("whole transient, including start-up", verdict)
        self.assertIn(note, verdict)
        self.assertIn("R3 is not met by the whole-run readings", verdict)
        without_note, _ = render(lat, ctl)
        self.assertNotIn("130 ps", without_note)

    def test_single_survivor_preserves_observed_violations(self):
        cold = "hbt_wcs/1.320V/-40C"
        latch_card = LATCH_VC["latch"][0]
        clock_card = LATCH_VC["clk2"][0]

        def status(cid, k):
            return "error" if cid == cold and k else "pass"

        lat = report(LATCH_NAMES, LATCH_CORNERS, 3, status,
                     lambda n, c, k: 1.325 if c == cold and n in (latch_card, clock_card) else 1.2)
        ctl = report(CTLE_NAMES, CTLE_CORNERS, 1, lambda c, k: "pass",
                     lambda n, c, k: 1.325 if c == cold and n == CTLE_VC[0] else 1.3167)
        text, summary = render(lat, ctl)
        for start in ("- **Latch:", "- **Clock buffer:", "- **Driven CTLE"):
            with self.subTest(section=start):
                line = bullet(text, start)
                self.assertIn("R3 is not met", line)
                self.assertIn("1.32500 V (", line)
                self.assertIn(f"No complete 3-sigma window at {cold}", line)
        clock = summary["latch"][cold]["clk2"]
        self.assertIsNone(clock["mean_plus_3sigma"])
        self.assertEqual(clock["max"], 1.325)
        self.assertIn("| n/s (4/8) / 1.32500 |", text)
        self.assertEqual(summary["coverage"]["latch_violating_corners"], [cold])
        self.assertEqual(summary["coverage"]["ctle_samples_over_1p32"], 1)
        self.assertIsNone(summary["ctle"][cold]["mean_plus_3sigma"])
        self.assertEqual(summary["ctle"][cold]["max"], 1.325)

    def test_window_is_unavailable_at_missing_ctle_corner(self):
        cold, hot = CTLE_CORNERS
        lat = report(LATCH_NAMES, LATCH_CORNERS, 3, lambda c, k: "pass", lambda n, c, k: 1.2)
        ctl = report(CTLE_NAMES, CTLE_CORNERS, 3,
                     lambda c, k: "error" if c == cold else "pass", lambda n, c, k: 1.3167)
        text, summary = render(lat, ctl)
        line = bullet(text, "- **Driven CTLE")
        self.assertIn("R3 coverage is incomplete", line)
        self.assertIn(f"No complete 3-sigma window at {cold}", line)
        self.assertNotIn("within R3", line)
        self.assertIsNone(summary["ctle"][cold]["max"])
        self.assertAlmostEqual(summary["ctle"][hot]["mean_plus_3sigma"], 1.3167)

    def test_aborted_hot_latch_still_writes_both_artifacts(self):
        hot = "hbt_bcs/1.320V/125C"

        def latch_value(name, cid, k):
            if name == "latch_xl_qs1_vce_max":
                return None
            if name == "latch_xl_qh1_vbe_rev_max":
                return 0.0
            if name.startswith("latch_t_regen_"):
                return None
            return 1.2

        lat = report(LATCH_NAMES, LATCH_CORNERS, 3,
                     lambda c, k: "error" if c == hot else "pass", latch_value)
        ctl = report(CTLE_NAMES, CTLE_CORNERS, 3, lambda c, k: "error", lambda n, c, k: None)
        text, summary = render(lat, ctl)
        self.assertIn(f"| {hot} | 0.7417 | n/s | n/s | n/s | n/s |", text)
        self.assertIn("| Vce | n/s | n/s | n/s |", text)
        self.assertIn("| Reverse Vbe (signed) | 0.00000 | `latch_xl_qh1_vbe_rev_max` |", text)
        self.assertIn("Worst Vce over all devices and valid samples is n/s", text)
        self.assertIn("both crossings were available in 0 of 24 samples", text)
        self.assertNotIn("Largest observed delay", text)
        self.assertNotIn("xclk.xrlq1b.dt", text)
        self.assertIsNone(summary["latch"][hot]["input_cm_mean"])
        self.assertEqual(summary["latch"]["Vce"], {"max": None, "device": None})
        self.assertEqual(summary["latch"]["Reverse Vbe (signed)"]["max"], 0.0)
        self.assertEqual(summary["ctle"]["Vce"], {"max": None, "device": None})

    def test_floor_regeneration_reports_a_falling_only_failure_and_coverage(self):
        def latch_value(name, cid, k):
            if name == "latch_t_regen_dn_lo":
                return [125e-12, None, 25e-12][k]
            if name.startswith("latch_t_regen_"):
                return 25e-12
            return 1.2

        lat = report(LATCH_NAMES, LATCH_CORNERS, 3, lambda c, k: "pass", latch_value)
        ctl = report(CTLE_NAMES, CTLE_CORNERS, 3, lambda c, k: "pass", lambda n, c, k: 1.3167)
        text, _ = render(lat, ctl)
        line = bullet(text, "Floor level")
        self.assertIn("both crossings were available in 16 of 24 samples", line)
        self.assertIn("100 ps floor-level limit was exceeded in 8 samples", line)
        self.assertIn("125.00 ps (`latch_t_regen_dn_lo`", line)
        self.assertNotIn("met the 100 ps", line)

    def test_later_bit_crossing_counts_as_unreached_not_as_a_delay(self):
        cold = "hbt_bcs/1.200V/-40C"

        def latch_value(name, cid, k):
            if name.startswith("latch_t_regen_"):
                if cid == cold and name == "latch_t_regen_up":
                    return [498.661e-12, None, 90e-12][k]
                return 25e-12
            return 0.2495 if name == "latch_q_max_v" else 1.2

        lat = report(LATCH_NAMES, LATCH_CORNERS, 3, lambda c, k: "pass", latch_value)
        ctl = report(CTLE_NAMES, CTLE_CORNERS, 3, lambda c, k: "pass", lambda n, c, k: 1.3167)
        text, summary = render(lat, ctl)
        self.assertNotIn("regeneration missed the 100 ps", text)
        self.assertIn("2 of 24 converged samples do not reach it", text)
        self.assertIn("| %s | 3 | 2 | 0 | 2 | 0 | 0.2495 / 0.2495 / 0.2495 |" % cold, text)
        self.assertEqual(summary["decision_level"][cold]["either"], 2)

    def test_renders_verdict_tables_and_summary(self):
        latch_names = LATCH_NAMES

        def latch_status(cid, k):
            if cid == "hbt_typ/1.320V/-40C" or (cid == "hbt_wcs/1.320V/-40C" and k == 0):
                return "error"
            return "pass"

        def latch_value(n, cid, k):
            if n == "latch_xl_qs1_vc_max" and cid == "hbt_bcs/1.320V/125C":
                return [1.3180, 1.3184, 1.3203][k]
            if n == "clk_xclk_qq2a_vc_max" and cid == "hbt_wcs/1.320V/-40C":
                return 1.3087
            if n.startswith("latch_t_regen_"):
                if cid == "hbt_bcs/1.200V/-40C" and k == 0:
                    return {"latch_t_regen_up": 101e-12, "latch_t_regen_dn": 102e-12}.get(n, 25e-12)
                if cid == "hbt_wcs/1.080V/125C" and n == "latch_t_regen_dn":
                    return [100.489e-12, None, 0.0][k]
                return 25e-12
            return 1.2

        ctle_names = CTLE_NAMES
        lat = report(latch_names, LATCH_CORNERS, 3, latch_status, latch_value)
        ctl = report(ctle_names, CTLE_CORNERS, 3,
                     lambda c, k: "error" if c == "hbt_bcs/1.320V/125C" else "pass", lambda n, c, k: 1.3167)
        text, summary = render(lat, ctl)
        self.assertIn("Latch: R3 is not met", text)
        self.assertIn("**Latch coverage is incomplete**: no converged collector reading at hbt_typ/1.320V/-40C", text)
        self.assertIn("**1 of 3 samples exceed 1.320 V**", text)
        self.assertIn("mean + 3 sigma is **1.32", text)
        self.assertIn("| 0/18 | n/s (0/12) / n/s | n/s (0/12) / n/s |", text)
        self.assertIn("mV margin", text)
        self.assertIn("still unbounded", text)
        self.assertIn("1.30870 V (stage 2, hbt_wcs/1.320V/-40C, 2 samples)", text)
        self.assertIn("**Latch regeneration missed the 100 ps decision-level limit in 2 samples.**", text)
        self.assertIn("1 at hbt_bcs/1.200V/-40C (up to 102.000 ps)", text)
        self.assertIn("1 at hbt_wcs/1.080V/125C (up to 100.489 ps)", text)
        self.assertIn("| hbt_bcs/1.200V/-40C/mc0 | `latch_t_regen_up` | 101.000 | -1.000 |", text)
        self.assertIn("| hbt_bcs/1.200V/-40C/mc0 | `latch_t_regen_dn` | 102.000 | -2.000 |", text)
        self.assertNotIn("| hbt_wcs/1.080V/125C/mc1 |", text)
        self.assertNotIn("| hbt_wcs/1.080V/125C/mc2 |", text)
        self.assertIn("ideal-resistor study.\n\n| Corner | Ideal-resistor CM", text)
        self.assertIn("| hbt_bcs/1.320V/125C | n/s | n/s | n/s | n/s | n/s | n/s | 0/3 |", text)
        self.assertIn("| ['c'] | ['c'] |", text)
        row = summary["latch"]["hbt_bcs/1.320V/125C"]
        self.assertEqual(row["latch"]["over_1p32"], 1)
        self.assertAlmostEqual(row["latch"]["max"], 1.3203)
        self.assertIsNone(summary["latch"]["hbt_typ/1.320V/-40C"]["clk1"]["mean_plus_3sigma"])
        self.assertIsNone(summary["ctle"]["hbt_bcs/1.320V/125C"]["max"])


if __name__ == "__main__":
    unittest.main()
