#!/usr/bin/env python3
"""Renderer tests for sim/bench/make_record_f4.py (issue #460, review of PR #465).

    uv run --no-project --with "numpy==2.3.4" -- python -I sim/bench/test_make_record_f4.py

Feeds synthetic klt reports (made-up numbers, no simulation) to the renderer in a scratch record
directory: the record it writes is append-only evidence, so every conclusion in its prose has to
follow from the data, including when only some of the four requests return.
"""
import hashlib
import json
import math
import os
import pathlib
import sys
import tempfile
from fractions import Fraction
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import make_record_f4 as mr  # noqa: E402
import numpy as np  # noqa: E402

TX = mr.MEMBERS[:3]
CTLE = mr.MEMBERS[3]


def meas(d):
    return [{"name": k, "value": v, "status": "pass"} for k, v in d.items()]


def report(corners, member=TX[0]):
    deck = mr.bench / ("f4_ctle_ac.sp" if member == CTLE else member + ".sp")
    env = {"netlist_sha256": mr.rc.sha(deck)}
    if member == CTLE:
        env["netlist_closure"] = [
            {"scope": "repo", "path": str(path.relative_to(mr.repo)), "sha256": mr.rc.sha(path)}
            for path in (deck, mr.repo / "design/rx/netlists/ctle.spice")
        ]
    errors = sum(c["status"] == "error" for c in corners)
    return {"status": "error" if errors else "pass", "passed": len(corners) - errors,
            "corner_count": len(corners), "errored": errors,
            "environment": env, "corners": corners,
            "provenance": {"klt_version": "9.9.9", "klt_git_commit": "abc"}}


def grid(proc):
    return ["%s/%.3fV/%dC" % (proc, v, t) for v in mr.gen_f4.SUPPLY_V for t in mr.gen_f4.TEMPERATURE_C]


def passing_corner(cid, values):
    p, v, t = cid.split("/")
    return {"corner_id": cid, "process": p, "supply_v": {"vdd": float(v[:-1])}, "temperature_c": int(t[:-1]),
            "status": "pass", "engine_exit_code": 0, "diagnostics": [], "measurements": meas(values)}


def tx_report(proc):
    d = {}
    for k in mr.CODES:
        swing = 0.2 - 0.03 * k                                  # half-swing, V
        d.update({"ffe%d_ss_lo_v" % k: -swing, "ffe%d_ss_hi_v" % k: swing,
                  "ffe%d_tr_hi_v" % k: 0.2, "ffe%d_tr_lo_v" % k: -0.2, "ffe%d_vbn_v" % k: 0.9})
        for j in range(mr.NS):
            u = j // mr.M                                       # UI index: -1..+5
            d["ffe%d_h%03d" % (k, j)] = -swing + (0.4 if u == 1 else -0.02 * k if u == 2 else 0.0)
    return report([passing_corner(c, d) for c in grid(proc)], "f4_ffe_pulse_" + proc)


def ctle_report(c7_db):
    d = {}
    for k in range(8):
        for f in mr.FREQS:
            tag = mr.gen_f4.freq_tag(f)
            d["ctle_c%d_g%s_db" % (k, tag)] = c7_db * k / 7.0 if f == 5e9 else 0.0
            d["ctle_c%d_re%s_v" % (k, tag)] = 1.0
            d["ctle_c%d_im%s_v" % (k, tag)] = 0.0
    return report([passing_corner(c, d) for p in mr.PROC.values() for c in grid(p)], CTLE)


def envelope(reports):
    return {"requests": [
        {"request": name + ".request.json", "status": reports[name]["status"] if name in reports else "error",
         "report": name + ".report.json" if name in reports else None}
        for name in mr.MEMBERS]}


def write_requests(out):
    """The submitted-request snapshot run_f4.sh leaves in a record directory."""
    (out / "inputs/sim/bench").mkdir(parents=True, exist_ok=True)
    for name in mr.MEMBERS:
        (out / "inputs/sim/bench" / (name + ".request.json")).write_bytes((mr.bench / (name + ".request.json")).read_bytes())


def run(reports):
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp) / "20000101-000000-test-f4-ffe-ctle"
        out.mkdir()
        write_requests(out)
        (out / "batch-set.json").write_text(json.dumps(envelope(reports)))
        for name, rep in reports.items():
            (out / (name + ".report.json")).write_text(json.dumps(rep))
        grade, text = mr.main(out)
        # Fail if the saved JSON contains NaN or Infinity.
        saved = json.loads((out / "grade.json").read_text(), parse_constant=reject_nonfinite)
        assert saved == grade
        return grade, text


def reject_nonfinite(value):
    raise AssertionError(f"Non-JSON number in grade.json: {value}")


def full(c7_db=8.0):
    reps = {m: tx_report(p) for m, p in zip(TX, mr.PROC)}
    reps[CTLE] = ctle_report(c7_db)
    return reps


def stage(path, reports):
    """A complete record directory holding `reports`, as run_f4.sh and the renderer leave it."""
    path.mkdir(parents=True)
    write_requests(path)
    (path / "batch-set.json").write_text(json.dumps(envelope(reports)))
    for name, rep in reports.items():
        (path / (name + ".report.json")).write_text(json.dumps(rep))
    return path


def test_record_without_a_baseline_carries_no_comparison():
    grade, text = run(full())
    assert "comparison" not in grade and "issue #475" not in text


