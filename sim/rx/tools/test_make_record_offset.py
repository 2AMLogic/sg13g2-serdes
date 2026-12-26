#!/usr/bin/env python3
"""Renderer regressions for #457. Only the single-draw format fixture is simulator output."""
import json
import math
from pathlib import Path
import random
from shutil import copyfile
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_requests  # noqa: E402
import make_record_offset as mr  # noqa: E402

TYP = "hbt_typ/1.200V/27C"
SLOW = "hbt_wcs/1.200V/-40C"
PROBE = HERE / "fixtures/latch-offset-klt-0.10.0.json"


def save(path, data):
    path.write_text(json.dumps(data))


def sample(cid, k, readings, searches):
    measurements = []
    for name, v in readings.items():
        m = {"name": name, "value": v, "status": "pass"}
        if name in searches:
            m["search"] = {"source": "Vd", "iterations": 10, "lo": v - 5e-5, "hi": v + 5e-5, "converged": True}
        measurements.append(m)
    return {"corner_id": f"{cid}/mc{k}", "status": "pass", "measurements": measurements,
            "monte_carlo": {"sample_index": k, "seed": 1000 + k, "mismatch_seed": 2000 + k}}


def offset_values(stem, cid, k):
    u = (1 + 0.25 * ((7 * k) % 13 - 6)) * (3 if cid == SLOW else 1)
    d = u - 0.4 * (3 if cid == SLOW else 1)
    if stem == mr.NOM:
        u, d = 0.5, 0.1
    if stem == mr.KA:
        u, d = u - 5, d - 5
    return {mr.UP: u / 1e3, mr.DN: d / 1e3, "latch_qcm_v": 0.9 + k / 1e4,
            "latch_ckcm_v": 0.95, "latch_q_set_v": -0.28, "latch_q_vd0_v": 0.1, "latch_input_cm_v": 0.7417}


def build(out):
    inputs = out / "inputs"
    gen_requests.stage_offset_inputs(inputs)
    for stem in mr.STEMS:
        req = json.loads((inputs / f"{stem}.request.json").read_text())
        deck = inputs / req["netlist"]
        corners = []
        for cid in mr.request_sections(req):
            for k in range(req["monte_carlo"]["n"]):
                if stem == mr.INDEP:
                    rng = random.Random(7919 * k)
                    readings = {f"hbt_indep_ic{i}": -rng.gauss(1e-3, 1e-4) for i in range(1, 5)}
                else:
                    readings = offset_values(stem, cid, k)
                corners.append(sample(cid, k, readings, (mr.UP, mr.DN)))
        save(out / f"{stem}.report.json",
             {"status": "pass", "corners": corners, "environment": {"netlist_sha256": mr.sha(deck),
              "monte_carlo": req["monte_carlo"], "engine_version": "47"}})


class OffsetRecordTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name)
        build(self.out)

    def report_path(self, stem):
        return self.out / f"{stem}.report.json"

    def report(self, stem):
        return json.loads(self.report_path(stem).read_text())

    def render(self, qualified=False):
        self.assertEqual(mr.main(["make_record_offset.py", self.out]), 0 if qualified else 1)
        summary = json.loads((self.out / "offset-summary.json").read_text())
        self.assertIs(summary["qualified"], qualified)
        self.assertEqual(summary["link"] is None, not qualified)
        return summary

    def test_all_controls_and_widest_corner(self):
        s = self.render(True)
        typ, slow = s["corners"][TYP], s["corners"][SLOW]
        self.assertEqual(len(s["corners"]), 4)
        self.assertEqual(typ["n"], 32)
        self.assertEqual(typ["pooled_mv"]["n_dies"], 32)
        self.assertAlmostEqual(typ["hysteresis_mv"]["mean"], 0.4)
        self.assertAlmostEqual(slow["pooled_mv"]["sigma"], 3 * typ["pooled_mv"]["sigma"])
        self.assertEqual(s["link"]["default_corner"], SLOW)
        self.assertEqual(s["controls"]["known_answer"]["paired"], 8)
        self.assertEqual(s["controls"]["independence"]["n"], 24)
        self.assertEqual((self.out / "record.md").read_text().count("**HOLDS**"), 3)

    def test_real_klt_report_and_submitted_search_bounds(self):
        # klt 0.10.0, ngspice 47, IHP v0.3.0. The only request edits for this
        # format probe were corners.units[:1] and monte_carlo.n=1. No grid fit.
        copyfile(PROBE, self.report_path(mr.POP))
        reqpath = self.out / "inputs/latch_offset.request.json"
        req = json.loads(reqpath.read_text())
        req["corners"]["units"] = req["corners"]["units"][:1]
        req["monte_carlo"]["n"] = 1
        save(reqpath, req)
        s = self.render()
        self.assertEqual(s["corners"][TYP]["n"], 1)
        self.assertEqual(s["corners"][TYP]["failed"], [])
        self.assertEqual(s["search"]["bracket_mv"], [-60, 60])
        self.assertEqual(s["search"]["tol_mv"], 0.2)
        self.assertEqual(s["corners"][TYP]["seeds"], [[0, 549638956, 1096481666]])

    def test_missing_controls_or_population(self):
        for stem in (mr.NOM, mr.KA, mr.INDEP):
            self.report_path(stem).unlink()
        s = self.render()
        self.assertEqual(sum(c["n"] for c in s["corners"].values()), 128)
        self.assertFalse(any(c["ok"] for c in s["controls"].values()))
        self.report_path(mr.POP).unlink()
        self.assertIn("latch_offset: no report written", self.render()["diagnostics"])

    def test_failed_numeric_draws_and_failed_searches(self):
        rep = self.report(mr.POP)
        for unit in rep["corners"]:
            unit["status"] = "error"
        # Even when the other returned numbers are plausible, both searches must pass.
        for j in range(3):
            rep["corners"][j]["status"] = "pass"
        rep["corners"][0]["measurements"][0]["search"]["converged"] = False
        rep["corners"][1]["measurements"][1]["status"] = "error"
        rep["corners"][2]["measurements"][0]["search"]["hi"] = 0.06
        save(self.report_path(mr.POP), rep)
        s = self.render()
        self.assertEqual(sum(c["n"] for c in s["corners"].values()), 0)
        self.assertEqual(len(s["runs"][mr.POP]["failed"]), 128)
        self.assertEqual(s["corners"][TYP]["pooled_mv"]["ci95_mean"], None)

    def test_incomplete_or_duplicate_population_and_controls(self):
        for stem in mr.STEMS:
            rep = self.report(stem)
            rep["corners"] = [rep["corners"][0]] * len(rep["corners"])
            save(self.report_path(stem), rep)
        s = self.render()
        self.assertFalse(any(c["ok"] for c in s["controls"].values()))
        self.assertEqual(s["corners"][TYP]["n"], 1)
        self.assertIn("duplicate unit", " ".join(s["diagnostics"]))

    def test_seeds_fingerprint_and_known_answer(self):
        original = self.report(mr.KA)
        for case in ("seed", "mismatch_seed", "missing seed", "missing fingerprint", "wrong fingerprint", "wrong shift"):
            with self.subTest(case=case):
                rep = json.loads(json.dumps(original))
                unit = rep["corners"][0]
                if case in ("seed", "mismatch_seed"):
                    unit["monte_carlo"][case] += 321
                elif case == "missing seed":
                    del unit["monte_carlo"]["mismatch_seed"]
                elif case == "missing fingerprint":
                    unit["measurements"] = [m for m in unit["measurements"] if m["name"] != "latch_qcm_v"]
                elif case == "wrong fingerprint":
                    next(m for m in unit["measurements"] if m["name"] == "latch_qcm_v")["value"] += 0.001
                else:
                    ms = unit["measurements"][0]
                    ms["value"] += 0.002
                    for bound in ("lo", "hi"):
                        ms["search"][bound] += 0.002
                save(self.report_path(mr.KA), rep)
                k = self.render()["controls"]["known_answer"]
                self.assertFalse(k["ok"])
                self.assertEqual(k["paired"], 8 if case in ("wrong shift", "wrong fingerprint") else 7)

    def test_detects_hysteresis_without_between_die_spread(self):
        for stem in (mr.POP, mr.KA):
            rep = self.report(stem)
            for unit in rep["corners"]:
                shift = -5 if stem == mr.KA else 0
                values = {mr.UP: (3 + shift) / 1e3, mr.DN: (2.5 + shift) / 1e3}
                unit["measurements"][:2] = sample(TYP, 0, values, values)["measurements"]
            save(self.report_path(stem), rep)
        s = self.render()
        self.assertGreater(s["corners"][TYP]["pooled_mv"]["sigma"], 0)
        self.assertTrue(all(c["ok"] for c in s["controls"].values()))
        for direction in ("up_mv", "dn_mv"):
            self.assertIn(f"{direction} between-die sigma", " ".join(s["diagnostics"]))

    def test_independence_control_rejects_degenerate_currents(self):
        rep = self.report(mr.INDEP)
        for kind in ("shared", "constant", "zero"):
            with self.subTest(kind=kind):
                for unit in rep["corners"]:
                    x = unit["measurements"][0]["value"] if kind == "shared" else float(kind == "constant")
                    for m in unit["measurements"]:
                        m["value"] = x
                save(self.report_path(mr.INDEP), rep)
                self.assertFalse(self.render()["controls"]["independence"]["ok"])

    def test_record_identity_survives_checkout_changes_and_rejects_mixed_inputs(self):
        original = self.render(True)
        changed = self.out / "another-checkout"
        netlists = changed / "design/rx/netlists"
        netlists.mkdir(parents=True)
        for name in ("ctle.spice", "clk_buf_quad.spice", "latch_cml.spice"):
            copyfile(Path(gen_requests.NET) / name, netlists / name)
        other_latch = netlists / "latch_cml.spice"
        other_latch.write_text(other_latch.read_text().replace("Nx=2", "Nx=3"))
        with patch.object(mr, "REPO", changed), patch.object(gen_requests, "NET", str(netlists)):
            # An identical archived run still describes its original latch.
            self.assertEqual(original, self.render(True))
            # A new submission cannot use the old generated decks with this latch.
            with self.assertRaisesRegex(ValueError, "latch_offset.sp is stale"):
                gen_requests.stage_offset_inputs(self.out / "stale-inputs")
        inputs = self.out / "inputs"
        latch = inputs / "latch_cml.spice"
        latch.write_text(latch.read_text().replace("Nx=2", "Nx=3"))
        self.assertIn("does not identify the archived canonical latch", " ".join(self.render()["diagnostics"]))
        deck = inputs / "latch_offset.sp"
        deck.write_text(deck.read_text().replace(original["latch_netlist_sha256"], mr.sha(latch)))
        self.assertIn("report netlist SHA-256 differs", " ".join(self.render()["diagnostics"]))

    def test_paired_confidence_uses_independent_dies(self):
        dies = list(range(32))
        marginal = mr.stats(dies)
        pooled = mr.paired_stats(dies, dies)
        self.assertEqual(pooled["ci95_mean"], marginal["ci95_mean"])
        self.assertAlmostEqual(pooled["sigma"], marginal["sigma"])
        self.assertLess(pooled["ci95_sigma"][0], pooled["sigma"])
        self.assertGreater(pooled["ci95_sigma"][1], pooled["sigma"])
        # Widening the two prior states by a fixed amount adds within-die
        # variance without buying any extra precision on the population mean.
        shifted = mr.paired_stats([x + 4 for x in dies], [x - 4 for x in dies])
        self.assertEqual(shifted["ci95_mean"], pooled["ci95_mean"])
        self.assertAlmostEqual(shifted["sigma"], math.sqrt(marginal["sigma"]**2 + 16))


if __name__ == "__main__":
    unittest.main()
