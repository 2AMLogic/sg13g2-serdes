"""Regression tests for the differential probe and the R9 control verdict."""
from copy import deepcopy
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_requests import rppd_requests
from rppd_checks import (complete_population, control_detected, loaded_r3_digest, matches_circuit,
                         matches_submission, on_drawing_grid, request_digest, single_leg_check,
                         single_leg_expectation, window_edges)


class RppdChecks(unittest.TestCase):
    def test_receipt_binds_sections_even_when_process_name_is_unchanged(self):
        cases = rppd_requests()
        for name, index, changed in (("pad_ac_rppd_stat", 0, "res_typ"),
                                     ("pad_ac_rppd_p11win", 1, "hbt_wcs")):
            with self.subTest(name=name):
                expected = cases[name][1]
                expected["netlist"] = "../../" + expected["netlist"]
                submitted = deepcopy(expected)
                deck, ctle = "a" * 64, "b" * 64
                env = {"backend": {"resolved": "batch"}, "remote": {"job_id": "one", "state": "done"},
                       "netlist_sha256": deck, "netlist_closure": [{"sha256": deck}, {"sha256": ctle}]}
                report = {"environment": env, "corner_count": 1, "corners": [{}]}
                receipt = {"job_id": "one", "state": "done", "unit_count": 1, "netlist_sha256": deck,
                           "netlist_closure": [{"sha256": ctle}], "request_sha256": request_digest(submitted)}
                self.assertTrue(matches_submission(report, submitted, expected, receipt))
                self.assertFalse(matches_submission(report, submitted, expected, receipt | {"job_id": "two"}))
                self.assertFalse(matches_submission(report, submitted, expected, receipt | {"unit_count": 2}))
                self.assertFalse(matches_submission(report, submitted, expected, receipt | {"netlist_closure": []}))
                submitted["corners"]["process"][0]["sections"][index]["section"] = changed
                self.assertFalse(matches_submission(report, submitted, expected, receipt))
                # A matching receipt for the changed job still fails the production request check.
                receipt["request_sha256"] = request_digest(submitted)
                self.assertFalse(matches_submission(report, submitted, expected, receipt))
                self.assertFalse(matches_submission(report, expected, expected, receipt))

    def test_renderer_preserves_published_record_with_or_without_errata(self):
        with tempfile.TemporaryDirectory() as tmp:
            record = Path(tmp) / "record.md"
            for name in ("make_record_rppd.py", "make_record_rppd_window.py"):
                renderer = Path(__file__).with_name(name)
                for original in (b"# Published grid\n90.041 ohm\n", b"# Published grid\n## Erratum\n"):
                    with self.subTest(renderer=name, record=original):
                        record.write_bytes(original)
                        result = subprocess.run([sys.executable, "-I", renderer, tmp], capture_output=True)
                        self.assertNotEqual(result.returncode, 0)
                        self.assertIn(b"refusing to overwrite", result.stderr)
                        self.assertEqual(record.read_bytes(), original)

    def test_control_shares_the_population_probe_and_only_faults_negative_leg(self):
        cases = rppd_requests()
        body, req = cases["pad_ac_rppd_control"]
        stat_body, stat_req = cases["pad_ac_rppd_stat"]
        def without_comments(deck):
            return [line for line in deck.splitlines() if not line.startswith("*")]

        self.assertIn("XRtn padn vcm 0 rppd w=2u l=0.505u m=1 b=0", body)
        self.assertEqual(without_comments(body.replace("m=1 b=0", "m=2 b=0")),
                         without_comments(stat_body))
        grade = req["measurements"][0]
        self.assertIn("vm(idf)", grade["spice"])
        self.assertEqual(grade, stat_req["measurements"][0])
        self.assertEqual(grade, cases["pad_ac_rppd_mm"][1]["measurements"][0])
        self.assertNotIn("monte_carlo", req)
        self.assertEqual(req["corners"]["temperature_c"], [125])

    def test_every_termination_leg_is_drawn_on_the_5_nm_grid(self):
        # Issue #302: 0.5015 um sat between grid points. Its neighbours are legal.
        self.assertFalse(on_drawing_grid(0.5015))
        for legal in (0.5, 0.505, 2.0):
            self.assertTrue(on_drawing_grid(legal), legal)
        cases = rppd_requests()
        self.assertEqual(sorted(cases), ["pad_ac_rppd", "pad_ac_rppd_control", "pad_ac_rppd_mm",
                                         "pad_ac_rppd_p11win", "pad_ac_rppd_stat"])
        for name, (deck, _) in cases.items():
            legs = [line for line in deck.splitlines() if re.match(r"XRt[pn] ", line)]
            self.assertEqual(len(legs), 2, name)
            for leg in legs:
                with self.subTest(name=name, leg=leg):
                    width, length = re.search(r" rppd w=(\S+)u l=(\S+)u m=\d ", leg).groups()
                    self.assertTrue(on_drawing_grid(float(width)))
                    self.assertTrue(on_drawing_grid(float(length)))
                    self.assertEqual(length, "0.505")

    def test_control_requires_measured_high_side_failure_and_nominal_positive_probe(self):
        diff = {"name": "pad_idiff_0p1g_a", "value": 1/130, "status": "fail"}
        pos = {"name": "positive_pad_current_a", "value": 1/98}
        report = {"status": "fail", "errored": 0, "corners": [{"measurements": [diff, pos]}]}
        self.assertTrue(control_detected(report))
        for field, value in (("value", 1/85), ("value", 1/98), ("value", None), ("status", "pass")):
            with self.subTest(field=field, value=value):
                original = diff[field]
                diff[field] = value
                self.assertFalse(control_detected(report))
                diff[field] = original
        pos["value"] = 1/130
        self.assertFalse(control_detected(report))
        pos["value"] = 1/98
        report["errored"] = 1
        self.assertFalse(control_detected(report))

    def test_one_case_or_duplicate_draw_cannot_stand_in_for_a_population(self):
        request = {"monte_carlo": {"n": 2, "seed": 7, "vary": "mismatch"},
                   "corners": {"process": [{"name": "res_typ_mismatch"}], "temperature_c": [125],
                               "params": {"p11x": [0, 1]}}}
        corners = [{"process": "res_typ_mismatch", "temperature_c": 125, "supply_v": {},
                    "params": {"p11x": edge}, "monte_carlo": {"sample_index": i}}
                   for edge in (0, 1) for i in range(2)]
        report = {"environment": {"monte_carlo": request["monte_carlo"].copy()},
                  "errored": 0, "corners": corners}
        self.assertTrue(complete_population(report, request))
        report["corners"] = corners[:1]
        self.assertFalse(complete_population(report, request))
        report["corners"] = corners[:3] + corners[:1]
        self.assertFalse(complete_population(report, request))
        report["corners"] = corners
        report["environment"]["monte_carlo"]["seed"] += 1
        self.assertFalse(complete_population(report, request))

    def test_global_draw_must_match_all_requested_coordinates(self):
        records = Path(__file__).resolve().parents[1] / "records"
        run = records / "20261229-030918-3f89b4b5-rppd-mc-check" / "one-case"
        request = json.loads((run / "pad_ac_rppd_stat.request.json").read_text())
        report = json.loads((run / "pad_ac_rppd_stat.report.json").read_text())
        self.assertTrue(complete_population(report, request))
        original = report["corners"][0]
        for change in ({"temperature_c": 27}, {"process": "res_typ"},
                       {"supply_v": {"vdd": 1.08}}, {"params": {"extra": 1}},
                       {"options": {"gmin": 0.01}}):
            with self.subTest(change=change):
                report["corners"] = [original | change]
                self.assertFalse(complete_population(report, request))

    def test_deterministic_grid_requires_each_requested_supply_and_temperature(self):
        rx = Path(__file__).resolve().parents[1]
        archive = rx / "records" / "20261207-070856-adfe6f6-rppd-corners"
        request = json.loads((rx / "pad_ac_rppd.request.json").read_text())
        report = json.loads((archive / "pad_ac_rppd.report.json").read_text())
        self.assertTrue(complete_population(report, request))
        report["corners"][0]["supply_v"] = {"vdd": 1.3}
        self.assertFalse(complete_population(report, request))

    def test_changed_ctle_invalidates_an_otherwise_matching_deck(self):
        circuit = {"sim/rx/pad_ac_rppd_mm.sp": "a" * 64, "design/rx/netlists/ctle.spice": "b" * 64}
        env = {"netlist_closure": [{"scope": "repo", "path": path, "sha256": digest}
                                   for path, digest in circuit.items()]}
        self.assertTrue(matches_circuit(env, circuit))
        circuit["design/rx/netlists/ctle.spice"] = "c" * 64
        self.assertFalse(matches_circuit(env, circuit))

    def test_mismatch_ammeter_reads_only_the_positive_resistor_branch(self):
        deck, req = rppd_requests()["pad_ac_rppd_mm"]
        self.assertIn("Vleg padp rtp_sense 0", deck)
        self.assertIn("XRtp rtp_sense vcm 0 rppd", deck)
        self.assertEqual(sum("rtp_sense" in line for line in deck.splitlines()), 2)
        self.assertIn("Hleg ileg 0 Vleg 1", deck)
        self.assertIn("Vip padp vcm dc 0 ac 0.5", deck)
        self.assertIn(".meas ac positive_rppd_current_a find vm(ileg) at=1e8",
                      [m["spice"] for m in req["measurements"]])

    def test_single_leg_checks_both_moments_and_every_draw(self):
        avg, var = single_leg_expectation(235 * 2.006 / 2.036, 17.5 * 2.006 / 2.036, 2, 0.505, 2, 125)
        self.assertAlmostEqual(avg, 45.749, places=3)
        self.assertAlmostEqual(var, 0.20509, places=5)
        # Two symmetric values repeated 50 times with the desired sample variance.
        delta = math.sqrt(var * 99 / 100)
        samples = [avg - delta, avg + delta] * 50
        a, v, ok = single_leg_check([0.5 / r for r in samples], avg, var)
        self.assertTrue(ok)
        self.assertAlmostEqual(a, avg)
        self.assertAlmostEqual(v, var)
        self.assertFalse(single_leg_check([0.5 / avg] * 100, avg, var)[2])
        self.assertFalse(single_leg_check([0.5 / (r - 0.5) for r in samples], avg, var)[2])
        for invalid in (None, 0, -1, math.inf, math.nan):
            with self.subTest(invalid=invalid):
                self.assertIsNone(single_leg_check([0.5 / avg] * 99 + [invalid], avg, var))

    def test_window_decks_scale_both_terms_by_the_documented_equations(self):
        cases = rppd_requests()
        for name in ("pad_ac_rppd_p11win", "pad_ac_rppd_mm"):
            deck = cases[name][0]
            edges = window_edges(deck)
            for x, sheet, width in ((0, 235, 2.036), (1, 285, 1.976)):
                with self.subTest(name=name, edge=x):
                    self.assertAlmostEqual(edges[x][0], width)
                    self.assertAlmostEqual(edges[x][1], sheet * 2.006 / width)
                    self.assertAlmostEqual(edges[x][2], 17.5 * 2.006 / width)
        for name in ("pad_ac_rppd", "pad_ac_rppd_stat", "pad_ac_rppd_control"):
            self.assertNotIn("rzspec", "".join(
                line for line in cases[name][0].splitlines() if not line.startswith("*")))

    def test_window_parameters_must_be_active_and_unambiguous(self):
        cases = rppd_requests()
        contact = ".param p11rzspec = 35e-6*2.006/p11w"
        mixed = contact.replace("*2.006/", "*2/")
        for name in ("pad_ac_rppd_p11win", "pad_ac_rppd_mm"):
            deck = cases[name][0]
            with self.subTest(name=name, change="commented mixed formula"):
                self.assertEqual(window_edges(deck.replace(contact, f"  * {mixed}\n{contact}")),
                                 window_edges(deck))
            with self.subTest(name=name, change="continued parameter with inline comment"):
                formatted = "  .PARAM P11RZSPEC = 35E-6*\n+ 2.006 / P11W $ contact scale"
                self.assertEqual(window_edges(deck.replace(contact, formatted)), window_edges(deck))
            for change, replacement in (("mixed width", mixed),
                                        ("comment masks mixed width", f"  * {contact}\n{mixed}"),
                                        ("commented out", f"* {contact}"),
                                        ("redefined", f"{contact}\n{mixed}")):
                with self.subTest(name=name, change=change), self.assertRaises(ValueError):
                    window_edges(deck.replace(contact, replacement))

    def test_window_terms_require_both_active_legs_at_the_drawn_width(self):
        cases = rppd_requests()
        for name in ("pad_ac_rppd_p11win", "pad_ac_rppd_mm"):
            deck = cases[name][0]
            for leg in ("XRtp", "XRtn"):
                instance = next(line for line in deck.splitlines() if line.startswith(leg + " "))
                for change, replacement in (("commented out", f"  * {instance}"),
                                            ("wrong width", instance.replace("w=2u", "w=4u")),
                                            ("missing override", instance.replace(" rzspec=p11rzspec", "")),
                                            ("wrong override", instance.replace("rzspec=p11rzspec", "rzspec=35e-6")),
                                            ("continued override", f"{instance}\n+ rzspec=35e-6")):
                    with self.subTest(name=name, leg=leg, change=change), self.assertRaises(ValueError):
                        window_edges(deck.replace(instance, replacement))

    def test_batch_requires_the_executors_model_hash(self):
        client_hash, runner_hash = "1" * 64, "2" * 64
        env = {"backend": {"resolved": "local"},
               "osdi_preload": [{"name": "r3_cmc.osdi", "sha256": client_hash}]}
        self.assertEqual(loaded_r3_digest(env), client_hash)
        env["backend"]["resolved"] = "batch"
        self.assertIsNone(loaded_r3_digest(env))
        env["osdi_preload_runner_resolved"] = [
            {"entry": "$PDK_ROOT/ihp-sg13g2/libs.tech/ngspice/osdi/r3_cmc.osdi",
             "sha256": runner_hash}]
        self.assertEqual(loaded_r3_digest(env), runner_hash)


if __name__ == "__main__":
    unittest.main()
