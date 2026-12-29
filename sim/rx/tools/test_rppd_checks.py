"""Regression tests for the differential probe and the R9 control verdict."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_requests import rppd_requests
from rppd_checks import complete_population, control_detected, loaded_r3_digest, matches_circuit


class RppdChecks(unittest.TestCase):
    def test_control_shares_the_population_probe_and_only_faults_negative_leg(self):
        cases = rppd_requests()
        body, req = cases["pad_ac_rppd_control"]
        stat_body, stat_req = cases["pad_ac_rppd_stat"]
        def without_comments(deck):
            return [line for line in deck.splitlines() if not line.startswith("*")]

        self.assertIn("XRtn padn vcm 0 rppd w=2u l=0.5015u m=1 b=0", body)
        self.assertEqual(without_comments(body.replace("m=1 b=0", "m=2 b=0")),
                         without_comments(stat_body))
        grade = req["measurements"][0]
        self.assertIn("vm(idf)", grade["spice"])
        self.assertEqual(grade, stat_req["measurements"][0])
        self.assertEqual(grade, cases["pad_ac_rppd_mm"][1]["measurements"][0])
        self.assertNotIn("monte_carlo", req)
        self.assertEqual(req["corners"]["temperature_c"], [125])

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
                   "corners": {"params": {"p11x": [0, 1]}}}
        corners = [{"params": {"p11x": edge}, "monte_carlo": {"sample_index": i}}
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

    def test_changed_ctle_invalidates_an_otherwise_matching_deck(self):
        circuit = {"sim/rx/pad_ac_rppd_mm.sp": "a" * 64, "design/rx/netlists/ctle.spice": "b" * 64}
        env = {"netlist_closure": [{"scope": "repo", "path": path, "sha256": digest}
                                   for path, digest in circuit.items()]}
        self.assertTrue(matches_circuit(env, circuit))
        circuit["design/rx/netlists/ctle.spice"] = "c" * 64
        self.assertFalse(matches_circuit(env, circuit))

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
