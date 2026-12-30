#!/usr/bin/env python3
"""Smoke tests for the behavioural link benches (issue #93). Short configurations only.

    python3 -I sim/bench/test_link_bench.py

Includes the negative controls: the benches must be able to fail.
"""
import contextlib
import io
import json
import pathlib
import re
import subprocess
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import numpy as np  # noqa: E402

import cdrmodel as cm  # noqa: E402
import link_bench as lb  # noqa: E402
import linkcore as lc  # noqa: E402
import loop_inputs as li  # noqa: E402

CORNER = "hbt_typ/1.200V/27C"

REPO = pathlib.Path(__file__).resolve().parents[2]


def run_bench(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = lb.main(list(argv))
    return rc, buf.getvalue()


def test_inputs_come_from_the_repo():
    assert li.rtl_loop_params() == {"KP": 8, "KI": 1, "FMAX": 1023, "FRAC": 6, "DECIM": 16, "PHASE_INIT": 0x2000}
    assert li.dr007_delays() == {"digital": 7, "analog_assumed": 1}


def test_cdr_import_after_analysis():
    # Start fresh so the analysis imports the reference first and the eye hasn't been loaded.
    probe = """
import runpy
import sys

analysis = runpy.run_path("scripts/cdr-loop-analysis.py")
import cdrmodel

assert type(cdrmodel.make_filter()) is analysis["serdes_ref"].CdrFilter
assert cdrmodel.run(128).shape == (128,)
assert {"linkcore", "channel_model", "scipy"}.isdisjoint(sys.modules)
"""
    subprocess.run([sys.executable, "-I", "-c", probe], cwd=REPO, check=True)


def test_cdr_loop_analysis_reads_its_inputs_from_the_repo():
    """scripts/cdr-loop-analysis.py reads the loop parameters; it does not re-type them (issue #154).

    Importing it runs both parsers, so an RTL or DR-007 edit that breaks a regex fails
    here instead of leaving the DR-007 / DR-010 script silently reporting stale bounds,
    and the comparison fails if anyone re-introduces a literal with a wrong value
    (a re-typed *identical* literal is caught by the source-text guard below).
    """
    ana = lc.load_module("scripts/cdr-loop-analysis.py", "cdr_loop_analysis")
    p, d = li.rtl_loop_params(), li.dr007_delays()
    assert (ana.KP, ana.KI, ana.FMAX, ana.FRAC, ana.DECIM, ana.PHASE_INIT) == (
        p["KP"], p["KI"], p["FMAX"], p["FRAC"], p["DECIM"], p["PHASE_INIT"])
    assert (ana.DIGITAL, ana.ANALOG_ASSUMED) == (d["digital"], d["analog_assumed"])
    assert (ana.UI, ana.HALF_UI, ana.PPM_LSB) == (li.UI, li.HALF_UI, li.PPM_LSB)   # shared scalars (issue #167)
    # simulate() steps the RTL-checked reference filter, not a second recurrence
    assert ana.serdes_ref is cm.serdes_ref


def test_stable_gain_max_models_the_integral_pipeline_latency():
    """stable_gain_max() builds (z-1)^2 z^(D+DI) + g (KP (z-1) z^DI + KI_EFF) = 0.

    The integral term must sit at z^0 (the latency), not be folded into the z^DI
    coefficient: the latter factors as z^DI * (DI=0 polynomial), so DI cancels and the
    bound is silently latency-blind. Check against the documented polynomial directly,
    and that DI changes the answer.
    """
    import numpy as np
    ana = lc.load_module("scripts/cdr-loop-analysis.py", "cdr_loop_analysis_poly")

    def ref(D, DI):
        def stable(g):
            c = np.polymul(np.polymul([1, -1], [1, -1]), [1] + [0] * (D + DI)).astype(float)
            q = g * np.polyadd(np.polymul([ana.KP, -ana.KP], [1] + [0] * DI), [ana.KI_EFF])
            c[len(c) - len(q):] += q
            return np.max(np.abs(np.roots(c))) < 1.0
        lo, hi = 0.0, 1.0
        while stable(hi):
            hi *= 2
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if stable(mid) else (lo, mid)
        return lo

    for D in (1, 3, 7, 13):
        assert abs(ana.stable_gain_max(D) - ref(D, ana.DI)) < 1e-9, D
    saved = ana.DI
    try:
        vals = []
        for di in (0, saved):
            ana.DI = di
            vals.append(ana.stable_gain_max(3))
    finally:
        ana.DI = saved
    assert vals[0] != vals[1], "DI has no effect on stable_gain_max: latency not modelled"


def test_cdr_constants_are_not_re_typed():
    """UI/HALF_UI/PPM_LSB/UI_PER_WORD are defined once, in loop_inputs.py (issue #167).

    A source-text guard, not a value comparison: value equality passes a re-typed
    identical literal, which is exactly the drift this must prevent.
    """
    # the whole approach depends on the derivation being bit-identical to the old literal
    assert li.UI == 8192.0 and li.HALF_UI == 4096.0 and li.UI_PER_WORD == 16
    assert li.PPM_LSB == 0.131072
    # cdrmodel keeps the names at module level (14 cm.UI call sites), via import only
    assert (cm.UI, cm.HALF_UI, cm.PPM_LSB, cm.UI_PER_WORD) == (li.UI, li.HALF_UI, li.PPM_LSB, li.UI_PER_WORD)
    for rel in ("sim/bench/cdrmodel.py", "scripts/cdr-loop-analysis.py"):
        src = (REPO / rel).read_text()
        for name in ("UI", "HALF_UI", "PPM_LSB", "UI_PER_WORD"):
            assert not re.search(rf"(?m)^{name}\s*=", src), (rel, name)


@patch.object(lc, "latest_offset_record", return_value=None)
def test_entry_points_run(_no_record):
    # Exercise the no-record cold start. Dedicated tests below cover fitted and rejected inputs.
    for b in ("r8", "r11", "r12", "r13", "r15"):
        rc, out = run_bench(b, "--quick", "--corners", CORNER)
        assert rc in (0, 3), (b, rc)
        assert "nothing below is measured" in out, b
        assert "UNFITTED ASSUMPTIONS (no applicable transistor-level record): sampler noise" in out, b
        assert "PD decision noise 0.02 UI rms, CTLE >5 GHz roll-off, TX FFE off" in out, b
        assert "measured)" not in out.replace("not measured", "").replace("nothing below is measured)", ""), b


def test_r13_can_fail():
    n, settle = 40000, 20000
    ok = cm.slips(cm.run(n, ppm=300), settle)
    # The real loop tracks even +-5000 ppm (655 LSB/word < FMAX); with the integrator disabled the
    # proportional path alone (<= 16 votes x KP) cannot follow 5000 ppm, so the bench must report slips.
    assert cm.slips(cm.run(n, ppm=5000), settle) == 0
    bad = cm.slips(cm.run(n, ppm=5000, fmax=0), settle)
    assert ok == 0 and bad > 0, (ok, bad)


def test_extrapolation_failure_is_reported():
    tau = np.linspace(-0.5, 0.5, 64)
    r = lc.wall_extrapolate(tau, np.full(64, 0.1))
    assert not r["ok"] and "never reaches" in r["reason"]
    x, why, _ = lc.amp_extrapolate([1, 2, 3], [0.4, 0.3, 0.2])
    assert x is None and "need 3" in why


def test_ctle_fits_refuses_a_record_of_another_ctle():
    """A ctle_ac record is read only if it measured the committed CTLE netlist; a different hash, or
    a report that names none, stops the bench."""
    have = lc.hashlib.sha256((lc.REPO / lc.CTLE_NETLIST).read_bytes()).hexdigest()
    values = [{"name": f"ctle_c{k}_g{f}g_db", "value": 1.0} for k in range(8) for f in ("0p1", "2p5", "5")]
    with tempfile.TemporaryDirectory() as tmp:
        rec = pathlib.Path(tmp)
        for closure, ok in (([{"path": lc.CTLE_NETLIST, "sha256": have}], True),
                            ([{"path": lc.CTLE_NETLIST, "sha256": "0" * 64}], False),
                            ([], False)):
            (rec / "ctle_ac.report.json").write_text(json.dumps(
                {"environment": {"netlist_closure": closure},
                 "corners": [{"corner_id": CORNER, "status": "pass", "measurements": values}]}))
            try:
                fits, _ = lc.ctle_fits(rec)
            except SystemExit as exc:
                assert not ok and "is stale" in str(exc)
            else:
                assert ok and fits[CORNER][7] == (1.0, 1.0, 1.0)


def test_eye_closes_without_signal():
    fits, _ = lc.ctle_fits()
    p, c0 = lc.pulse_response("CH-A", 10.0, np.array(fits[CORNER][7]))
    pm = lc.isi_pmfs(p, c0)
    ker = lc.jitter_kernel(0.02, 0.0625)
    assert lc.bathtub(pm, 0.25, 0.002, 0.0, ker).min() < 1e-12
    assert lc.bathtub(pm, 0.001, 0.002, 0.0, ker).min() > 1e-3


def test_pulse_response_takes_its_loss_from_the_channel_model():
    """Issue #472: the R14 loss law has one definition, channel_model.il_db. The eye hands it the FFT grid in
    GHz with numpy's sqrt -- lossless, the pulse is the TX rect -- and that array path equals the scalar
    default the table and Touchstone CLI use, bin for bin."""
    seen = {}

    def il_db(ch, f_ghz, sqrt=None):
        seen.update(ch=ch, f=f_ghz, sqrt=sqrt)
        return np.zeros_like(f_ghz)

    with patch.object(lc.channel_model, "il_db", il_db):
        p, c0 = lc.pulse_response("CH-B", 10.0, None)
    assert seen["ch"] == "CH-B" and seen["sqrt"] is np.sqrt
    assert np.array_equal(seen["f"], np.fft.rfftfreq(lc.M * lc.NUI, 0.1 / lc.M)) and np.isclose(seen["f"][1], 10.0 / lc.NUI)
    assert c0 < lc.M and np.allclose(p, np.r_[np.ones(lc.M), np.zeros(lc.M * (lc.NUI - 1))])
    assert np.array_equal(lc.channel_model.il_db("CH-A", seen["f"], np.sqrt),
                          [lc.channel_model.il_db("CH-A", v) for v in seen["f"]])


def test_loop_override_is_model_only():
    n = 20000
    base = cm.run(n, vote_noise_ui=0.02, kp=16, ki=1, frac=0, decim=1)[n // 2:] / cm.UI   # the former RTL loop
    rtl = cm.run(n, vote_noise_ui=0.02)[n // 2:] / cm.UI                                   # KP=8 KI=1/64: the RTL
    assert li.rtl_loop_params()["KP"] == 8                       # the RTL value is untouched by an override
    assert np.std(rtl) < 0.5 * np.std(base)                      # issue #102: dither falls with the lower gain
    rc, out = run_bench("r15", "--quick", "--corners", CORNER, "--kp", "8", "--ki", "0")
    assert "LOOP WHAT-IF: KP=8 KI=0" in out and "rtl/ is unchanged" in out and rc == 0
    assert "LOOP WHAT-IF" not in run_bench("r11", "--quick")[1]   # no flag: the bench runs the RTL's own loop


def test_r12_grid_contains_the_mask_amplitude():
    # Set the eye width and the SJ response so that every frequency passes
    # exactly at its own mask. Dropping the mask from the grid must fail.
    def peak_at_mask(n, sj_uipp, sj_hz, **_):
        peak = 0.25 * (sj_uipp / lc.r12_mask(sj_hz))
        return np.full(n, peak * cm.UI)

    for width, expected_rc, verdict in [(0.5, 0, "meets"), (0.49, 3, "BELOW MASK")]:
        with patch.object(cm, "run", peak_at_mask), patch.object(lb, "eye", return_value=(None, {"ok": True, "width": width})):
            rc, out = run_bench("r12", "--strict", "--quick", "--corners", CORNER)
        assert rc == expected_rc and verdict in out, out


def test_r12_nominal_rtl_loop_meets_the_mask():
    rc, out = run_bench("r12", "--strict", "--quick", "--corners", CORNER)
    assert rc == 0 and "meets" in out, out


def test_loop_too_slow_for_ppm_is_reported():
    n, settle = 40000, 20000
    assert cm.slips(cm.run(n, ppm=300, kp=4, ki=0), settle) > 0    # KP*votes < 300 ppm slew: the bench must fail it


def test_default_loop_is_the_rtl_reference():
    """No flag: the bench steps rtl/tests/serdes_ref.CdrFilter with the RTL's own KP/KI/FMAX/FRAC/DECIM, the
    bit-exact model the cocotb bench checks. Only the gear-shift what-if builds ArchFilter."""
    p = li.rtl_loop_params()
    flt = cm.make_filter()
    assert type(flt) is cm.serdes_ref.CdrFilter and (flt.kp, flt.ki, flt.fmax, flt.frac, flt.decim) == (
        p["KP"], p["KI"], p["FMAX"], p["FRAC"], p["DECIM"])
    assert (p["KP"], p["KI"], p["FRAC"], p["DECIM"]) == (8, 1, 6, 16)                  # DR-011, operator ruling on #134
    assert type(cm.make_filter(gear=(24, 2, 2000))) is cm.ArchFilter
    n = 12000
    assert np.array_equal(cm.run(n), cm.run(n, frac=p["FRAC"], decim=p["DECIM"]))    # explicit RTL values: same run
    assert not np.array_equal(cm.run(n), cm.run(n, frac=0, decim=1))                    # the former integer integrator differs
    # DR-009's proportional-only loop (KI=0) is unchanged arithmetic: DR-009's 0.0286 UI (run length differs)
    assert abs(np.std(cm.run(20000, kp=8, ki=0)[10000:] / cm.UI) - 0.0284) < 0.001


def test_arch_options_run_and_are_model_only():
    n = 20000
    e = cm.run(n)[n // 2:] / cm.UI
    assert np.std(e) < 0.04                                              # the RTL loop: dither as low as DR-009's setting
    assert cm.slips(cm.run(40000, ppm=500), 20000) == 0                  # the +-500 ppm stretch column holds
    assert cm.slips(cm.run(40000, ppm=500, kp=8, ki=0), 20000) > 0       # DR-009's proportional-only loop does not
    assert np.std(cm.run(n, digital_delay=3)[n // 2:]) < np.std(cm.run(n)[n // 2:])      # shorter latency lowers dither
    assert cm.slips(cm.run(40000, ppm=300, vote="sign", kp=8, ki=0), 20000) > 0          # negative control: sign vote slews too slowly
    assert lc.lock_word(cm.run(20000, init_offset_ui=0.4, gear=(24, 2, 2000)) / cm.UI) <= lc.lock_word(
        cm.run(20000, init_offset_ui=0.4) / cm.UI)                       # the gear what-if still runs, and never locks later
    assert li.rtl_loop_params()["KP"] == 8                               # no flag touches the RTL value
    rc, out = run_bench("r11", "--quick", "--kp", "8", "--ki", "1", "--frac", "6", "--decim", "16")
    assert "LOOP WHAT-IF: KP=8 KI=1 frac 6 decim 16" in out and "rtl/ is unchanged" in out and rc == 0, out
    assert "ARCH WHAT-IF" not in out
    rc, out = run_bench("r11", "--quick", "--gear", "24,2,2000")
    assert "ARCH WHAT-IF (DR-011" in out and "gear 24,2,2000 (kp_acq,ki_acq,words)" in out and rc == 0, out


def test_r13_reports_the_500ppm_stretch_column_ungraded():
    rc, out = run_bench("r13", "--quick", "--kp", "8", "--ki", "0")
    assert "stretch column, not graded" in out and "SLIPS (stretch" in out and "R13 (+-300 ppm, zero slips over 1e6 UI): MET" in out


def test_graded_rules_have_one_definition():
    """Issue #159: the R12 mask and the R11 lock rule are graded values, so they live in linkcore only.

    The mask amplitudes are pinned to the proposed R12 numbers here, which is what makes the single
    definition traceable: link_bench r12 grades tolerance against it and link_sensitivity ratios its
    slew table to it, and neither may carry its own copy.
    """
    import link_sensitivity as ls
    freqs = (1e5, 3e5, 1e6, 3e6, 1e7)
    assert [lc.r12_mask(f) for f in freqs] == [15.0, 5.0, 1.5, 0.5, 0.15]      # 1.5 UIpp.MHz slope
    assert lc.r12_mask(3e7) == 0.15 and lc.r12_mask(1e8) == 0.15               # ... onto the floor
    assert ls.MASK_PTS == {f: lc.r12_mask(f) for f in freqs}                   # not a second copy
    assert not hasattr(lb, "mask"), "link_bench must grade against lc.r12_mask"

    # lock_word on a step: 0.4 UI for 2000 words, then 0. The 64-word mean (mode='same', so centred on
    # its window) last leaves +-0.05 UI at word 2024, reported with the window's half-lag: 2024 + 1 + 32.
    e = np.concatenate([np.full(2000, 0.4), np.zeros(8000)])
    assert lc.lock_word(e) == 2025, lc.lock_word(e)
    assert lc.lock_word(np.zeros(4000)) == 0            # never outside the band: locked from word 0
    assert lc.lock_limit(40000) == 20000                # r11's pass limit, one definition


def test_sensitivity_arch_section_runs():
    import link_sensitivity as ls
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = ls.main(["--quick", "--section", "arch"])
    out = buf.getvalue()
    assert rc == 0 and "DR-011" in out and "recommended" in out and "E4. slew margin" in out and "FAIL" in out


def test_sensitivity_runs():
    import link_sensitivity as ls
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = ls.main(["--quick", "--section", "loop"])
    out = buf.getvalue()
    assert rc == 0 and "KP=8 KI=0" in out and "ALL VARIED INPUTS ARE UNFITTED ASSUMPTIONS" in out and "nothing below is measured" in out


def _synthetic_offset_record(path, latch_sha=None):
    """A minimal latch offset record (the shape make_record_offset.py writes) under `path`."""
    import hashlib
    rec = {"schema": 5, "qualified": True, "diagnostics": [],
           "controls": {name: {"ok": True} for name in ("negative", "known_answer", "independence", "order_mismatch", "order_nominal")},
           "latch_netlist": lc.LATCH_NETLIST,
           "latch_netlist_sha256": latch_sha or hashlib.sha256((REPO / lc.LATCH_NETLIST).read_bytes()).hexdigest(),
           "monte_carlo": {"n": 32, "seed": 1, "vary": "mismatch", "seed_scope": "point"},
           "corners": {CORNER: {"pooled_mv": {"mean": 1.0, "sigma": 2.0}},
                       "hbt_wcs/1.200V/-40C": {"pooled_mv": {"mean": -0.5, "sigma": 3.0}},
                       "hbt_bcs/1.080V/27C": {"pooled_mv": {"mean": 0.3, "sigma": 1.5}},
                       "hbt_wcs/1.080V/-40C": {"pooled_mv": {"mean": 0.1, "sigma": 2.5}}},
           "link": {"rule": "synthetic rule", "default_corner": "hbt_wcs/1.200V/-40C", "mean_mv": -0.5, "sigma_mv": 3.0}}
    path.mkdir(parents=True, exist_ok=True)
    (path / "offset-summary.json").write_text(json.dumps(rec))
    return path / "offset-summary.json"


def test_r8_reads_the_offset_record_and_refuses_a_stale_one():
    """Issue #457: the sampler offset is a model input with a transistor-level record.

    A measured corner draws from its own population, any other corner from the widest measured
    one (the record's stated rule); the bench cites the record and stops calling the offset
    unfitted. A record whose latch netlist hash is not the committed latch stops the bench
    with a message naming both hashes' file -- never a silent offset from another latch.
    """
    with tempfile.TemporaryDirectory() as tmp:
        good = _synthetic_offset_record(pathlib.Path(tmp) / "20260101-000000-abcdef0-latch-offset")
        rec = lc.sampler_offset(good)
        assert rec["record_id"] == "20260101-000000-abcdef0-latch-offset"
        assert lc.offset_corner(rec, CORNER) == (1.0, 2.0)                  # measured: its own values
        assert lc.offset_corner(rec, "hbt_typ/1.080V/27C") == (-0.5, 3.0)  # unmeasured: the widest measured corner
        with patch.object(lc, "latest_offset_record", return_value=good):
            rc, out = run_bench("r8", "--quick", "--corners", CORNER)
        assert rc in (0, 3) and "sampler offset fitted to" in out and "offset-summary.json" in out, out
        assert "4 corners simulated" in out, out
        unfitted = [l for l in out.splitlines() if l.startswith("UNFITTED ASSUMPTIONS")][0]
        assert "sampler noise" in unfitted and "sampler offset" not in unfitted, unfitted
        stale = _synthetic_offset_record(pathlib.Path(tmp) / "20260101-000001-abcdef0-latch-offset", latch_sha="0" * 64)
        with patch.object(lc, "latest_offset_record", return_value=stale):
            try:
                run_bench("r8", "--quick", "--corners", CORNER)
            except SystemExit as e:
                assert "stale" in str(e) and lc.LATCH_NETLIST in str(e), e
            else:
                raise AssertionError("a stale latch offset record must stop R8")
            for row in ("r11", "r12", "r13", "r15"):
                # Exercise argument dispatch and the real header with this stale record present.
                with patch.dict(lb.BENCH, {row: (lambda *_: 0, row)}):
                    rc, out = run_bench(row, "--quick")
                    assert rc == 0 and "sampler offset" not in out

        missing_order = json.loads(good.read_text())["controls"]
        del missing_order["order_nominal"]
        for invalid in ({"controls": missing_order}, {"qualified": False}, {"schema": 1}, {"schema": 2}, {"schema": 3},
                        {"schema": 4}, {"withdrawal": {}},
                        {"controls": {}}, {"link": None}, {"diagnostics": ["failed draw"]}, {"latch_netlist": "other.spice"}):
            data = dict(json.loads(good.read_text()), **invalid)
            stale.write_text(json.dumps(data))
            try:
                lc.sampler_offset(stale)
            except SystemExit as e:
                assert "unqualified" in str(e) or "canonical latch" in str(e)
            else:
                raise AssertionError(f"accepted invalid record {invalid}")


def test_r8_same_draws_for_assumed_and_recorded_offsets_and_corner_subsets():
    with tempfile.TemporaryDirectory() as tmp:
        record = lc.sampler_offset(_synthetic_offset_record(pathlib.Path(tmp)))
    for corner in record["corners"].values():
        corner["pooled_mv"] = {"mean": 0.0, "sigma": lb.A["sigma_offset_mv"]}

    def results(text):
        return [line for line in text.splitlines() if line.startswith("hbt_")]

    with patch.object(lc, "sampler_offset", return_value=None):
        baseline = results(run_bench("r8", "--quick", "--corners", "edge")[1])
    with patch.object(lc, "sampler_offset", return_value=record):
        edge = results(run_bench("r8", "--quick", "--corners", "edge")[1])
        assert len(edge) > 1 and edge == baseline
        last = edge[-1].split()[0]
        assert results(run_bench("r8", "--quick", "--corners", last)[1]) == edge[-1:]


def test_r8_withdrawal_overrides_a_passing_fit():
    with tempfile.TemporaryDirectory() as tmp:
        path = _synthetic_offset_record(pathlib.Path(tmp))
        data = json.loads(path.read_text())
        data["withdrawal"] = {"reason": "write-order bias"}
        path.write_text(json.dumps(data))
        with patch.object(lc, "latest_offset_record", return_value=path):
            rc, out = run_bench("r8", "--quick", "--corners", CORNER)
        assert rc == 0 and "write-order bias" in out and "sampler offset/noise are UNFITTED" in out
        assert "sampler offset fitted to" not in out


def test_r8_offset_label_is_true_to_the_tree():
    """The live tree determines whether R8 reports a fit, uses the assumption or rejects the old method."""
    rec = lc.latest_offset_record()
    withdrawal = json.loads(rec.read_text()).get("withdrawal") if rec else None
    rc, out = run_bench("r8", "--quick", "--corners", CORNER)
    unfitted = [l for l in out.splitlines() if l.startswith("UNFITTED ASSUMPTIONS")][0]
    assert "sampler noise" in unfitted                                   # noise has no record either way
    assert rc == 0
    if withdrawal:
        assert withdrawal["reason"] in out and rec.parent.name in out
    if rec is None or withdrawal:
        assert f"sampler offset {lb.A['sigma_offset_mv']} mV 1-sigma" in unfitted and "sampler offset/noise are UNFITTED" in out
    else:
        assert "sampler offset" not in unfitted and rec.parent.name in out and "sampler offset fitted to" in out, out
    assert "latch record carries q swing only - no sampler offset" not in out


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