def test_baseline_reads_scalar_gains_without_decoding_the_sweep():
    cid, partial = grid("hbt_typ")[:2]
    corner = passing_corner(cid, {"ctle_c0_g0p1g_db": -1.0, "ctle_c0_g5g_db": 0.0,
                                  "ctle_c7_g0p1g_db": -2.0, "ctle_c7_g5g_db": 8.0})
    incomplete = passing_corner(partial, {"ctle_c0_g5g_db": 1.0, "ctle_c7_g0p1g_db": math.inf,
                                          "ctle_c7_g5g_db": 9.0})
    fail_measurement(incomplete, "ctle_c0_g5g_db")
    chosen = {"cursor_v": 0.12, "isi": 0.3, "best": [2, 7]}
    with tempfile.TemporaryDirectory() as tmp:
        earlier = pathlib.Path(tmp)
        (earlier / "grade.json").write_text(json.dumps({"combined": {cid: chosen, partial: chosen}}))
        path = earlier / (CTLE + ".report.json")
        path.write_text(json.dumps(report([corner, incomplete], CTLE)))
        with patch.object(mr, "ctle_codes") as decode:
            rows = mr.load_baseline(earlier)["corners"]
            decode.assert_not_called()
        assert rows[cid] == dict(chosen, c0_g0p1g_db=-1.0, c0_g5g_db=0.0, c7_g0p1g_db=-2.0, c7_g5g_db=8.0)
        assert rows[partial] == dict(chosen, c0_g0p1g_db=None, c0_g5g_db=None, c7_g0p1g_db=None, c7_g5g_db=9.0)

        incomplete["engine_exit_code"] = 1
        path.write_text(json.dumps(report([corner, incomplete], CTLE)))
        try:
            mr.load_baseline(earlier)
        except ValueError as exc:
            assert "with every composed corner" in str(exc)
        else:
            raise AssertionError("accepted a baseline with an unusable composed corner")


def test_baseline_comparison_sets_today_beside_the_revised_ctle():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp) / "records"
        earlier = stage(root / "20000101-000000-earlier-f4-ffe-ctle-composed", full(8.0))
        grade, _ = mr.main(earlier)
        grade["sources"] = {"tx": "x", "ctle": "20000101-000000-earlier-f4-ffe-ctle"}
        (earlier / "grade.json").write_text(mr.grade_json(grade))
        ctle = root / "20000101-000000-earlier-f4-ffe-ctle" / "members" / CTLE
        ctle.mkdir(parents=True)
        (ctle / "report.json").write_text(json.dumps(full(8.0)[CTLE]))
        revised = stage(root / "20000101-000002-abc1234-f4-ffe-ctle", full(10.5))
        grade, text = mr.main(revised, earlier)
        cmp = grade["comparison"]
        assert cmp["baseline"]["record"] == earlier.name and len(cmp["baseline"]["grade_sha256"]) == 64
        assert len(cmp["corners"]) == 27 and not cmp["unshared"]
        row = cmp["corners"]["hbt_typ/1.200V/27C"]
        assert row["today"]["c7_g5g_db"] == 8.0 and row["revised"]["c7_g5g_db"] == 10.5
        assert row["today"]["c0_g0p1g_db"] == row["revised"]["c0_g0p1g_db"] == 0.0
        assert row["revised"]["cursor_v"] == grade["combined"]["hbt_typ/1.200V/27C"]["cursor_v"]
        assert "## Revised CTLE against the earlier circuit (issue #475)" in text
        assert "**CTLE lowers the residual ISI at %d of 27 compared corners.**" % sum(
            1 for r in cmp["corners"].values() if r["ctle_helps"]) in text
        assert "| hbt_typ/1.200V/27C | +0.00 / +0.00 | +0.00 / +0.00 | +0.00 / +0.00 | +8.00 / +10.50 |" in text
        assert "- CTLE lowers the residual ISI (issue #475): met at" in text
        saved = json.loads((revised / "grade.json").read_text(), parse_constant=reject_nonfinite)
        assert saved == grade
        # The renderer refuses to overwrite the published pair, baseline or not.
        try:
            mr.main(revised, earlier)
        except FileExistsError:
            pass
        else:
            raise AssertionError("a completed record was re-published")


def test_baseline_comparison_lists_the_corners_where_the_ctle_does_not_help():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp) / "records"
        earlier = stage(root / "20000101-000000-earlier-f4-ffe-ctle", full(8.0))
        grade, _ = mr.main(earlier)
        ctle = earlier / "members" / CTLE
        ctle.mkdir(parents=True)
        (ctle / "report.json").write_text(json.dumps(full(8.0)[CTLE]))
        revised = stage(root / "20000101-000002-abc1234-f4-ffe-ctle", full(8.0))
        # The same CTLE twice: no corner can beat its own best CTLE-code-0 pair by a tie-break alone.
        grade, text = mr.main(revised, earlier)
        assert grade["comparison"]["baseline"]["ctle_report"] == "%s/members/%s/report.json" % (earlier.name, CTLE)
        unmet = [c for c, r in grade["comparison"]["corners"].items() if r["ctle_helps"] is False]
        helped = [c for c, r in grade["comparison"]["corners"].items() if r["ctle_helps"] is True]
        assert len(unmet) + len(helped) == 27
        assert unmet
        assert "unmet at " + unmet[0] in text
        # A nonzero-code winner can tie the best code-0 pair to the precision
        # of choose(). Report the actual comparison value in that case too.
        cid = unmet[0]
        revised = grade["comparison"]["corners"][cid]["revised"]
        revised.update(best=[0, 1], isi=0.4155001)
        grade["combined"][cid]["isi_ffe_only"] = 0.4154998
        lines = []
        mr.comparison_section(lines.append, grade["comparison"], grade["combined"])
        assert f"{cid} (pair 0 / 1, ISI 0.416 against 0.415 with CTLE 0)" in "\n".join(lines)
        assert "**CTLE lowers the residual ISI at %d of 27 compared corners.**" % len(helped) in text


