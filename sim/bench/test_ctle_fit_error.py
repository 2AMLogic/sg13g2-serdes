#!/usr/bin/env python3
"""Self-test for sim/bench/ctle_fit_error.py (issue #485).

    python3 -I sim/bench/test_ctle_fit_error.py

Synthetic dense responses for the arithmetic and the refusals, then the committed record for the
composition with the link benches' own eye. Every figure is simulated or extrapolated, never measured.
"""
import argparse
import contextlib
import io
import json
import pathlib
import re
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import numpy as np  # noqa: E402

import ctle_fit_error as cf  # noqa: E402
import linkcore as lc  # noqa: E402

CORNER = "hbt_typ/1.200V/27C"
FREQS = [0.01, 0.03, 0.1, 0.2, 0.3, 0.5, 0.7, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0]
FIT = (-16.0, -8.0, -6.0)


def synthetic():
    """(fits, dense) for one corner and eight codes whose dense response IS the three-point model."""
    fits = {"c0": {code: (-16.0 + 0.1 * code, -8.0 + 0.5 * code, -6.0 + 0.5 * code) for code in range(8)}}
    dense = {"c0": {}}
    for code, pts in fits["c0"].items():
        model = lc.ctle_gain_db(np.asarray(FREQS), np.asarray(pts))
        dense["c0"][code] = {g: float(model[k]) for k, g in enumerate(FREQS)}
    return fits, dense


def dense_report(closure_sha, gains=None, magnitude=None):
    """A minimal dense AC report with one passing corner: code 0 at the three fit frequencies, its
    re / im pair consistent with each magnitude in dB unless `magnitude` overrides one card."""
    measurements = []
    for g, tag in ((0.1, "0p1"), (2.5, "2p5"), (5.0, "5")):
        gain = float(lc.ctle_gain_db(np.array([g]), np.array(FIT))[0]) if g not in (gains or {}) else gains[g]
        measurements += [{"name": f"ctle_c0_g{tag}g_db", "value": gain},
                         {"name": f"ctle_c0_re{tag}g_v", "value": 10 ** (gain / 20)},
                         {"name": f"ctle_c0_im{tag}g_v", "value": 0.0}]
    if magnitude is not None:
        measurements[magnitude[0]]["value"] = magnitude[1]
    return {"status": "pass", "corners": [{"corner_id": "c0", "status": "pass", "measurements": measurements}],
            "environment": {"netlist_closure": [{"path": lc.CTLE_NETLIST, "sha256": closure_sha}]}}


def write_record(tmp, report, name="record"):
    rec = pathlib.Path(tmp) / name
    rec.mkdir()
    (rec / cf.DENSE).write_text(json.dumps(report))
    return rec


def refused(message, fn, *args):
    try:
        fn(*args)
    except SystemExit as exc:
        assert message in str(exc), exc
    else:
        raise AssertionError(f"accepted where '{message}' was owed")


