#!/usr/bin/env python3
"""Renderer tests for sim/bench/make_record_f4.py (issue #460, review of PR #465).

    uv run --no-project --with "numpy==2.3.4" -- python -I sim/bench/test_make_record_f4.py

Feeds synthetic klt reports (made-up numbers, no simulation) to the renderer in a scratch record
directory: the record it writes is append-only evidence, so every conclusion in its prose has to
follow from the data, including when only some of the four requests return.
"""
import json
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import make_record_f4 as mr  # noqa: E402

TX = mr.MEMBERS[:3]
CTLE = mr.MEMBERS[3]


def meas(d):
    return [{"name": k, "value": v} for k, v in d.items()]


def report(corners):
    return {"status": "pass", "passed": len(corners), "corner_count": len(corners), "errored": 0,
            "environment": {"netlist_sha256": "0" * 64}, "corners": corners,
            "provenance": {"klt_version": "9.9.9", "klt_git_commit": "abc"}}


def grid(proc):
    return ["%s/%.3fV/%dC" % (proc, v, t) for v in mr.gen_f4.SUPPLY_V for t in mr.gen_f4.TEMPERATURE_C]


def tx_report(proc):
    d = {}
    for k in mr.CODES:
        swing = 0.2 - 0.03 * k                                  # half-swing, V
        d.update({"ffe%d_ss_lo_v" % k: -swing, "ffe%d_ss_hi_v" % k: swing,
                  "ffe%d_tr_hi_v" % k: 0.2, "ffe%d_tr_lo_v" % k: -0.2, "ffe%d_vbn_v" % k: 0.9})
        for j in range(mr.NS):
            u = j // mr.M                                       # UI index: -1..+5
            d["ffe%d_h%03d" % (k, j)] = -swing + (0.4 if u == 1 else -0.02 * k if u == 2 else 0.0)
    return report([{"corner_id": c, "status": "pass", "measurements": meas(d)} for c in grid(proc)])


def ctle_report(c7_db):
    d = {}
    for k in range(8):
        for f in mr.FREQS:
            tag = mr.gen_f4.freq_tag(f)
            d["ctle_c%d_g%s_db" % (k, tag)] = c7_db * k / 7.0 if f == 5e9 else 0.0
            d["ctle_c%d_re%s_v" % (k, tag)] = 1.0
            d["ctle_c%d_im%s_v" % (k, tag)] = 0.0
    return report([{"corner_id": c, "status": "pass", "measurements": meas(d)}
                   for p in mr.PROC.values() for c in grid(p)])


def run(reports):
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp) / "20000101-000000-test-f4-ffe-ctle"
        out.mkdir()
        for name, rep in reports.items():
            (out / (name + ".report.json")).write_text(json.dumps(rep))
        return mr.main(out)


def full(c7_db=8.0):
    reps = {m: tx_report(p) for m, p in zip(TX, mr.PROC)}
    reps[CTLE] = ctle_report(c7_db)
    return reps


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
    assert "Graded corners: 18 of 27" in text and "hbt_wcs/1.080V/-40C" in text


def test_no_report_says_so_and_names_the_pinned_klt():
    grade, text = run({})
    assert not (grade["r5"] or grade["r10"] or grade["combined"])
    assert "no transistor-level result" in text and "`None`" not in text
    assert mr.tool["klt_install"] in text


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok " + name)