def test_baseline_must_carry_a_combined_response_and_its_ctle_report():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp) / "records"
        ctle_only = stage(root / "20000101-000000-ctle-only", {CTLE: ctle_report(9.0)})
        mr.main(ctle_only)
        revised = stage(root / "20000101-000002-abc1234-f4-ffe-ctle", full(10.5))
        try:
            mr.main(revised, ctle_only)
        except ValueError as exc:
            assert "baseline record must carry" in str(exc)
        else:
            raise AssertionError("a CTLE-only record was accepted as the baseline")


def test_ctle_measurements_land_on_the_ac_sweep_grid():
    request = json.loads((mr.bench / (CTLE + ".request.json")).read_text())
    analysis = request["analysis"]
    sweep, points, first_hz, last_hz = analysis["args"].split()
    assert analysis["kind"] == "ac" and sweep == "lin"
    start, stop = Fraction(first_hz), Fraction(last_hz)
    frequency_step = (stop - start) / (int(points) - 1)
    sweep_frequencies = {start + i * frequency_step for i in range(int(points))}
    measured_frequencies = {
        Fraction(card["spice"].split(" at=", 1)[1]) for card in request["measurements"]
    }
    assert len(measured_frequencies) == 23
    assert {100_000_000, 5_000_000_000} <= measured_frequencies
    off_grid = measured_frequencies - sweep_frequencies
    assert not off_grid, f"{len(off_grid)} CTLE measurement frequencies fall between sweep points"
    assert frequency_step == 10_000_000


def test_margin_sentence_follows_the_data():
    _, low = run(full(8.0))
    assert "No graded corner reaches the 10 dB" in low and "not above the 10.18 dB" in low
    _, high = run(full(10.6))
    assert "27 of 27 graded corners reach the 10 dB" in high and "10.60 dB, above the 10.18 dB" in high
    assert "no corner has the margin" not in high and "No graded corner reaches" not in high


def test_full_set_grades_all_three_sections():
    grade, text = run(full())
    assert len(grade["r5"]) == len(grade["r10"]) == len(grade["combined"]) == 27
    assert "Simulated: nothing" not in text and "no graded corner" not in text
    assert "klt: `9.9.9`" in text


def test_channel_response_is_the_channel_model():
    """Issue #472: channel_tf is channel_model.il_db on this FFT grid (passed in GHz) under the model's
    delay and nothing of its own: lossless, it is the pure delay, and its 5 GHz loss is the R14 figure.
    A loss-law change therefore reaches the composition."""
    f_hz = np.fft.rfftfreq(mr.NFFT, mr.UI / mr.M)
    calls = []

    def il_db(ch, f_ghz, sqrt=None):
        calls.append((ch, f_ghz, sqrt))
        return np.zeros_like(f_ghz)

    with patch.object(mr.channel_model, "il_db", il_db):
        bare = mr.channel_tf(f_hz)
    (ch, f_ghz, sqrt), = calls
    assert ch == "CH-A" and sqrt is np.sqrt and len(f_hz) == 4097 and np.array_equal(f_ghz, f_hz / 1e9)
    assert np.array_equal(bare, np.exp(-2j * np.pi * f_hz * mr.channel_model.TD_NS * 1e-9))
    loss = -20.0 * math.log10(abs(mr.channel_tf(np.array([5e9]))[0]))
    assert "%.2f" % loss == "10.18" == "%.2f" % mr.channel_model.il_db("CH-A", 5.0)


def test_record_states_the_channel_it_applied():
    """Issue #472: the channel sentence carries the model's coefficients and delay, not a typed copy of them."""
    _, text = run(full())
    assert "IL = 1.2 sqrt(f) + 1.5 f dB, **pure 1.0 ns delay" in text
    with patch.object(mr.channel_model, "CHANNELS", {"CH-A": (0.9, 1.1)}), patch.object(mr.channel_model, "TD_NS", 0.7):
        _, changed = run(full())
    assert "IL = 0.9 sqrt(f) + 1.1 f dB, **pure 0.7 ns delay" in changed and "1.2 sqrt(f)" not in changed


def test_ffe_only_still_grades_r5():
    reps = full()
    del reps[CTLE]
    grade, text = run(reps)
    assert len(grade["r5"]) == 27 and not grade["r10"] and not grade["combined"]
    assert "R5 verdict: **" in text and "R10: not graded in this record" in text
    assert "`f4_ctle_ac_dense`: no report" in text and "no transistor-level result" not in text


def test_ctle_only_still_grades_r10():
    grade, text = run({CTLE: ctle_report(8.0)})
    assert len(grade["r10"]) == 27 and not grade["r5"] and not grade["combined"]
    assert "R10 verdict: **" in text and "R5: not graded in this record" in text