def main_out(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = cf.main(list(argv))
    return rc, buf.getvalue()


def eye(code_pts):
    """The link benches' R15 eye without CDR jitter for one corner's code: linkcore's one composition."""
    p, c0 = lc.pulse_response("CH-A", 10.0, np.asarray(code_pts))
    return lc.corner_eye(lc.isi_pmfs(p, c0), 0.25, 0.002, 0.0, lc.jitter_kernel(0.02, 0.0625))[1]


def test_dense_gain_db_is_the_model_when_the_dense_points_are_the_fit_points():
    pts = np.array([-15.6656, -2.50731, -1.09836])
    f = np.geomspace(0.005, 15.0, 200)
    np.testing.assert_allclose(cf.dense_gain_db(f, cf.FIT_POINTS, pts), lc.ctle_gain_db(f, pts), atol=1e-12)
    # a dense point between the fit points replaces the straight line there; the roll-off continues
    # from the last dense point
    bumped = [pts[0], pts[1] + 1.0, pts[2]]
    assert cf.dense_gain_db(np.array([0.5]), [0.1, 0.5, 5.0], bumped)[0] == pts[1] + 1.0
    assert cf.dense_gain_db(np.array([50.0]), [0.1, 0.5, 5.0], bumped)[0] == pts[2] - 20.0


def test_fit_error_is_model_minus_dense_at_every_dense_frequency():
    fits, dense = synthetic()
    dense["c0"][5][0.5] -= 2.0               # the dense response is 2 dB below the model at 0.5 GHz
    dense["c0"][0][4.0] += 0.5               # and 0.5 dB above it at 4 GHz
    err = cf.fit_errors(fits, dense, FREQS)
    assert err["c0"][5][FREQS.index(0.5)] == 2.0 and err["c0"][0][FREQS.index(4.0)] == -0.5
    assert np.abs(err["c0"][1]).max() == 0.0
    assert all(err["c0"][5][FREQS.index(g)] == 0.0 for g in cf.FIT_POINTS)


def test_the_reports_must_agree_at_the_fit_frequencies():
    fits, dense = synthetic()
    assert cf.check_fit_points(fits, dense) == 0.0
    dense["c0"][7][2.5] -= 0.2
    refused("differ by 0.2000 dB", cf.check_fit_points, fits, dense)
    dense["c0"][7].pop(5.0)
    refused("lacks 5 GHz", cf.check_fit_points, fits, dense)
    del dense["c0"]
    refused("not in the dense report", cf.check_fit_points, fits, dense)


def test_a_dense_report_on_another_ctle_is_refused():
    with tempfile.TemporaryDirectory() as tmp:
        refused("stale", cf.dense_response, write_record(tmp, dense_report("0" * 64)))


def test_the_dense_magnitude_must_agree_with_its_re_im_pair():
    sha = cf.committed_ctle_sha()
    with tempfile.TemporaryDirectory() as tmp:
        rec = write_record(tmp, dense_report(sha, gains={2.5: -7.0}))
        assert cf.dense_response(rec)["c0"][0] == {0.1: -16.0, 2.5: -7.0, 5.0: -6.0}
        bad = write_record(tmp, dense_report(sha, magnitude=(3, -4.0)), "bad")
        refused("disagrees with its re / im pair", cf.dense_response, bad)


def test_the_dense_frequency_list_must_be_the_same_for_every_corner_and_code():
    fits, dense = synthetic()
    assert cf.dense_grid(dense) == FREQS
    dense["c0"][3].pop(4.5)
    refused("frequency list differs", cf.dense_grid, dense)


def test_report_names_the_worst_point_and_shows_the_eye_effect():
    fits, dense = synthetic()
    dense["c0"][5][0.5] -= 2.0
    args = argparse.Namespace(channel="CH-A", rate=10.0, swing_mvppd=500.0, ctle_code=7, corners="c0")
    text = cf.report(args, pathlib.Path("20260101-000000-abcdef0-vce"), fits, dense, FREQS, FREQS + [15.0], "sha")
    assert "max |error| 2.000 dB (code 5, 0.5 GHz, c0)" in text
    assert "16 x 1 corners x 8 codes" in text and "23 frequencies" not in text and "17 frequencies" in text
    row = next(l for l in text.splitlines() if l.startswith("c0 "))
    three, wide = (float(x) for x in re.findall(r"([+-]\d+\.\d+) UI", row)[:2])
    assert f"{three:+.3f}" == f"{eye(fits['c0'][7])['width']:+.3f}"     # the link benches' own eye
    assert not np.isnan(wide)


def test_the_committed_record_runs_and_matches_the_link_bench_eye():
    rec = lc.latest_rx_record()
    rc, out = main_out(str(rec), "--corners", CORNER)
    assert rc == 0 and rec.name in out and "27 corners" in out
    fits, _ = lc.ctle_fits(rec)
    row = next(l for l in out.splitlines() if l.startswith(CORNER))
    assert f"{eye(fits[CORNER][7])['width']:+.3f} UI" in row, (row, eye(fits[CORNER][7]))
    assert "nothing below is measured" in out and "UNFITTED ASSUMPTION" in out
    with contextlib.redirect_stdout(io.StringIO()):
        refused("unknown corner", cf.main, [str(rec), "--corners", "no/such/corner"])


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
