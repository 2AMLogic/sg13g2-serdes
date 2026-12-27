#!/usr/bin/env python3
"""Error of the link benches' three-point CTLE fit against the dense AC response (issue #485).

    python3 -I sim/bench/ctle_fit_error.py [<rx record dir>] [--corners full|<corner id>]
                                        [--channel CH-A|CH-B] [--rate 10] [--swing-mvppd 500] [--ctle-code 7]

The behavioural link benches (sim/bench/link_bench.py, DR-002 chain) fit each corner's CTLE as
|H| piecewise-linear in log10(f) through the ctle_ac record's gain at 0.1 / 2.5 / 5 GHz
(linkcore.ctle_gain_db). This script quantifies that fit where the same record also holds the dense
AC report `f4_ctle_ac_dense.report.json` (23 frequencies, 10 MHz to 15 GHz):

  * the model minus the dense |H| in dB at every dense frequency up to 5 GHz, per code and
    corner: the largest absolute error, where it occurs and the RMS over all of them;
  * what the error does to the R15 eye: the 1e-12 width with the three-point model and with the
    dense response up to 5 GHz in its place. Both keep the link model's -20 dB/dec roll-off above
    5 GHz, so only the fit error differs; the eye is the R15 composition without CDR jitter.

Both reports must be bound to the committed CTLE (the check ctle_fits applies to ctle_ac) and
must agree at the three fit frequencies. Every figure is simulated or extrapolated, never measured.
"""
import argparse
import hashlib
import json
import math
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import numpy as np  # noqa: E402

import linkcore as lc  # noqa: E402

DENSE = "f4_ctle_ac_dense.report.json"
FIT_POINTS = (0.1, 2.5, 5.0)
F_MAX_GHZ = 5.0
FIT_TOL_DB = 0.01          # the two reports are one deck and the same cards at the fit frequencies
MAG_TOL_DB = 0.01          # the dense _db card against its own re / im pair
GAIN = re.compile(r"^ctle_c([0-7])_g(.+?)g_db$")


def ghz_of(tag):
    return float(tag.replace("p", "."))


def committed_ctle_sha():
    return hashlib.sha256((lc.REPO / lc.CTLE_NETLIST).read_bytes()).hexdigest()


def bound_hash(report, label):
    """The CTLE include hash a report recorded, refusing a report that measured another CTLE."""
    closure = report.get("environment", {}).get("netlist_closure", [])
    measured = next((e.get("sha256") for e in closure if e.get("path") == lc.CTLE_NETLIST), None)
    have = committed_ctle_sha()
    if measured != have:
        raise SystemExit(
            f"ctle_fit_error: the {label} report is stale: it was measured on {lc.CTLE_NETLIST} sha256 "
            f"{measured}, but the committed CTLE is {have}. Re-run the record.")
    return have


def dense_response(rec):
    """{corner_id: {code: {GHz: |H| dB}}} from the dense AC report, bound to the committed CTLE."""
    rep = json.loads((rec / DENSE).read_text())
    bound_hash(rep, "dense AC")
    out = {}
    for c in rep["corners"]:
        if c.get("status") != "pass":
            continue
        v = {m["name"]: m["value"] for m in c["measurements"] if m["value"] is not None}
        codes = out.setdefault(c["corner_id"], {})
        for name, gain in v.items():
            m = GAIN.match(name)
            if not m:
                continue
            code, tag = int(m.group(1)), m.group(2)
            re_v, im_v = v.get(f"ctle_c{code}_re{tag}g_v"), v.get(f"ctle_c{code}_im{tag}g_v")
            if re_v is None or im_v is None or abs(20 * math.log10(math.hypot(re_v, im_v)) - gain) > MAG_TOL_DB:
                raise SystemExit(f"ctle_fit_error: {rec.name}: {c['corner_id']} {name} disagrees with its re / im pair")
            codes.setdefault(code, {})[ghz_of(tag)] = gain
    if not out:
        raise SystemExit(f"ctle_fit_error: {rec.name}: {DENSE} holds no passing corner")
    return out


def dense_grid(dense):
    """The dense frequency list every corner and code reports, ascending."""
    grid = None
    for codes in dense.values():
        for response in codes.values():
            fs = sorted(response)
            if grid is None:
                grid = fs
            elif fs != grid:
                raise SystemExit("ctle_fit_error: the dense report's frequency list differs between corners or codes")
    return grid


def check_fit_points(fits, dense):
    """ctle_ac and the dense report are one deck: their gains must agree at the three fit frequencies."""
    worst = 0.0
    for cid, codes in fits.items():
        if cid not in dense:
            raise SystemExit(f"ctle_fit_error: corner {cid} is in ctle_ac but not in the dense report")
        for code, pts in codes.items():
            for f, gain in zip(FIT_POINTS, pts):
                d = dense[cid][code].get(f)
                if d is None:
                    raise SystemExit(f"ctle_fit_error: the dense report lacks {f:g} GHz at {cid}, code {code}")
                worst = max(worst, abs(gain - d))
    if worst > FIT_TOL_DB:
        raise SystemExit(f"ctle_fit_error: ctle_ac and the dense report differ by {worst:.4f} dB at a fit frequency "
                         f"(limit {FIT_TOL_DB} dB): they do not describe one response")
    return worst