def test_one_missing_process_names_the_ungraded_corners():
    reps = full()
    del reps[TX[2]]
    grade, text = run(reps)
    assert len(grade["r5"]) == len(grade["combined"]) == 18 and len(grade["r10"]) == 27
    assert "all 32 (4 FFE x 8 CTLE) are composed at 18 of 27 corners" in text
    assert "Graded corners: 18 of 27" in text and "hbt_wcs/1.080V/-40C" in text


def test_no_report_says_so_and_names_the_pinned_klt():
    grade, text = run({})
    assert not (grade["r5"] or grade["r10"] or grade["combined"])
    assert "no transistor-level result" in text and "`None`" not in text
    assert mr.tool["klt_install"] in text


def test_reports_without_a_usable_corner_are_acknowledged():
    grade, text = run({CTLE: report([], CTLE)})
    assert not (grade["r5"] or grade["r10"] or grade["combined"])
    assert "Reports were collected" in text and "no transistor-level result" not in text


def test_repeated_ctle_peaking_fails_only_the_affected_corner():
    rep = ctle_report(10.5)
    corner = rep["corners"][0]
    for m in corner["measurements"]:
        if m["name"] == "ctle_c3_g5g_db":
            m["value"] = 3.0
    grade, text = run({CTLE: rep})
    row = grade["r10"][corner["corner_id"]]
    assert row["steps"][2] == 0
    assert row["reasons"] == ["c2/c3 repeat peaking (3.00 dB)"]
    assert "**26 of 27 graded corners** meet the grade" in text


def test_non_switching_code_keeps_other_results():
    reps = full()
    corner = reps[TX[0]]["corners"][0]
    for m in corner["measurements"]:
        if m["name"].startswith("ffe3_") and m["name"] != "ffe3_vbn_v":
            m["value"] = 0.0
    grade, text = run(reps)
    cid = "hbt_" + corner["corner_id"]
    row = grade["r5"][cid]
    assert row["codes"][2]["D"] is not None
    assert row["codes"][3]["D"] is row["codes"][3]["r"] is row["codes"][3]["D_pulse"] is None
    assert row["steps"][-1] is None
    assert "code 3: non-positive steady-state or transition swing" in text
    assert "code 3: non-positive pulse main cursor" in text
    assert grade["combined"][cid]["isi_grid"][3] == [None] * 8
    assert grade["combined"][cid]["best"][0] != 3
    assert len(grade["r5"]) == len(grade["r10"]) == len(grade["combined"]) == 27


def test_post_cursor_exceeding_main_excludes_code_and_baselines():
    reps = full()
    corner = reps[TX[0]]["corners"][0]
    for m in corner["measurements"]:
        if m["name"].startswith("ffe0_h") and 2 * mr.M <= int(m["name"][-3:]) < 3 * mr.M:
            m["value"] = -0.8
    grade, text = run(reps)
    cid = "hbt_" + corner["corner_id"]
    code = grade["r5"][cid]["codes"][0]
    assert code["D"] is not None and code["r"] > 1 and code["D_pulse"] is None
    assert "code 0: post-cursor magnitude meets or exceeds the main cursor" in text
    comb = grade["combined"][cid]
    assert comb["best"][0] != 0 and comb["isi_grid"][0] == [None] * 8
    assert comb["isi_no_eq"] is comb["isi_ctle_only"] is comb["cursor_no_eq_v"] is None
    assert comb["isi_ffe_only"] is not None


def test_no_usable_tx_code_keeps_the_ctle_grade():
    corner = tx_report("typ")["corners"][0]
    corner["measurements"] = []
    grade, text = run({TX[0]: report([corner]), CTLE: ctle_report(10.5)})
    assert len(grade["r5"]) == 1 and len(grade["r10"]) == 27
    row, = grade["combined"].values()
    assert row["pairs"] == 0 and row["best"] is None and len(row["excluded_pairs"]) == 32
    assert row["cursors"] is row["cursor_v"] is row["isi"] is None
    assert "all 32 (4 FFE x 8 CTLE) are composed at 0 of 27 corners" in text
    assert "Cursors of the chosen pair" not in text
    assert "No adjacent codes have defined de-emphasis values" in text
    assert "No corner has both CTLE data and a usable FFE/CTLE setting pair" in text


