#!/usr/bin/env python3
"""Self-test of make_record_offset.py on synthetic klt reports (issue #457).

    python3 -I sim/rx/tools/test_make_record_offset.py

The reports carry the shape `klt sim` writes (per-sample measurements, the
`search` sibling, `monte_carlo` seeds). The numbers are invented: this checks
the renderer's arithmetic and verdicts, not the latch.
"""
import hashlib
import json
import math
import os
import pathlib
import random
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_record_offset as mr  # noqa: E402

POP = ("hbt_typ/1.200V/27C", "hbt_wcs/1.200V/-40C")
SEARCH = {"source": "Vd", "lo": -0.06, "hi": 0.06, "tol": 2e-4, "max_iter": 20}


def up(k):
    return 1.0 + 0.25 * ((7 * k) % 13 - 6)          # mV, deterministic spread


def dn(k):
    return up(k) - 0.4                               # 0.4 mV of hysteresis


def report(measurements, samples):
    return {"schema_version": 4, "status": "pass", "corner_count": len(samples), "passed": len(samples),
            "failed": 0, "errored": 0,
            "environment": {"engine": "ngspice", "engine_version": "47", "netlist_sha256": "b" * 64,
                            "remote": {"job_id": "klt-sim-test"}},
            "measurements": measurements,
            "corners": [{"corner_id": "%s/mc%d" % (cid, k), "status": "pass",
                         "monte_carlo": {"sample_index": k, "seed": 1000 + k, "mismatch_seed": 2000 + k},
                         "measurements": [{"name": n, "value": v, "status": "pass",
                                           **({"search": {"iterations": 12, "lo": v - 1e-4, "hi": v + 1e-4, "converged": True}}
                                              if n.endswith("_v") and "offset" in n else {})}
                                          for n, v in vals.items()]}
                        for cid, k, vals in samples]}


def offset_samples(cid, n, shift=0.0, fixed=False):
    out = []
    for k in range(n):
        u, d = (0.5, 0.1) if fixed else (up(k) + shift, dn(k) + shift)
        out.append((cid, k, {"latch_offset_up_v": u * 1e-3, "latch_offset_dn_v": d * 1e-3, "latch_qcm_v": 0.9 + 0.01 * k,
                             "latch_ckcm_v": 0.95, "latch_q_set_v": -0.28, "latch_q_vd0_v": 0.1, "latch_input_cm_v": 0.7417}))
    return out


def write(out, stem, rep):
    (out / (stem + ".report.json")).write_text(json.dumps(rep))
    (out / (stem + ".sp")).write_text("* synthetic\n" + ("Vos os 0 0.005\n" if stem.endswith("_ka") else ""))
    (out / "exit-codes.txt").write_text("")


def indep_report(n, shared=False):
    samples = []
    for k in range(n):
        g = random.Random(7919 * k)
        a = max(0.5, g.gauss(1.0, 0.1))                 # one shared factor per draw
        vals = {"hbt_indep_ic%d" % j: -(a if shared else max(0.5, g.gauss(1.0, 0.1))) * 1e-3 for j in range(1, 5)}
        samples.append(("hbt_typ/27C", k, vals))
    return report([{"name": "hbt_indep_ic%d" % j, "unit": "A"} for j in range(1, 5)], samples)


def build(out, ka_shift=-5.0, shared=False):
    out = pathlib.Path(out)
    write(out, "latch_offset", report(
        [{"name": "latch_offset_up_v", "unit": "V", "search": SEARCH}, {"name": "latch_offset_dn_v", "unit": "V", "search": SEARCH}],
        offset_samples(POP[0], 32) + [(POP[1], k, dict(v, latch_offset_up_v=v["latch_offset_up_v"] * 3, latch_offset_dn_v=v["latch_offset_dn_v"] * 3))
                                      for cid, k, v in offset_samples(POP[1], 32)]))
    write(out, "latch_offset_nom", report([{"name": "latch_offset_up_v", "search": SEARCH}], offset_samples(POP[0], 6, fixed=True)))
    write(out, "latch_offset_ka", report([{"name": "latch_offset_up_v", "search": SEARCH}], offset_samples(POP[0], 8, shift=ka_shift)))
    write(out, "hbt_mismatch_indep", indep_report(24, shared))


def test_controls_hold_and_the_link_values_follow_the_rule():
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp)
        assert mr.main(["make_record_offset.py", tmp]) == 0
        s = json.loads((pathlib.Path(tmp) / "offset-summary.json").read_text())
        assert s["latch_netlist_sha256"] == hashlib.sha256((pathlib.Path(mr.REPO) / mr.LATCH_NETLIST).read_bytes()).hexdigest()
        c = s["corners"]
        assert [c[x]["n"] for x in POP] == [32, 32] and not any(c[x]["failed"] for x in POP)
        typ = c[POP[0]]
        exp_up = sum(up(k) for k in range(32)) / 32
        assert abs(typ["hysteresis_mv"]["mean"] - 0.4) < 1e-9 and abs(typ["up_mv"]["mean"] - exp_up) < 1e-9
        assert typ["pooled_mv"]["n"] == 64 and typ["pooled_mv"]["ci95_mean"][0] < typ["pooled_mv"]["mean"] < typ["pooled_mv"]["ci95_mean"][1]
        assert abs(c[POP[1]]["pooled_mv"]["sigma"] - 3 * typ["pooled_mv"]["sigma"]) < 1e-9
        assert s["link"]["default_corner"] == POP[1] and s["link"]["sigma_mv"] == c[POP[1]]["pooled_mv"]["sigma"]
        assert s["controls"]["negative"]["ok"] and s["controls"]["known_answer"]["ok"] and s["controls"]["independence"]["ok"]
        assert s["controls"]["known_answer"]["paired"] == 8 and s["controls"]["independence"]["n"] == 24
        text = (pathlib.Path(tmp) / "record.md").read_text()
        assert text.count("**HOLDS**") == 3 and "never a measurement" in text and "Failed draws" in text


def test_a_broken_control_fails_the_record():
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp, ka_shift=-4.0)                     # the series source no longer moves the trip point by itself
        assert mr.main(["make_record_offset.py", tmp]) == 1
        s = json.loads((pathlib.Path(tmp) / "offset-summary.json").read_text())
        assert not s["controls"]["known_answer"]["ok"] and s["controls"]["negative"]["ok"]
        assert "**FAILS**" in (pathlib.Path(tmp) / "record.md").read_text()
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp, shared=True)                       # one area factor shared by the four devices
        assert mr.main(["make_record_offset.py", tmp]) == 1
        s = json.loads((pathlib.Path(tmp) / "offset-summary.json").read_text())
        assert not s["controls"]["independence"]["ok"] and s["controls"]["known_answer"]["ok"]


def test_stats_and_t_quantiles():
    s = mr.stats([1.0, 2.0, 3.0, 4.0])
    assert s["n"] == 4 and abs(s["mean"] - 2.5) < 1e-12 and abs(s["sigma"] - math.sqrt(5.0 / 3)) < 1e-12
    assert s["ci95_mean"][0] < 2.5 < s["ci95_mean"][1] and s["ci95_sigma"][0] < s["sigma"] < s["ci95_sigma"][1]
    assert mr.t95(32) == 2.037 and mr.t95(200) == mr.Z95 and mr.t95(12) < mr.t95(5)
    assert mr.stats([1.0])["sigma"] is None


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