def fit_errors(fits, dense, freqs):
    """{corner_id: {code: ndarray of model minus dense, dB, aligned with freqs}}."""
    f = np.asarray(freqs, dtype=float)
    return {cid: {code: lc.ctle_gain_db(f, np.asarray(pts)) - np.array([dense[cid][code][g] for g in freqs])
                  for code, pts in codes.items()}
            for cid, codes in fits.items()}


def dense_gain_db(f_ghz, f_pts, g_pts):
    """|H| in dB of the dense response: linear in log10(f) through the dense points up to 5 GHz, then
    the link model's own -20 dB/dec continuation from the last of them (linkcore.ctle_gain_db above 5 GHz)."""
    f_pts, g_pts = np.asarray(f_pts, dtype=float), np.asarray(g_pts, dtype=float)
    g = np.interp(np.log10(np.maximum(f_ghz, 1e-3)), np.log10(f_pts), g_pts)
    hi = np.asarray(f_ghz) > f_pts[-1]
    return np.where(hi, g_pts[-1] - 20.0 * np.log10(np.maximum(f_ghz, f_pts[-1]) / f_pts[-1]), g)


def eye_widths(args, fits, dense, freqs):
    """[(corner, width with the three-point model, width with the dense response)] of the R15 eye at
    BER 1e-12 (dual-Dirac wall fit) without CDR jitter, both through linkcore's one composition."""
    kernel = lc.jitter_kernel(lc.ASSUMPTIONS["rj_ui"], lc.ASSUMPTIONS["dj_uipp"])
    amp_v, sigma_v = args.swing_mvppd / 2e3, lc.ASSUMPTIONS["sigma_noise_mv"] / 1e3
    channel_only, _ = lc.pulse_response(args.channel, args.rate, None)     # the same pulse grid
    n = len(channel_only)
    f = np.fft.rfftfreq(n, 1.0 / args.rate / lc.M)
    corners = list(fits) if args.corners == "full" else [args.corners]
    out = []
    for cid in corners:
        three_point, _ = lc.pulse_response(args.channel, args.rate, np.asarray(fits[cid][args.ctle_code]))
        g_pts = np.array([dense[cid][args.ctle_code][g] for g in freqs])
        dense_p = np.fft.irfft(np.fft.rfft(channel_only) * 10 ** (dense_gain_db(f, freqs, g_pts) / 20.0), n)
        widths = []
        for p in (three_point, dense_p):
            _, ext = lc.corner_eye(lc.isi_pmfs(p, int(np.argmax(p))), amp_v, sigma_v, 0.0, kernel)
            widths.append(ext["width"] if ext["ok"] else float("nan"))
        out.append((cid, widths[0], widths[1]))
    return out