def test_signed_two_tap_response_and_neutral_setting():
    main = 0.18
    post = [0.06, -0.02, -0.04, -0.065]
    values = {}
    for k, tap in enumerate(post):
        prefix = f"ffe{k}_"
        steady, transition = main + tap, main - tap
        values.update({prefix + "ss_hi_v": steady, prefix + "ss_lo_v": -steady,
                       prefix + "tr_hi_v": transition, prefix + "tr_lo_v": -transition})
        for j in range(mr.NS):
            # A single +1 bit amid -1s changes two consecutive output samples.
            h = {1: main, 2: tap}.get(j // mr.M, 0.0)
            values[prefix + f"h{j:03d}"] = -steady + 2 * h
    c = passing_corner("typ/1.200V/27C", values)
    grade, text = run({TX[0]: report([c])})
    row = grade["r5"]["hbt_typ/1.200V/27C"]
    for code, tap in zip(row["codes"], post):
        expected = 20 * math.log10((main - tap) / (main + tap))
        assert math.isclose(code["D"], expected) and math.isclose(code["D_pulse"], expected)
        assert math.isclose(code["post_over_main"], tap / main) and math.isclose(code["r"], abs(tap / main))
    assert row["reasons"] == ["code 0 -6.02 dB outside ±0.5 dB"]
    assert "R5 verdict: **0 of 1 graded corners**" in text


def fail_measurement(c, name):
    c["status"] = "error"
    c["diagnostics"].append({"severity": "error", "code": "measurement", "message": f"{name} out of interval"})
    m = next(m for m in c["measurements"] if m["name"] == name)
    m["status"] = "error"
    # Leave a finite value to verify that only passing measurements are consumed.


def test_bias_and_phase_errors_preserve_independent_grades():
    tx, ct = tx_report("typ")["corners"][0], ctle_report(10.5)["corners"][0]
    cid = ct["corner_id"]
    inputs = {TX[0]: report([tx]), CTLE: report([ct], CTLE)}
    baseline, _ = run(inputs)
    fail_measurement(tx, "ffe3_vbn_v")
    fail_measurement(ct, "ctle_c4_im15g_v")
    grade, text = run({TX[0]: report([tx]), CTLE: report([ct], CTLE)})
    assert grade["r5"] == baseline["r5"] and grade["r10"] == baseline["r10"]
    for row, original in zip(grade["combined"][cid]["isi_grid"], baseline["combined"][cid]["isi_grid"]):
        assert row == original[:4] + [None] + original[5:]
    assert "ffe3_vbn_v out of interval" in text and "ctle_c4_im15g_v out of interval" in text
    assert "status **error**" in text and "simulated small-signal complex response" in text


def test_gain_and_waveform_errors_are_confined_to_their_consumers():
    tx, ct = tx_report("typ")["corners"][0], ctle_report(10.5)["corners"][0]
    fail_measurement(tx, "ffe1_h191")  # outside the R5 baseline and cursor windows
    fail_measurement(ct, "ctle_c7_g5g_db")  # not used in the complex transfer function
    grade, text = run({TX[0]: report([tx]), CTLE: report([ct], CTLE)})
    cid = ct["corner_id"]
    peak = grade["r10"][cid]["peaking"]
    assert peak[6] == 9.0 and peak[7] is None and grade["r10"][cid]["steps"][-1] is None
    assert not grade["r10"][cid]["complete"] and grade["r5"][cid]["complete"]
    assert "R10 has no fully graded corner." in text
    assert "c7: missing peaking gain" in text and "Code-7 peaking is unavailable" in text
    assert grade["r5"][cid]["codes"][1]["D_pulse"] is not None
    grid = grade["combined"][cid]["isi_grid"]
    assert grid[1] == [None] * 8 and all(x is not None for k in (0, 2, 3) for x in grid[k])


def test_combined_accounts_for_every_setting_pair():
    grade, text = run(full())
    assert all(c["pairs"] == 32 and not c["excluded_pairs"] for c in grade["combined"].values())
    assert "all 32 (4 FFE x 8 CTLE) are composed at 27 of 27 corners." in text and "Not composed" not in text
    reps = full(10.5)
    tx, ct = reps[TX[0]]["corners"][0], reps[CTLE]["corners"][0]
    for m in tx["measurements"]:
        if m["name"].startswith("ffe3_") and m["name"] != "ffe3_vbn_v":
            m["value"] = 0.0
    fail_measurement(ct, "ctle_c4_im15g_v")
    grade, text = run(reps)
    cid = ct["corner_id"]
    comb = grade["combined"][cid]
    assert comb["pairs"] == 21 and len(comb["excluded_pairs"]) == 11
    assert sorted(c["pairs"] for c in grade["combined"].values()) == [21] + [32] * 26
    assert "all 32 (4 FFE x 8 CTLE) are composed at 26 of 27 corners" in text
    line = next(l for l in text.splitlines() if l.startswith("- `%s`: 21 of 32" % cid))
    assert ("FFE code 3: non-positive steady-state or transition swing; non-positive pulse main cursor "
            "(FFE 3 with CTLE 0..7)") in line
    assert "CTLE code 4: missing or non-finite complex samples (FFE 0..2 with CTLE 4)" in line
    assert "omitted axis is graded" in text


def test_engine_errors_disqualify_even_finite_passing_measurements():
    tx, ct = tx_report("typ")["corners"][0], ctle_report(10.5)["corners"][0]
    tx["status"], tx["engine_exit_code"] = "error", 1
    fail_measurement(ct, "ctle_c4_im15g_v")
    ct["diagnostics"].append({"severity": "error", "code": "analysis_aborted", "message": "transient aborted"})
    grade, text = run({TX[0]: report([tx]), CTLE: report([ct], CTLE)})
    assert not (grade["r5"] or grade["r10"] or grade["combined"])
    assert len(grade["excluded_corners"]) == 2
    assert "unusable analysis" in text and "transient aborted" in text and "ctle_c4_im15g_v out of interval" in text


def test_relabelled_member_cannot_create_a_process_corner():
    tx = tx_report("typ")["corners"][0]
    reps = {m: report([tx], m) for m in TX}
    reps[CTLE] = ctle_report(10.5)
    # Even a matching ID cannot override a contradictory process field.
    reps[TX[2]] = report([dict(tx, corner_id=tx["corner_id"].replace("typ", "wcs"))], TX[2])
    grade, text = run(reps)
    assert list(grade["r5"]) == list(grade["combined"]) == ["hbt_" + tx["corner_id"]]
    assert len(grade["r10"]) == 27 and len(grade["excluded_corners"]) == 2
    assert TX[1] + ": reported typ/" in text and TX[2] + ": reported wcs/" in text


def test_incomplete_collection_preserves_publication_for_recovery():
    reports = {TX[0]: report(tx_report("typ")["corners"][:1]), CTLE: report(ctle_report(10.5)["corners"][:1], CTLE)}
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp)
        write_requests(out)
        archived = envelope(reports)
        original = envelope(reports)
        for entry in original["requests"]:
            if entry["report"] is None:
                continue
            name = entry["request"].removesuffix(".request.json")
            src = out / "members" / name / "report.json"
            src.parent.mkdir(parents=True)
            src.write_text(json.dumps(reports[name]))
            entry["report"] = str(src)
        batch = out / "batch-set.json"
        # The TX copy succeeded before collection of the CTLE report was interrupted.
        (out / (TX[0] + ".report.json")).write_text(json.dumps(reports[TX[0]]))
        for incomplete in (original, archived):
            batch.write_text(json.dumps(incomplete))
            try:
                mr.main(out)
            except ValueError as exc:
                assert "Incomplete report collection" in str(exc)
            else:
                raise AssertionError("Published with an unreconciled envelope")
            assert not (out / "grade.json").exists() and not (out / "record.md").exists()
        (out / (CTLE + ".report.json")).write_text(json.dumps(reports[CTLE]))
        grade, _ = mr.main(out)
        assert len(grade["r5"]) == len(grade["r10"]) == len(grade["combined"]) == 1


