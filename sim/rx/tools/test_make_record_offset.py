#!/usr/bin/env python3
"""Renderer regressions for #457. The single-draw fixtures are simulator output."""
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


def shift_threshold(measurement, volts):
    measurement["value"] += volts
    for bound in ("lo", "hi"):
        measurement["search"][bound] += volts


def sample(cid, k, readings, searches, reverse=False):
    measurements = []
    for name, v in readings.items():
        m = {"name": name, "value": v, "status": "pass"}
        if name in searches:
            first = mr.DN if reverse else mr.UP
            m["search"] = {"source": "Vd" if name == first else "Vd2", "iterations": 10, "lo": v - 5e-5, "hi": v + 5e-5, "converged": True}
        measurements.append(m)
    return {"corner_id": f"{cid}/mc{k}", "status": "pass", "measurements": measurements,
            "monte_carlo": {"sample_index": k, "seed": 1000 + k, "mismatch_seed": 2000 + k}}


def offset_values(stem, cid, k):
    u = (1 + 0.25 * ((7 * k) % 13 - 6)) * (3 if cid == SLOW else 1)
    d = u - 0.4 * (3 if cid == SLOW else 1)
    if stem in (mr.NOM, mr.NOM_REV):
        u, d = 0.5, 0.1
    if stem == mr.KA:
        u, d = u - 5, d - 5
    return {mr.UP: u / 1e3, mr.DN: d / 1e3, "latch_qcm_v": 0.9 + k / 1e4, "latch_diag_drive_error_v": 0.0,
            "latch_ckcm_v": 0.95, "latch_q_set_v": 0.28 if stem in (mr.REV, mr.NOM_REV) else -0.28, "latch_q_vd0_v": 0.1, "latch_input_cm_v": 0.7417}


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
                corners.append(sample(cid, k, readings, (mr.UP, mr.DN), reverse=stem in (mr.REV, mr.NOM_REV)))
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

    def shorten_run(self, stem, draws, typical_only=False):
        """Keep the archived request and report consistent with the submitted subset."""
        path = self.out / "inputs" / f"{stem}.request.json"
        req = json.loads(path.read_bytes())
        if typical_only:
            req["corners"]["units"] = req["corners"]["units"][:1]
        req["monte_carlo"]["n"] = draws
        save(path, req)
        report = self.report(stem)
        report["environment"]["monte_carlo"] = req["monte_carlo"]
        report["corners"] = [u for u in report["corners"] if u["monte_carlo"]["sample_index"] < draws
                             and (not typical_only or u["corner_id"].startswith(TYP + "/"))]
        save(self.report_path(stem), report)

    def render(self, qualified=False):
        # Each synthetic input mutation represents a separate submission.
        for name in ("record.md", "offset-summary.json"):
            (self.out / name).unlink(missing_ok=True)
        self.assertEqual(mr.main(["make_record_offset.py", self.out]), 0 if qualified else 1)
        summary = json.loads((self.out / "offset-summary.json").read_text())
        self.assertIs(summary["qualified"], qualified)
        self.assertEqual(summary["link"] is None, not qualified)
        return summary

    def test_existing_evidence_is_append_only(self):
        report = self.out / "record.md"
        summary = self.out / "offset-summary.json"
        report.write_text("Original run\n\nErratum\n")
        self.assertEqual(mr.main(["make_record_offset.py", self.out]), 1)
        self.assertEqual(report.read_text(), "Original run\n\nErratum\n")
        self.assertFalse(summary.exists())
        report.unlink()
        summary.write_text('{"withdrawal": {"reason": "write-order bias"}}')
        self.assertEqual(mr.main(["make_record_offset.py", self.out]), 1)
        self.assertIn("withdrawal", summary.read_text())
        self.assertFalse(report.exists())

    def test_control_verdict_names_the_invalid_source(self):
        path = self.out / "inputs/latch_offset_ka.request.json"
        request = json.loads(path.read_text())
        request["measurements"][1]["search"]["source"] = "Vd"
        save(path, request)
        self.render()
        lines = (self.out / "record.md").read_text().splitlines()
        verdict = next(line for line in lines if line.startswith("- Known answer"))
        self.assertIn("**FAILS**", verdict)
        self.assertIn("each prior state requires its own test source", verdict)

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
        self.assertEqual(s["controls"]["order_nominal"]["paired"], 6)
        self.assertEqual(s["controls"]["order_mismatch"]["paired"], 8)
        self.assertEqual((self.out / "record.md").read_text().count("**HOLDS**"), 5)

    def test_real_klt_report_and_submitted_search_bounds(self):
        # klt 0.10.0, ngspice 47, IHP v0.3.0. One typical draw, single-threaded.
        copyfile(PROBE, self.report_path(mr.POP))
        reqpath = self.out / "inputs/latch_offset.request.json"
        req = json.loads(reqpath.read_text())
        req["corners"]["units"] = req["corners"]["units"][:1]
        req["monte_carlo"]["n"] = 1
        req["options"]["threads_per_worker"] = 1
        save(reqpath, req)
        s = self.render()
        self.assertEqual(s["corners"][TYP]["n"], 1)
        self.assertEqual(s["corners"][TYP]["failed"], [])
        self.assertEqual(s["search"]["bracket_mv"], [-60, 60])
        self.assertEqual(s["search"]["tol_mv"], 0.2)
        self.assertEqual(s["corners"][TYP]["seeds"], [[0, 549638956, 1096481666]])

    def test_reviewed_known_answer_draw(self):
        # Replay of production draw 1 as a single typical unit in all three decks:
        # --debug, monte_carlo.seed_mode=sequential, seed=1445447597.
        # Keep the other draws synthetic. Re-simulated on the revised CTLE that
        # sets the data common mode (issue #475: 0.9352 V, was 0.9400 V).
        pair = json.loads((PROBE.parent / "latch-offset-known-answer-draw1.json").read_text())
        for stem, probe in pair.items():
            path = self.out / "inputs" / f"{stem}.request.json"
            self.assertEqual(probe["production_request_sha256"], mr.sha(path))
            deck = path.parent / json.loads(path.read_text())["netlist"]
            self.assertEqual(probe["netlist_sha256"], mr.sha(deck))
            rep = self.report(stem)
            rep["corners"][0] = probe["unit"]
            save(self.report_path(stem), rep)
        control = self.render(True)["controls"]["known_answer"]
        self.assertEqual(control["paired"], 8)
        self.assertAlmostEqual(control["max_abs_error_mv"], 0.078125)
        self.assertEqual(control["draw_fingerprint_max_dqcm_mv"], 0.0)

        # Substitute a different simulated die's fingerprint only. Even with
        # matching seed IDs and both correct threshold shifts, the pair fails.
        other = json.loads(PROBE.read_text())["corners"][0]
        ka = self.report(mr.KA)

        def fingerprint(unit):
            return next(m for m in unit["measurements"] if m["name"] == "latch_qcm_v")

        fingerprint(ka["corners"][0])["value"] = fingerprint(other)["value"]
        save(self.report_path(mr.KA), ka)
        wrong = self.render()["controls"]["known_answer"]
        self.assertEqual(wrong["paired"], control["paired"])
        self.assertEqual(wrong["max_abs_error_mv"], control["max_abs_error_mv"])
        self.assertGreater(wrong["draw_fingerprint_max_dqcm_mv"], 0.05)
        self.assertFalse(wrong["ok"])

    def test_missing_controls_or_population(self):
        for stem in (mr.NOM, mr.KA, mr.INDEP, mr.REV, mr.NOM_REV):
            self.report_path(stem).unlink()
        s = self.render()
        self.assertEqual(sum(c["n"] for c in s["corners"].values()), 128)
        self.assertFalse(any(c["ok"] for c in s["controls"].values()))
        self.report_path(mr.POP).unlink()
        self.assertIn("latch_offset: no report written", self.render()["diagnostics"])

    def test_missing_search_metadata_on_render(self):
        path = self.out / "inputs/latch_offset.request.json"
        original = path.read_bytes()
        for case in ("missing request on first render", "missing bracket", "missing resolution"):
            with self.subTest(case=case):
                if case.startswith("missing request"):
                    path.unlink()
                    diagnostic = path.name
                else:
                    req = json.loads(original)
                    del req["measurements"][0]["search"]["hi" if case == "missing bracket" else "tol"]
                    save(path, req)
                    diagnostic = mr.UP
                summary = self.render()
                self.assertIsNone(summary["search"]["bracket_mv"])
                self.assertIsNone(summary["search"]["tol_mv"])
                self.assertIn(diagnostic, " ".join(summary["diagnostics"]))
                md = (self.out / "record.md").read_text()
                self.assertIn("Unqualified for R8.", md)
                self.assertIn(diagnostic, md)
                self.assertIn("n/a mV", md)
                path.write_bytes(original)

    def test_debug_generation_expands_to_one_typical_draw_per_request(self):
        debug = self.out / "debug"
        gen_requests.main(["gen_requests.py", "--debug", str(debug)])
        for stem, total in zip(mr.STEMS, (128, 6, 8, 24, 8, 6), strict=True):
            with self.subTest(stem=stem):
                name = f"{stem}.request.json"
                full = json.loads((self.out / "inputs" / name).read_text())
                one = json.loads((debug / name).read_text())
                self.assertEqual(len(mr.request_sections(full)) * full["monte_carlo"]["n"], total)
                expected = full["corners"] if stem == mr.INDEP else {"units": full["corners"]["units"][:1]}
                self.assertEqual(one["corners"], expected)
                self.assertEqual(one["monte_carlo"], dict(full["monte_carlo"], n=1))
                corner = "hbt_typ/novdd/27C" if stem == mr.INDEP else TYP
                self.assertEqual(mr.request_sections(one), {corner: mr.request_sections(full)[corner]})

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
                    shift_threshold(ms, 0.002)
                save(self.report_path(mr.KA), rep)
                k = self.render()["controls"]["known_answer"]
                self.assertFalse(k["ok"])
                self.assertEqual(k["paired"], 8 if case in ("wrong shift", "wrong fingerprint") else 7)

    def test_detects_hysteresis_without_between_die_spread(self):
        for stem in (mr.POP, mr.KA, mr.REV):
            rep = self.report(stem)
            for unit in rep["corners"]:
                shift = -5 if stem == mr.KA else 0
                values = {mr.UP: (3 + shift) / 1e3, mr.DN: (2.5 + shift) / 1e3}
                unit["measurements"][:2] = sample(TYP, 0, values, values, reverse=stem == mr.REV)["measurements"]
            save(self.report_path(stem), rep)
        s = self.render()
        self.assertGreater(s["corners"][TYP]["pooled_mv"]["sigma"], 0)
        self.assertTrue(all(c["ok"] for c in s["controls"].values()))
        for direction in ("up_mv", "dn_mv"):
            self.assertIn(f"{direction} between-die sigma", " ".join(s["diagnostics"]))

    def test_reversed_order_requires_every_seed_matched_midpoint_and_opposite_write(self):
        # A passing forward negative control cannot detect a polarity-order bias.
        for stem, control in ((mr.NOM_REV, "order_nominal"), (mr.REV, "order_mismatch")):
            original = self.report(stem)
            for defect in ("order bias", "same write", "different die", "missing draw"):
                with self.subTest(stem=stem, defect=defect):
                    rep = self.report(stem)
                    unit = rep["corners"][-1]
                    if defect == "order bias":
                        for m in unit["measurements"]:
                            if "search" in m:
                                shift_threshold(m, 0.0003)
                    elif defect == "same write":
                        next(m for m in unit["measurements"] if m["name"] == "latch_q_set_v")["value"] = -0.28
                    elif defect == "different die":
                        unit["monte_carlo"]["mismatch_seed"] += 1000
                    else:
                        rep["corners"].pop()
                    save(self.report_path(stem), rep)
                    s = self.render()
                    self.assertTrue(s["controls"]["negative"]["ok"])
                    self.assertFalse(s["controls"][control]["ok"])
                    save(self.report_path(stem), original)

    def test_population_rejects_failed_first_write_outside_reversed_subset(self):
        cid = f"{TYP}/mc2"
        for value in (0.28, 0.0):
            with self.subTest(value=value):
                report = self.report(mr.POP)
                unit = next(u for u in report["corners"] if u["corner_id"] == cid)
                next(m for m in unit["measurements"] if m["name"] == "latch_q_set_v")["value"] = value
                save(self.report_path(mr.POP), report)
                summary = self.render()
                self.assertEqual(summary["corners"][TYP]["n"], 31)
                reason = summary["runs"][mr.POP]["failed"][cid][0]
                self.assertIn("expected a negative first-write state", reason)
                self.assertIn(f"{cid}: {reason}", (self.out / "record.md").read_text())

    def test_reversed_threshold_changes_cannot_cancel_in_the_midpoint(self):
        # A symmetric change in the two thresholds preserves their midpoint
        # but widens the within-die component of the sigma that R8 consumes.
        for stem, cid, control in ((mr.POP, SLOW, "order_mismatch"), (mr.NOM_REV, TYP, "order_nominal")):
            with self.subTest(control=control):
                path = self.report_path(stem)
                original = path.read_bytes()
                report = json.loads(original)
                draw = f"{cid}/mc1"
                unit = next(u for u in report["corners"] if u["corner_id"] == draw)
                for m in unit["measurements"]:
                    if "search" in m:
                        shift_threshold(m, 0.010 if m["name"] == mr.UP else -0.010)
                save(path, report)
                result = self.render()["controls"][control]
                self.assertAlmostEqual(result["max_abs_midpoint_change_mv"], 0)
                self.assertFalse(result["ok"])
                for direction in ("rising", "falling"):
                    self.assertIn(f"{draw} {direction}", (self.out / "record.md").read_text())
                path.write_bytes(original)

    def test_each_direction_has_an_inclusive_resolution_limit(self):
        original = self.report_path(mr.REV).read_bytes()
        for name in (mr.UP, mr.DN):
            for delta_mv in (0.2, 0.201):
                with self.subTest(direction=name, delta_mv=delta_mv):
                    report = json.loads(original)
                    reading = next(m for m in report["corners"][0]["measurements"] if m["name"] == name)
                    shift_threshold(reading, delta_mv / 1e3)
                    save(self.report_path(mr.REV), report)
                    result = self.render(qualified=delta_mv == 0.2)["controls"]["order_mismatch"]
                    self.assertAlmostEqual(result["max_abs_threshold_change_mv"], delta_mv)
                    self.assertAlmostEqual(result["max_abs_midpoint_change_mv"], delta_mv / 2)

    def test_coarser_searches_cannot_raise_the_order_tolerance(self):
        for stem in mr.STEMS:
            path = self.out / "inputs" / f"{stem}.request.json"
            req = json.loads(path.read_bytes())
            for m in req["measurements"]:
                if "search" in m:
                    m["search"]["tol"] = 0.4e-3
            save(path, req)
        self.assertIn("search resolution exceeds the production limit of 0.2 mV",
                      "\n".join(self.render()["diagnostics"]))

    def test_population_must_cover_the_production_grid(self):
        # Both submissions are internally complete. Shortening them together
        # must not let the typical corner stand in for the entire population.
        for stem, draws in ((mr.POP, 8), (mr.REV, 2)):
            self.shorten_run(stem, draws, typical_only=True)
        summary = self.render()
        self.assertEqual(summary["corners"][TYP]["n"], 8)
        self.assertEqual(summary["runs"][mr.POP]["failed"], {})
        diagnostics = "\n".join(summary["diagnostics"])
        self.assertIn(f"{TYP}: requested 8 draws, production requires 32", diagnostics)
        for cid in (SLOW, "hbt_bcs/1.080V/27C", "hbt_wcs/1.080V/-40C"):
            self.assertIn(f"{mr.POP}: missing production corner {cid}", diagnostics)

    def test_all_four_corners_still_need_32_draws_each(self):
        self.shorten_run(mr.POP, draws=31)
        summary = self.render()
        self.assertEqual(summary["runs"][mr.POP]["valid"], 124)
        self.assertEqual(summary["controls"]["order_mismatch"]["paired"], 8)
        self.assertEqual(summary["controls"]["order_mismatch"]["unpaired"], [])
        for cid in summary["corners"]:
            self.assertIn(f"{mr.POP}: {cid}: requested 31 draws, production requires 32", summary["diagnostics"])

    def test_shortened_reverse_requests_do_not_qualify(self):
        for stem, control in ((mr.NOM_REV, "order_nominal"), (mr.REV, "order_mismatch")):
            with self.subTest(stem=stem):
                path = self.out / "inputs" / f"{stem}.request.json"
                original_request = path.read_bytes()
                original_report = self.report_path(stem).read_bytes()
                omitted = [u["corner_id"] for u in self.report(stem)["corners"] if u["monte_carlo"]["sample_index"] != 0]
                self.shorten_run(stem, draws=1)

                summary = self.render()
                self.assertEqual(summary["runs"][stem]["failed"], {})
                self.assertFalse(summary["controls"][control]["ok"])
                self.assertCountEqual(summary["controls"][control]["unpaired"], omitted)
                self.assertIn(omitted[0], (self.out / "record.md").read_text())

                path.write_bytes(original_request)
                self.report_path(stem).write_bytes(original_report)

    def test_all_requests_agree_on_a_nonproduction_decision(self):
        paths = [self.out / "inputs" / f"{stem}.request.json"
                 for stem in (mr.POP, mr.NOM, mr.KA, mr.REV, mr.NOM_REV)]
        originals = {path: path.read_bytes() for path in paths}
        for field, replacement in (
            ("analysis", {"kind": "tran", "args": "2p 0.360n 0 0.5p"}),
            ("predicate", {"expr": "v(q) < 0", "at": "end"}),
            ("predicate", {"expr": "v(q) > 0"}),  # missing decision point
        ):
            with self.subTest(field=field, replacement=replacement):
                for path, original in originals.items():
                    request = json.loads(original)
                    for m in request["measurements"]:
                        if "search" in m:
                            m["search"][field] = replacement
                    save(path, request)
                summary = self.render()
                for path in paths:
                    stem = path.name.removesuffix(".request.json")
                    for name in (mr.UP, mr.DN):
                        self.assertTrue(any(f"{stem}: {name}: readout {field}" in error
                                            for error in summary["diagnostics"]))
                stop = "0.360n" if field == "analysis" else "0.495n"
                self.assertEqual(summary["search"]["readout"], {mr.UP: stop, mr.DN: stop})
                self.assertTrue(summary["controls"]["independence"]["ok"])
                for control in ("negative", "known_answer", "order_nominal", "order_mismatch"):
                    self.assertFalse(summary["controls"][control]["ok"])

    def test_duplicate_name_cannot_hide_an_earlier_search(self):
        path = self.out / "inputs" / f"{mr.KA}.request.json"
        request = json.loads(path.read_bytes())
        first = request["measurements"][0]
        duplicate = dict(first, search=dict(first["search"], predicate={"expr": "v(q) < 0", "at": "end"}))
        request["measurements"].insert(0, duplicate)
        save(path, request)
        self.assertIn(f"{mr.KA}: duplicate measurement name in threshold request", self.render()["diagnostics"])

    def test_method_reports_both_archived_readout_times(self):
        path = self.out / "inputs" / f"{mr.POP}.request.json"
        request = json.loads(path.read_text())
        request["measurements"][1]["search"]["analysis"]["args"] = "2p 1.095n 0 0.5p"
        save(path, request)
        summary = self.render()
        self.assertFalse(summary["controls"]["known_answer"]["ok"])
        self.assertTrue(summary["controls"]["negative"]["ok"])
        method = (self.out / "record.md").read_text().split("## Population")[0]
        self.assertIn("`0.495n` for the rising threshold", method)
        self.assertIn("`1.095n` for the falling threshold", method)

    def test_mismatched_read_time_and_unreversed_search_order_are_rejected(self):
        path = self.out / "inputs" / f"{mr.REV}.request.json"
        original = json.loads(path.read_text())
        for defect in ("late read", "forward order"):
            with self.subTest(defect=defect):
                r = json.loads(path.read_text())
                if defect == "late read":
                    r["measurements"][0]["search"]["analysis"]["args"] = "2p 1.095n 0 0.5p"
                else:
                    r["measurements"][:2] = reversed(r["measurements"][:2])
                save(path, r)
                s = self.render()
                self.assertFalse(s["controls"]["order_mismatch"]["ok"])
                self.assertIn("readout" if defect == "late read" else "search order", " ".join(s["diagnostics"]))
                save(path, original)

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