def report(args, rec, fits, dense, freqs, grid, ctle_sha):
    err = fit_errors(fits, dense, freqs)
    corners = sorted(err)
    every = np.concatenate([err[cid][code] for cid in corners for code in range(8)])
    worst_i = int(np.argmax(np.abs(every)))
    worst = (corners[worst_i // (8 * len(freqs))], worst_i // len(freqs) % 8, freqs[worst_i % len(freqs)])
    lo = [k for k, g in enumerate(freqs) if FIT_POINTS[0] < g < FIT_POINTS[1]]
    hi = [k for k, g in enumerate(freqs) if FIT_POINTS[1] <= g <= FIT_POINTS[2]]
    lo_max = max(float(np.abs(err[cid][code][lo]).max()) for cid in corners for code in range(8))
    hi_max = max(float(np.abs(err[cid][code][hi]).max()) for cid in corners for code in range(8))
    rms = lambda e: math.sqrt(float((np.asarray(e) ** 2).mean()))  # noqa: E731
    L = ["== CTLE three-point fit error against the dense AC response ==  (nothing below is measured)",
         f"record     : sim/rx/records/{rec.name}",
         f"reports    : ctle_ac.report.json (gain at {FIT_POINTS[0]:g} / {FIT_POINTS[1]:g} / {FIT_POINTS[2]:g} GHz per code, "
         f"the link benches' fit points; {len(fits)} corners)",
         f"             {DENSE} ({len(grid)} frequencies from {grid[0]:g} to {grid[-1]:g} GHz; the {len(freqs)} up to "
         f"{F_MAX_GHZ:g} GHz are compared)",
         f"CTLE       : {lc.CTLE_NETLIST} sha256 {ctle_sha}; both reports are bound to it and agree at the three "
         f"fit points within {check_fit_points(fits, dense):.4f} dB",
         f"model      : linkcore.ctle_gain_db, |H| piecewise-linear in log10(f) through the three points",
         f"error      : model - dense |H|, dB, at the dense frequencies; {len(freqs)} x {len(fits)} corners x 8 codes",
         "",
         f"Overall    : max |error| {np.abs(every).max():.3f} dB (code {worst[1]}, {worst[2]:g} GHz, {worst[0]}); "
         f"RMS {rms(every):.3f} dB; |error| <= 0.5 dB at {100 * float((np.abs(every) <= 0.5).mean()):.1f} % of the points",
         "",
         "Per code over all corners:", "",
         "  code   max |error| dB   at GHz   corner                        RMS dB   mean error 2.5..5 GHz",
         "  ----   ---------------   ------   ---------------------------   ------   ---------------------"]
    for code in range(8):
        e = np.array([err[cid][code] for cid in corners])
        i = int(np.argmax(np.abs(e)))
        L.append(f"  {code}      {np.abs(e).max():13.3f}   {freqs[i % len(freqs)]:6g}   {corners[i // len(freqs)]:27s}  "
                 f"{rms(e):6.3f}   {float(e[:, hi].mean()):+19.3f}")
    L += ["",
          f"Mean signed error by frequency (dB), code {args.ctle_code}, all {len(corners)} corners:", "",
          "  GHz  " + "  ".join(f"{g:>6g}" for g in freqs),
          "  err  " + "  ".join(f"{v:+6.2f}" for v in np.array([err[cid][args.ctle_code] for cid in corners]).mean(axis=0)),
          "",
          f"Between {FIT_POINTS[0]:g} and {FIT_POINTS[1]:g} GHz the model's straight line in log10(f) joins the flat "
          f"low-frequency plateau to the boosted band; the dense response turns between the two, so the model reads high "
          f"by up to {lo_max:.2f} dB (any code, any corner). From {FIT_POINTS[1]:g} to {FIT_POINTS[2]:g} GHz the two "
          f"agree within {hi_max:.2f} dB. Above {F_MAX_GHZ:g} GHz neither is fitted: both roll off at 20 dB/dec "
          f"(UNFITTED ASSUMPTION).",
          "",
          f"Eye effect: the R15 composition without CDR jitter, {args.channel} at {args.rate:g} Gb/s, "
          f"{args.swing_mvppd:g} mVppd, CTLE code {args.ctle_code}, sampler noise "
          f"{lc.ASSUMPTIONS['sigma_noise_mv']:g} mV rms (UNFITTED ASSUMPTION); width at BER 1e-12 extrapolated "
          f"(dual-Dirac Q-scale wall fit, BER 1e-9..1e-4). The dense column replaces the three-point model with the "
          f"dense response up to {F_MAX_GHZ:g} GHz and keeps the -20 dB/dec roll-off above it.",
          "",
          "corner                  3-point      dense <= 5 GHz   difference",
          "---------------------   ----------   ---------------   ----------"]
    eyes = eye_widths(args, fits, dense, freqs)
    for cid, a, b in eyes:
        L.append(f"{cid:22s}   {a:+9.3f} UI   {b:+14.3f} UI   {b - a:+8.3f} UI")
    ok = [(cid, a, b) for cid, a, b in eyes if not (math.isnan(a) or math.isnan(b))]
    if ok:
        wa, wb = min(ok, key=lambda r: r[1]), min(ok, key=lambda r: r[2])
        L += ["", f"worst 3-point width {wa[1]:+.3f} UI ({wa[0]}); worst dense width {wb[2]:+.3f} UI ({wb[0]}); "
                 f"largest |difference| {max(abs(b - a) for _, a, b in ok):.3f} UI over {len(ok)} corners"]
    else:
        L += ["", "no corner produced a width under both models"]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("record", nargs="?", default=None, help="rx record dir holding both reports (default: newest)")
    ap.add_argument("--corners", default="full", help="full (every ctle_ac corner) | a corner id, for the eye table")
    ap.add_argument("--channel", default="CH-A", choices=sorted(lc.channel_model.CHANNELS))
    ap.add_argument("--rate", type=float, default=10.0, help="Gb/s")
    ap.add_argument("--swing-mvppd", type=float, default=500.0, help="pad swing")
    ap.add_argument("--ctle-code", type=int, default=7, choices=range(8))
    args = ap.parse_args(argv)
    rec = pathlib.Path(args.record).resolve() if args.record else lc.latest_rx_record()
    fits, _ = lc.ctle_fits(rec)
    dense = dense_response(rec)
    freqs = [g for g in dense_grid(dense) if g <= F_MAX_GHZ]
    if args.corners != "full" and args.corners not in fits:
        sys.exit(f"ctle_fit_error: unknown corner '{args.corners}'")
    print(report(args, rec, fits, dense, freqs, dense_grid(dense), committed_ctle_sha()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