def test_only_a_documented_empty_batch_can_publish_a_refusal():
    archived = mr.bench / "records/20261225-213000-263e0c16-f4-ffe-ctle/batch-set.json"
    refusal = json.loads(archived.read_text())
    assert all(r["report"] is None for r in refusal["requests"])
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp)
        for batch in (None, {"requests": refusal["requests"][:-1]}):
            if batch is not None:
                (out / "batch-set.json").write_text(json.dumps(batch))
            try:
                mr.main(out)
            except ValueError:
                pass
            else:
                raise AssertionError("Published a refusal without a complete batch envelope")
            assert not (out / "record.md").exists() and not (out / "grade.json").exists()
        (out / "batch-set.json").write_bytes(archived.read_bytes())
        _, text = mr.main(out)
        assert "no transistor-level result" in text and "not_launched" in text


def member_path(out, name):
    return out / "members" / name / "report.json"


def write_members(out, reports, replace=False):
    write_requests(out)
    batch = envelope(reports)
    for entry in batch["requests"]:
        name = entry["request"].removesuffix(".request.json")
        if name not in reports:
            continue
        path = member_path(out, name)
        path.parent.mkdir(parents=True, exist_ok=replace)
        path.write_text(json.dumps(reports[name]))
        entry["report"] = str(path.relative_to(out))
    (out / "batch-set.json").write_text(json.dumps(batch))
    return batch


def assert_refused(out, *needles):
    try:
        mr.main(out)
    except ValueError as exc:
        assert all(n in str(exc) for n in needles), str(exc)
    else:
        raise AssertionError(f"Published despite {needles}")
    assert not (out / "grade.json").exists() and not (out / "record.md").exists()


def test_report_requires_the_expected_load():
    tx = report(tx_report("typ")["corners"][:1])
    deck = (mr.bench / (TX[0] + ".sp")).read_bytes()
    changed = deck.replace(b"Rload padp padn 100", b"Rload padp padn 50")
    assert changed != deck
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp)
        for digest in (hashlib.sha256(changed).hexdigest(), mr.rc.sha(mr.bench / (TX[1] + ".sp")), None):
            tx["environment"] = {"netlist_sha256": digest} if digest else {}
            write_members(out, {TX[0]: tx}, replace=True)
            assert_refused(out, TX[0], "netlist_sha256")

        tx["environment"]["netlist_sha256"] = hashlib.sha256(deck).hexdigest()
        write_members(out, {TX[0]: tx}, replace=True)
        grade, _ = mr.main(out)
        assert len(grade["r5"]) == 1


def test_ctle_requires_the_complete_circuit():
    ct = report(ctle_report(10.5)["corners"][:1], CTLE)
    env = ct["environment"]
    deck, circuit = env["netlist_closure"]
    source = (mr.repo / circuit["path"]).read_bytes()
    modified = source.replace(b"Rca hpp vcm ", b"Rca hpp vss ", 1)
    assert modified != source
    other = dict(circuit, sha256=hashlib.sha256(modified).hexdigest())
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp)
        for closure in ([deck, other], [deck], None, [deck, circuit, other]):
            env["netlist_closure"] = closure
            write_members(out, {CTLE: ct}, replace=True)
            assert_refused(out, CTLE, "netlist_closure")

        env["netlist_closure"] = [deck, circuit]
        write_members(out, {CTLE: ct}, replace=True)
        grade, _ = mr.main(out)
        assert len(grade["r10"]) == 1


def test_lone_report_without_a_batch_envelope_is_refused():
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp)
        write_requests(out)
        (out / (CTLE + ".report.json")).write_text(json.dumps(ctle_report(10.5)))
        assert_refused(out, "batch-set.json")


def test_collection_time_hashes_need_corroboration():
    at = "client-at-collection"
    bare = {"job_id": "j"}
    for scopes, remote, accepted in (
        ((at, at), bare, False),
        ((at, None), bare, False),
        ((at, "staged"), dict(bare, netlist_closure_verified_by="worker"), True),
        ((at, at), {"fleet": [dict(bare, netlist_closure_verified_by="receipt")]}, True),
        (("staged", None), {"fleet": [dict(bare, client_submitted_at=None), None]}, False),
        (("staged", None), {"fleet": [dict(bare, client_submitted_at="2000-01-01T00:00:00Z")]}, True),
        (("staged", "staged"), dict(bare, client_submitted_at="2000-01-01T00:00:00Z"), True),
    ):
        ct = report(ctle_report(10.5)["corners"][:1], CTLE)
        sha_scope, closure_scope = scopes
        ct["environment"].update(netlist_sha256_scope=sha_scope, remote=remote)
        if closure_scope:
            ct["environment"]["netlist_closure_scope"] = closure_scope
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp)
            write_members(out, {CTLE: ct})
            if accepted:
                grade, _ = mr.main(out)
                assert len(grade["r10"]) == 1
            else:
                assert_refused(out, CTLE, "collection time")


def test_executed_request_binds_sections_measurements_and_corners():
    ct = report(ctle_report(10.5)["corners"], CTLE)
    name = CTLE + ".request.json"
    canonical = json.loads((mr.bench / name).read_text())

    def wrong_sections(req):
        by_name = {p["name"]: p for p in req["corners"]["process"]}
        by_name["hbt_wcs"]["sections"] = by_name["hbt_bcs"]["sections"]

    def moved_reference(req):
        card = next(m for m in req["measurements"] if m["name"] == "ctle_c0_g0p1g_db")
        card["spice"] = card["spice"].replace("at=100000000", "at=30000000")
        assert "at=30000000" in card["spice"]

    def extra_temperature(req):
        req["corners"]["temperature_c"].append(85)

    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp)
        write_members(out, {CTLE: ct})
        path = out / "inputs/sim/bench" / name
        for change in (wrong_sections, moved_reference, extra_temperature):
            req = json.loads(json.dumps(canonical))
            change(req)
            path.write_text(json.dumps(req))
            assert_refused(out, CTLE, "submitted request differs")
        # A legacy runner could archive the right request and dispatch a different one.
        legacy = out / "requests" / name
        legacy.parent.mkdir()
        legacy.write_text(json.dumps(canonical))
        path.unlink()
        assert_refused(out, CTLE, "no submitted request snapshot")

        # A verified subset grades, and only the corners it ran.
        req = json.loads(json.dumps(canonical))
        req["corners"].update(process=req["corners"]["process"][2:], supply_v={"vdd": [1.08]}, temperature_c=[-40])
        path.write_text(json.dumps(req))
        grade, _ = mr.main(out)
        assert list(grade["r10"]) == ["hbt_wcs/1.080V/-40C"]
        assert grade["input_sha256"][str(path.relative_to(out))] == mr.rc.sha(path)


def test_lost_shard_keeps_the_surviving_grades():
    for job, accepted in (("returned", True), ("foreign", False)):
        tx = report(tx_report("typ")["corners"][:1])
        ct = report(ctle_report(10.5)["corners"][:1], CTLE)
        ct["environment"]["remote"] = {"fleet": [{"job_id": job}, None]}
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp)
            batch = write_members(out, {TX[0]: tx, CTLE: ct})
            batch["requests"][-1]["job_ids"] = ["returned", "lost"]
            (out / "batch-set.json").write_text(json.dumps(batch))
            if not accepted:
                assert_refused(out, "job IDs disagree")
                continue
            grade, text = mr.main(out)
            assert len(grade["r5"]) == len(grade["r10"]) == len(grade["combined"]) == 1
            assert "1 shard(s) returned no worker record" in text


def test_original_member_is_authoritative_and_conflicting_copy_refuses():
    tx = report(tx_report("typ")["corners"][:1])
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp)
        batch = write_members(out, {TX[0]: tx})
        original = member_path(out, TX[0])
        recovered = out / (TX[0] + ".report.json")
        # A changed load can change the swing classification while still passing
        # the simulator. Reproduce the conflicting-copy case with synthetic data.
        tx["environment"]["netlist_sha256"] = "1" * 64
        for m in tx["corners"][0]["measurements"]:
            if m["name"] in ("ffe0_ss_hi_v", "ffe0_ss_lo_v"):
                m["value"] *= 0.65
        recovered.write_text(json.dumps(tx))
        for path in (batch["requests"][0]["report"], recovered.name):
            batch["requests"][0]["report"] = path
            (out / "batch-set.json").write_text(json.dumps(batch))
            try:
                mr.main(out)
            except ValueError as exc:
                assert "Conflicting reports" in str(exc)
            else:
                raise AssertionError("Published a different circuit's report")
            assert not (out / "grade.json").exists() and not (out / "record.md").exists()
        recovered.write_bytes(original.read_bytes())
        grade, text = mr.main(out)
        row, = grade["r5"].values()
        assert math.isclose(row["codes"][0]["swing"], 0.4)
        assert "smallest swing 400.0 mVppd" in text


def test_original_member_layout_needs_no_flat_copy():
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp)
        write_members(out, {TX[0]: report(tx_report("typ")["corners"][:1])})
        grade, text = mr.main(out)
        assert len(grade["r5"]) == 1
        original = member_path(out, TX[0])
        assert grade["input_sha256"][str(original.relative_to(out))] == hashlib.sha256(original.read_bytes()).hexdigest()
        assert not (out / (TX[0] + ".report.json")).exists()
        assert str(original.relative_to(out)) in text


def test_late_report_identity_preserves_independent_grades():
    valid_job = {"job_id": "late-ctle"}
    for remote, deck_member, accepted in (
        (valid_job, CTLE, True),
        (valid_job, TX[0], False),
        ({"fleet": [{"job_id": "late-ctle"}, {"job_id": "late-ctle-2"}]}, CTLE, True),
        ({"job_id": "another-request"}, CTLE, False),
        ({"fleet": [{"job_id": "late-ctle"}, {"job_id": "another-request"}]}, CTLE, False),
        ({"fleet": [{"job_id": "late-ctle"}, {}]}, CTLE, False),
        ({}, CTLE, False),
    ):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp)
            tx = report(tx_report("typ")["corners"][:1])
            tx["environment"]["remote"] = {"job_id": "tx-timely"}
            ct = report(ctle_report(10.5)["corners"][:1], deck_member)
            ct["environment"]["remote"] = remote
            batch = write_members(out, {TX[0]: tx, CTLE: ct})
            batch["requests"][0]["job_ids"] = ["tx-timely"]
            entry = batch["requests"][-1]
            entry.update(status="error", report=None, exit_code=4, job_id=None,
                         job_ids=["late-ctle", "late-ctle-2", "retired-attempt"],
                         expected_report=str(member_path(out, CTLE).relative_to(out)),
                         error={"code": "not_launched", "message": "pending budget exceeded"})
            batch_path = out / "batch-set.json"
            batch_path.write_text(json.dumps(batch))
            original = batch_path.read_bytes()
            grade, text = mr.main(out)
            assert batch_path.read_bytes() == original
            assert len(grade["r5"]) == 1
            assert len(grade["r10"]) == len(grade["combined"]) == int(accepted)
            outcome = "Late report accepted" if accepted else "Late report excluded"
            assert outcome in grade["late_reports"][CTLE] and outcome in text
            assert f"{CTLE}.request.json | error | not_launched |" in text
            assert "NO REPORT" not in "\n".join(line for line in text.splitlines() if CTLE in line)


def test_completed_report_job_id_must_match_batch():
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp)
        tx = report(tx_report("typ")["corners"][:1])
        tx["environment"]["remote"] = {"job_id": "foreign"}
        batch = write_members(out, {TX[0]: tx})
        batch["requests"][0]["job_ids"] = ["expected"]
        (out / "batch-set.json").write_text(json.dumps(batch))
        try:
            mr.main(out)
        except ValueError as exc:
            assert "job IDs disagree" in str(exc)
        else:
            raise AssertionError("Published an unrelated member's report")
        assert not (out / "grade.json").exists() and not (out / "record.md").exists()


def test_interrupted_publication_retries_and_preserves_surviving_grade():
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp)
        write_members(out, {TX[0]: report(tx_report("typ")["corners"][:1])})
        grade, md = out / "grade.json", out / "record.md"
        real_link = os.link

        def interrupt_after_first_link(src, dst):
            real_link(src, dst)
            raise KeyboardInterrupt

        with patch.object(mr.os, "link", interrupt_after_first_link):
            try:
                mr.main(out)
            except KeyboardInterrupt:
                pass
            else:
                raise AssertionError("Expected an interruption after the first link")
        assert grade.exists() and not md.exists()
        original = grade.read_bytes()
        result, text = mr.main(out)
        assert grade.read_bytes() == original and md.read_text() == text
        assert result["rendered_record_sha256"] == hashlib.sha256(md.read_bytes()).hexdigest()


def test_retry_preserves_markdown_and_erratum_and_refuses_completed_record():
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp)
        md, grade = out / "record.md", out / "grade.json"
        (out / "batch-set.json").write_text(json.dumps(envelope({})))
        mr.main(out)
        md.write_text(md.read_text() + "\n## Erratum (2000-01-02): corrected tool pin.\n")
        original = {path: path.read_bytes() for path in (md, grade)}
        grade.unlink()  # emulate recovery when only the Markdown survived
        mr.main(out)
        assert all(path.read_bytes() == content for path, content in original.items())
        try:
            mr.main(out)
        except FileExistsError as exc:
            assert "append-only" in str(exc)
        else:
            raise AssertionError("Published an already complete record")
        assert all(path.read_bytes() == content for path, content in original.items())


def test_retry_rejects_changed_inputs_with_either_surviving_output():
    for survivor, missing in (("grade.json", "record.md"), ("record.md", "grade.json")):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp)
            tx = report(tx_report("typ")["corners"][:1])
            write_members(out, {TX[0]: tx})
            mr.main(out)
            original = (out / survivor).read_bytes()
            (out / missing).unlink()
            # Same measurement values, changed tool provenance.
            tx["provenance"]["klt_git_commit"] = "def"
            member_path(out, TX[0]).write_text(json.dumps(tx))
            try:
                mr.main(out)
            except ValueError as exc:
                assert "disagrees with the current inputs" in str(exc)
            else:
                raise AssertionError("Recovered publication from changed inputs")
            assert (out / survivor).read_bytes() == original and not (out / missing).exists()


def test_retry_rejects_corrupted_survivor():
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp)
        (out / "batch-set.json").write_text(json.dumps(envelope({})))
        for name, missing in (("grade.json", "record.md"), ("record.md", "grade.json")):
            survivor = out / name
            survivor.write_text("wrong output\n")
            try:
                mr.main(out)
            except ValueError as exc:
                assert "disagrees with the current inputs" in str(exc)
            else:
                raise AssertionError("Published with a corrupted surviving output")
            assert survivor.read_text() == "wrong output\n" and not (out / missing).exists()
            survivor.unlink()


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok " + name)
