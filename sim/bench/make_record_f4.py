#!/usr/bin/env python3
"""Grade the F4 benches and render record.md for a sim/bench/records/<id>-f4-ffe-ctle/ directory (issue #460).

    python3 -I sim/bench/make_record_f4.py sim/bench/records/<id>

Reads the directory's klt sim reports (f4_ffe_pulse_{typ,bcs,wcs}, f4_ctle_ac_dense), the bench
generator sim/bench/gen_f4.py (deck geometry and frequency list, so the record cannot disagree
with the deck), spec/channel/channel_model.py (CH-A), sim/pdk.json and layout/toolchain.json.
Publishes grade.json and record.md beside the reports once. Each section is graded over the corners its
own reports hold: R5 needs the FFE reports, R10 the CTLE report, the combined response both.
Every number is simulated, never measured,
and R5 / R10 are PROPOSED rows (issue #2, not ratified).
"""
import importlib.util
import json
import math
import os
import pathlib
import sys
import tempfile

import numpy as np

bench = pathlib.Path(__file__).resolve().parent
repo = bench.parent.parent
sys.path.insert(0, str(repo / "sim" / "tools"))
sys.path.insert(0, str(bench))
import record_common as rc  # noqa: E402
import gen_f4  # noqa: E402

pdk, tool = rc.load_pins(repo)
_spec = importlib.util.spec_from_file_location("channel_model", repo / "spec/channel/channel_model.py")
channel_model = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(channel_model)

UI, M = gen_f4.UI, gen_f4.M
NS = 6 * M                       # samples in the TX single-bit record: -1..+5 UI
NFFT = 256 * M
KCUR = 12                        # cursors each side of the main one
R10_LOW_TOL_DB = 1.0             # "0 dB" of R10: the lowest setting may peak up to this
R5_LOW_TOL_DB = 0.5              # "0 dB" of R5: the FFE-off code may de-emphasize up to this
R10_HIGH_DB, R5_HIGH_DB = 10.0, 6.0
R4_FALLBACK_MVPPD = 300.0        # R4 fallback column of spec/target-spec.md (PROPOSED)
PROC = {"typ": "hbt_typ", "bcs": "hbt_bcs", "wcs": "hbt_wcs"}
FREQS = list(gen_f4.CTLE_FREQS_HZ)
CODES = list(range(len(gen_f4.CODES)))

MEMBERS = ["f4_ffe_pulse_%s" % p for p in PROC] + ["f4_ctle_ac_dense"]
# The 27 corners expected across each bench's reports, in table order.
GRID = [(PROC[p], v, t) for p in PROC for v in gen_f4.SUPPLY_V for t in gen_f4.TEMPERATURE_C]


def cid_of(k):
    return "%s/%.3fV/%dC" % k


def order(k):
    return (list(PROC.values()).index(k[0]), k[1], k[2])


def vals(corner):
    return {m["name"]: m.get("value") for m in corner.get("measurements", [])}


def finite(value):
    return value is not None and math.isfinite(value)


def key(corner_id):
    p, v, t = corner_id.split("/")
    return p, float(v[:-1]), int(t[:-1])


def tx_data(reps):
    """{(hbt proc, V, T): {code: dict}} from the three FFE reports; corner_id kept."""
    data = {}
    for p in PROC:
        rep = reps.get("f4_ffe_pulse_%s" % p)
        if rep is None:
            continue
        for c in rep["corners"]:
            if c.get("status") != "pass":
                continue
            v = vals(c)
            per = {}
            for k in CODES:
                g = lambda n: v.get("ffe%d_%s" % (k, n))
                h = [v.get("ffe%d_h%03d" % (k, j)) for j in range(NS)]
                per[k] = dict(ss_lo=g("ss_lo_v"), ss_hi=g("ss_hi_v"), tr_hi=g("tr_hi_v"),
                              tr_lo=g("tr_lo_v"), h=h)
            data[(PROC[p],) + key(c["corner_id"])[1:]] = dict(codes=per, corner_id=c["corner_id"])
    return data


def ctle_data(reps):
    """{(hbt proc, V, T): {code: dict(g01, g5, H: complex[23])}} from the dense CTLE report."""
    rep = reps.get("f4_ctle_ac_dense")
    data = {}
    if rep is None:
        return data
    for c in rep["corners"]:
        if c.get("status") != "pass":
            continue
        v = vals(c)
        per = {}
        for k in range(8):
            g = lambda part, f: v.get("ctle_c%d_%s%s_%s" % (k, part, gen_f4.freq_tag(f), "db" if part == "g" else "v"))
            samples = [(g("re", f), g("im", f)) for f in FREQS]
            g01, g5 = g("g", 1e8), g("g", 5e9)
            if not (finite(g01) and finite(g5) and all(finite(re) and finite(im) for re, im in samples)):
                continue
            per[k] = dict(g01=g01, g5=g5, H=np.array([complex(re, im) for re, im in samples]))
        if len(per) == 8:
            data[key(c["corner_id"])] = per
    return data


# ---- R10 -------------------------------------------------------------------------------------
def r10_row(per):
    peak = [per[k]["g5"] - per[k]["g01"] for k in range(8)]
    reasons = []
    if peak[0] > R10_LOW_TOL_DB:
        reasons.append("c0 %.2f dB > %.1f" % (peak[0], R10_LOW_TOL_DB))
    if peak[7] < R10_HIGH_DB:
        reasons.append("c7 %.2f dB < %.0f" % (peak[7], R10_HIGH_DB))
    steps = [b - a for a, b in zip(peak, peak[1:])]
    if min(steps) < 0:
        reasons.append("non-monotonic (min step %.2f dB)" % min(steps))
    for k, step in enumerate(steps):
        if step == 0:
            reasons.append("c%d/c%d repeat peaking (%.2f dB)" % (k, k + 1, peak[k]))
    return peak, steps, reasons


# ---- R5 --------------------------------------------------------------------------------------
def r5_code(d):
    """Keep defined measurements and explain any undefined ratio for one TX setting."""
    ss_lo, ss_hi, tr_lo, tr_hi = (d[k] for k in ("ss_lo", "ss_hi", "tr_lo", "tr_hi"))
    swing = ss_hi - ss_lo if finite(ss_hi) and finite(ss_lo) else None
    a_tr = (tr_hi - tr_lo) / 2 if finite(tr_hi) and finite(tr_lo) else None
    D, r, D_pulse = None, None, None
    reasons = []
    if swing is None or a_tr is None:
        reasons.append("missing or non-finite swing measurement")
    elif swing <= 0 or a_tr <= 0:
        reasons.append("non-positive steady-state or transition swing")
    else:
        D = 20.0 * (math.log10(a_tr) - math.log10(swing) + math.log10(2.0))

    if not all(finite(x) for x in d["h"]):
        reasons.append("missing or non-finite pulse sample")
    else:
        h = np.array(d["h"])
        base = float(h[0] + (h[:M // 2] - h[0]).mean())
        # Cursor: max over 0.5..1.0 UI after the input edge.
        ci = 3 * M // 2 + int(np.argmax(h[3 * M // 2:2 * M]))
        main_cursor = float(h[ci]) - base
        if main_cursor <= 0:
            reasons.append("non-positive pulse main cursor")
        else:
            r = abs(float(h[ci + M]) - base) / main_cursor
            if not math.isfinite(r):
                r = None
                reasons.append("non-finite post-cursor ratio")
            elif r >= 1:
                reasons.append("post-cursor magnitude meets or exceeds the main cursor")
            else:
                D_pulse = 20.0 * (math.log1p(r) - math.log1p(-r)) / math.log(10.0)
    return dict(D=D, r=r, swing=swing, a_tr=a_tr, D_pulse=D_pulse, reasons=reasons)


def r5_row(per):
    """Per code: de-emphasis D (dB), post-cursor ratio r, steady swing (V ppd), transition half-swing."""
    rows = [r5_code(per[k]) for k in CODES]
    reasons = ["code %d: %s" % (k, reason) for k in CODES for reason in rows[k]["reasons"]]
    de = [row["D"] for row in rows]
    if de[0] is not None and de[0] > R5_LOW_TOL_DB:
        reasons.append("code 0 %.2f dB > %.1f" % (de[0], R5_LOW_TOL_DB))
    if de[-1] is not None and de[-1] < R5_HIGH_DB:
        reasons.append("code 3 %.2f dB < %.0f" % (de[-1], R5_HIGH_DB))
    steps = [b - a if a is not None and b is not None else None for a, b in zip(de, de[1:])]
    min_step = min((s for s in steps if s is not None), default=None)
    if min_step is not None and min_step <= 0:
        reasons.append("non-monotonic (min step %.2f dB)" % min_step)
    return rows, steps, reasons


# ---- combined response ----------------------------------------------------------------------
def channel_tf(f_hz):
    il = channel_model.CHANNELS["CH-A"][0] * np.sqrt(np.maximum(f_hz, 0.0) / 1e9) \
        + channel_model.CHANNELS["CH-A"][1] * f_hz / 1e9
    return 10 ** (-il / 20.0) * np.exp(-2j * np.pi * f_hz * channel_model.TD_NS * 1e-9)


def ctle_tf(H, f_hz):
    """Complex CTLE response on the FFT grid: DC point real (the 10 MHz magnitude), then linear
    interpolation of the measured re / im parts, held flat above 15 GHz."""
    fi = np.array([0.0] + FREQS)
    hi = np.concatenate(([abs(H[0]).real], H))
    return np.interp(f_hz, fi, hi.real) + 1j * np.interp(f_hz, fi, hi.imag)


def combined(per_tx, per_ctle):
    """{(ffe, ctle): dict(cursors over -KCUR..+KCUR UI normalised to the main cursor, cursor V, isi)}
    for one corner: TX single-bit record -> CH-A -> CTLE, on a 256-UI record."""
    f = np.fft.rfftfreq(NFFT, UI / M)
    channels = [channel_tf(f) * ctle_tf(per_ctle[j]["H"], f) for j in range(8)]
    offsets = np.arange(-KCUR, KCUR + 1) * M
    res = {}
    for k, d in per_tx.items():
        h = np.array(d["h"])
        tx = (h - h[:M // 2].mean()) / 2.0      # single-bit response per unit symbol, volts
        htx = np.fft.rfft(tx, NFFT)
        for j, channel in enumerate(channels):
            p = np.fft.irfft(htx * channel, NFFT)
            c0 = int(np.argmax(p))
            cursor_v = float(p[c0])
            if not math.isfinite(cursor_v) or cursor_v <= 0:
                continue
            cur = p[(c0 + offsets) % NFFT] / cursor_v
            isi = float(np.abs(cur).sum() - 1.0)
            if math.isfinite(isi):
                res[(k, j)] = dict(cursors=cur.tolist(), cursor_v=cursor_v, isi=isi)
    return res


def choose(res):
    """The setting pair with the least residual ISI (ties: fewest FFE slices, then lowest CTLE code)."""
    return min(res, key=lambda kj: (round(res[kj]["isi"], 6), kj), default=None)


def main(out):
    out = pathlib.Path(out).resolve()
    for path in (out / "grade.json", out / "record.md"):
        if os.path.lexists(path):
            raise FileExistsError(f"{path} already exists. F4 records are append-only.")
    reps, missing = rc.load_reports(out, [(m, m) for m in MEMBERS])
    tx, ct = tx_data(reps), ctle_data(reps)
    r10, r5, comb = {}, {}, {}
    for k in sorted(ct, key=order):
        peak, steps, reasons = r10_row(ct[k])
        r10[cid_of(k)] = dict(peaking=peak, steps=steps, reasons=reasons)
    for k in sorted(tx, key=order):
        rows, dsteps, dreasons = r5_row(tx[k]["codes"])
        r5[cid_of(k)] = dict(codes=rows, steps=dsteps, reasons=dreasons, tx_corner_id=tx[k]["corner_id"])
    for k in sorted(set(tx) & set(ct), key=order):
        cid = cid_of(k)
        valid_tx = {code: d for code, d in tx[k]["codes"].items() if not r5[cid]["codes"][code]["reasons"]}
        res = combined(valid_tx, ct[k])
        best = choose(res)
        if best is None:
            continue
        no_eq = res.get((0, 0), {})
        ctle_only = choose({kj: v for kj, v in res.items() if kj[0] == 0})
        ffe_only = choose({kj: v for kj, v in res.items() if kj[1] == 0})
        comb[cid] = dict(
            best=list(best), isi=res[best]["isi"], cursor_v=res[best]["cursor_v"], cursors=res[best]["cursors"],
            isi_no_eq=no_eq.get("isi"), isi_ctle_only=res.get(ctle_only, {}).get("isi"),
            isi_ffe_only=res.get(ffe_only, {}).get("isi"),
            isi_grid=[[res.get((a, b), {}).get("isi") for b in range(8)] for a in CODES],
            cursor_no_eq_v=no_eq.get("cursor_v"))
    grade = {"record": out.name, "corner_set": "27-point HBT-family grid (hbt_typ/bcs/wcs x 1.08/1.2/1.32 V x -40/27/125 C)",
             "r10": r10, "r5": r5, "combined": comb, "tx_corners": sorted("/".join(map(str, k)) for k in tx),
             "ctle_corners": len(ct)}
    text = render(out, grade, reps, missing)
    publish(out, json.dumps(grade, indent=1, sort_keys=True, allow_nan=False) + "\n", text)
    return grade, text


def publish(out, grade, record):
    """Stage both outputs, then link without replacing existing evidence."""
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        stage = pathlib.Path(tmp)
        (stage / "grade.json").write_text(grade)
        (stage / "record.md").write_text(record)
        os.link(stage / "grade.json", out / "grade.json")
        try:
            os.link(stage / "record.md", out / "record.md")
        except OSError:
            (out / "grade.json").unlink()
            raise


def fmt(x, spec="{:.2f}", none="n/a"):
    return none if x is None else spec.format(x)


def minmax(pairs):
    """(min value, corner), (max value, corner) over [(corner, value)]."""
    lo = min(pairs, key=lambda t: t[1])
    hi = max(pairs, key=lambda t: t[1])
    return lo, hi


def coverage_line(graded, missing_reason="no complete data"):
    """Which of the 27 expected corners a section covers, naming the ones it does not."""
    left = [cid_of(k) for k in GRID if cid_of(k) not in graded]
    if not left:
        return "Graded corners: all %d of the grid." % len(GRID)
    return "Graded corners: %d of %d. **Not graded** (%s): %s." % (
        len(GRID) - len(left), len(GRID), missing_reason, ", ".join(left))


def why_not(members, reps):
    """Plain statement of what each of `members` delivered."""
    return "; ".join("`%s`: %s" % (m, "report present" if m in reps else "no report") for m in members)


def missed(rows):
    return ", ".join("%s (%s)" % (c, "; ".join(r["reasons"])) for c, r in rows.items() if r["reasons"]) or "none"


def margin_sentence(r10):
    """Code-7 peaking against the R10 figure and the CH-A loss, both taken from the data."""
    c7 = [r10[c]["peaking"][7] for c in r10]
    reach = sum(1 for x in c7 if x >= R10_HIGH_DB)
    loss = -20.0 * math.log10(abs(channel_tf(np.array([5e9]))[0]))
    head = "No graded corner reaches" if not reach else "%d of %d graded corners reach" % (reach, len(c7))
    return ("%s the %.0f dB R10 asks for at code 7. The largest code-7 peaking is %.2f dB, %s the %.2f dB CH-A loses "
            "at 5 GHz." % (head, R10_HIGH_DB, max(c7), "above" if max(c7) > loss else "not above", loss))


def r10_section(w, r10):
    ids = list(r10)
    n = len(ids)
    w(coverage_line(r10))
    w("")
    w("| code | min peaking (corner) | max peaking (corner) | mean peaking |")
    w("|---|---|---|---|")
    for k in range(8):
        lo, hi = minmax([(c, r10[c]["peaking"][k]) for c in ids])
        w("| %d | %s (%s) | %s (%s) | %s |" % (k, fmt(lo[1]), lo[0], fmt(hi[1]), hi[0],
                                             fmt(sum(r10[c]["peaking"][k] for c in ids) / n)))
    w("")
    steps = [s for c in ids for s in r10[c]["steps"]]
    w("Step sizes (peaking[k+1] - peaking[k]) over the graded corners: min %s dB, max %s dB (8 settings = 7 steps)."
      % (fmt(min(steps)), fmt(max(steps))))
    ok = sum(1 for c in ids if not r10[c]["reasons"])
    w("")
    w("R10 verdict: **%d of %d graded corners** meet the grade; %d do not. %s" % (ok, n, n - ok, margin_sentence(r10)))
    w("")
    w("| corner | c0 | c1 | c2 | c3 | c4 | c5 | c6 | c7 | grade |")
    w("|---|---|---|---|---|---|---|---|---|---|")
    for c in ids:
        w("| %s | %s | %s |" % (c, " | ".join(fmt(x) for x in r10[c]["peaking"]),
                              "ok" if not r10[c]["reasons"] else "; ".join(r10[c]["reasons"])))
    w("")
    w("Missed R10 corners, plainly: %s." % missed(r10))
    w("")


def r4_sentences(r5):
    """How the FFE codes move the steady swing and the transition amplitude, against the R4 fallback."""
    top = CODES[-1]
    swings = {k: {c: row["codes"][k]["swing"] * 1e3 for c, row in r5.items()
                  if row["codes"][k]["swing"] is not None} for k in (0, top)}
    both = swings[0].keys() & swings[top].keys()
    lower = sum(1 for c in both if swings[top][c] < swings[0][c])
    parts = ["From code 0 to code %d, steady-state swing falls at %d of %d corners with both swing measurements."
             % (top, lower, len(both))]
    changes = []
    for row in r5.values():
        a0, a_top = (row["codes"][k]["a_tr"] for k in (0, top))
        if a0 is not None and a0 > 0 and a_top is not None:
            changes.append(100.0 * (a_top / a0 - 1.0))
    if changes:
        parts.append("The transition-bit amplitude changes by %+.1f to %+.1f %% across %d corners."
                     % (min(changes), max(changes), len(changes)))
    for k, sw in swings.items():
        if not sw:
            continue
        worst = min(sw, key=sw.get)
        under = sum(1 for v in sw.values() if v < R4_FALLBACK_MVPPD)
        parts.append("Code %d: smallest swing %.1f mVppd (%s); %d of %d corners with swing data are below the proposed R4 "
                     "fallback of %.0f mVppd." % (k, sw[worst], worst, under, len(sw), R4_FALLBACK_MVPPD))
    return " ".join(parts)


def span(values, spec, scale=1.0):
    scaled = [x * scale for x in values if x is not None]
    if not scaled:
        return "n/a"
    return fmt(min(scaled), spec) + ".." + fmt(max(scaled), spec)


def r5_section(w, r5):
    ids = list(r5)
    n = len(ids)
    w(coverage_line(r5))
    w("")
    w("| code (slices) | min D (corner) | max D (corner) | steady swing, min..max (mVppd) | A_tr, min..max (mV) | r, min..max |")
    w("|---|---|---|---|---|---|")
    for k in CODES:
        codes = {c: r5[c]["codes"][k] for c in ids}
        de = [(c, row["D"]) for c, row in codes.items() if row["D"] is not None]
        extrema = [f"{fmt(d)} ({c})" for c, d in minmax(de)] if de else ["n/a", "n/a"]
        w("| %d | %s | %s | %s | %s | %s |" % (
            k, *extrema, span((r["swing"] for r in codes.values()), "{:.1f}", 1e3),
            span((r["a_tr"] for r in codes.values()), "{:.1f}", 1e3),
            span((r["r"] for r in codes.values()), "{:.3f}")))
    w("")
    dsteps = [s for c in ids for s in r5[c]["steps"] if s is not None]
    if dsteps:
        w("Defined step sizes (D[k+1] - D[k]) over the graded corners: min %s dB, max %s dB (4 settings = 3 steps)."
          % (fmt(min(dsteps)), fmt(max(dsteps))))
    else:
        w("No adjacent codes have defined de-emphasis values for a step size.")
    ok = sum(1 for c in ids if not r5[c]["reasons"])
    w("")
    w("R5 verdict: **%d of %d graded corners** meet the grade; %d do not." % (ok, n, n - ok))
    w("")
    w("| corner | D c0 | D c1 | D c2 | D c3 | swing c0 / c3 (mVppd) | grade |")
    w("|---|---|---|---|---|---|---|")
    for c in ids:
        rows = r5[c]["codes"]
        swing = [fmt(row["swing"] * 1e3, "{:.1f}") if row["swing"] is not None else "n/a" for row in rows]
        w("| %s | %s | %s | %s | %s | %s / %s | %s |" % (
            c, fmt(rows[0]["D"]), fmt(rows[1]["D"]), fmt(rows[2]["D"]), fmt(rows[3]["D"]),
            swing[0], swing[-1], "ok" if not r5[c]["reasons"] else "; ".join(r5[c]["reasons"])))
    w("")
    w("Missed R5 corners, plainly: %s." % missed(r5))
    w("")
    w(r4_sentences(r5))
    w("")


def combined_section(w, comb):
    ids = list(comb)
    w(coverage_line(comb, "missing data or no usable setting pair"))
    w("")
    w("| corner | pair FFE/CTLE | main cursor (mV) | pre | post | ISI chosen | ISI none | ISI ctle only | ISI ffe only |")
    w("|---|---|---|---|---|---|---|---|---|")
    for c in ids:
        cb = comb[c]
        cur = cb["cursors"]
        w("| %s | %d / %d | %.1f | %.3f | %.3f | %.3f | %s | %s | %s |" % (
            c, cb["best"][0], cb["best"][1], cb["cursor_v"] * 1e3, max(abs(x) for x in cur[:KCUR]),
            max(abs(x) for x in cur[KCUR + 1:]), cb["isi"], fmt(cb["isi_no_eq"], "{:.3f}"),
            fmt(cb["isi_ctle_only"], "{:.3f}"), fmt(cb["isi_ffe_only"], "{:.3f}")))
    w("")
    w("Cursors of the chosen pair (normalised to the main cursor), -3..+6 UI:")
    w("")
    w("| corner | -3 | -2 | -1 | 0 | +1 | +2 | +3 | +4 | +5 | +6 |")
    w("|---|---|---|---|---|---|---|---|---|---|---|")
    for c in ids:
        cur = comb[c]["cursors"]
        w("| %s | %s |" % (c, " | ".join("%.3f" % cur[KCUR + i] for i in range(-3, 7))))
    w("")
    mid = ids[len(ids) // 2]
    w("ISI grid of one corner (rows FFE code, columns CTLE code): %s." % mid)
    w("")
    w("| FFE \\ CTLE | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |")
    w("|---|---|---|---|---|---|---|---|---|")
    for a in CODES:
        w("| %d | %s |" % (a, " | ".join(fmt(x, "{:.3f}") for x in comb[mid]["isi_grid"][a])))
    w("")
    w("Per-corner numbers, the full cursor sets and the ISI grid of every corner are in `grade.json`.")
    w("")


def absent_requests(w, out, missing):
    """Table of the requests that wrote no report, as the batch-set envelope records them."""
    env = out / "batch-set.json"
    if not missing or not env.exists():
        return
    w("## Requests without a report")
    w("")
    w("From the batch-set envelope beside this file (`batch-set.json`; `batch-set.stderr.txt` is the client's log).")
    w("")
    w("| request | status | code | job ids |")
    w("|---|---|---|---|")
    absent = {"%s.request.json" % label for label, _ in missing}
    for r in json.loads(env.read_text()).get("requests", []):
        if r.get("request") in absent:
            err = r.get("error") or {}
            w("| %s | %s | %s | %s |" % (r.get("request"), r.get("status"), err.get("code"),
                                         ", ".join(r.get("job_ids") or [])))
    w("")
    log = out / "batch-set.stderr.txt"
    if log.exists() and "batch_no_capacity" in log.read_text():
        w("The client log holds `batch_no_capacity` launch refusals.")
        w("")


def render(out, grade, reps, missing):
    r10, r5, comb = grade["r10"], grade["r5"], grade["combined"]
    L = []
    w = L.append
    w("# F4 record %s: CTLE and FFE settings across PVT and their combined CH-A pulse response (issue #460)" % out.name)
    w("")
    w("**Simulated, never measured; not a signoff.** R5 and R10 are PROPOSED rows of `spec/target-spec.md` (issue #2, "
      "not ratified) and are graded here against the first-look rules stated in each section. The operator ruling of "
      "2026-12-25 on PR #47 holds ratification until EE findings F1 to F4 are simulated; this record is F4.")
    w("")
    w("## Corner set against the spec")
    w("")
    w("Every run in this record uses the **27-point HBT-family grid**: `hbt_typ/bcs/wcs` x 1.08/1.2/1.32 V x -40/27/125 C, "
      "with CAP and DIO sections ganged to the same typ/bcs/wcs index. It is **not PVT-full** (the spec's 135 points). "
      "Left out, and why:")
    w("")
    w("- the five MOS sections (`mos_tt/ff/ss/fs/sf`): no MOS device is in either deck. The TX deck drives `vbp0..2` "
      "from ideal sources at `en*vbn`, so the `ffe_en` CMOS cell (its own bench: `tx_mos_ffe_en`) is not exercised here.")
    w("- resistor corners on the RX side: every resistor in `design/rx/netlists/ctle.spice` is an ideal `res`, so "
      "`res_typ/bcs/wcs` cannot act on the CTLE result. The TX deck's `rsil` stand-in carries the ganged `rsh` corner "
      "(`res_bcs/typ/wcs`, as `sim/tx/tx_sizing_*`).")
    w("- Monte Carlo (mismatch): none.")
    w("")
    w("## Pins")
    w("")
    w("- PDK: %s %s, tarball sha256 `%s` (sim/pdk.json)" % (pdk["source"], pdk["release_tag"], pdk["tarball_sha256"]))
    versions = sorted({(r["provenance"].get("klt_version"), r["provenance"].get("klt_git_commit")) for r in reps.values()},
                      key=str)
    for version, commit in versions:
        w("- klt: `%s` (`%s`), from the report provenance" % (version, commit))
    if not versions:
        w("- klt: n/a (no report returned, so no run version is recorded); repository pin `%s`, commit `%s` "
          "(layout/toolchain.json)" % (tool["klt_install"], tool["klt_last_verified_commit"]))
    for label, rep in reps.items():
        env = rep["environment"]
        w("- `%s`: staged deck sha256 `%s`" % (label, env.get("netlist_sha256")))
    w("")
    w("## Runs")
    w("")
    w("- command: `cd sim/bench && klt sim --batch-set f4_ffe_pulse_{typ,bcs,wcs} f4_ctle_ac_dense (.request.json) "
      "--max-in-flight 4 --wait-for-capacity 600 --capacity-retries 1 --format json -o records/%s/members` "
      "(`sim/bench/run_f4.sh`; the set envelope is `batch-set.json`)" % out.name)
    for line in rc.run_status_lines(reps, missing):
        w(line)
    for line in rc.bad_corner_lines({label: rep["corners"] for label, rep in reps.items()}):
        w(line)
    w("")
    absent_requests(w, out, missing)
    if not r10 and not r5:
        w("## Result: no graded corner")
        w("")
        if reps:
            w("Reports were collected, but none supplied a usable R5 or R10 corner. %s." % why_not(MEMBERS, reps))
        else:
            w("No request produced a report. This record carries **no transistor-level result**. %s." %
              why_not(MEMBERS, reps))
        w("")
        return "\n".join(L)

    # ---- R10
    w("## R10: CTLE peaking per setting (dB, gain at 5 GHz minus gain at 0.1 GHz)")
    w("")
    w("Deck `f4_ctle_ac.sp` is `sim/rx/ctle_ac.sp` byte for byte (ideal-source drive, 80 fF placeholder load, "
      "ideal resistors); its 0.1 / 2.5 / 5 GHz readings are the same cards as record "
      "`sim/rx/records/20261123-102613-14d2158`. Code = c2c1c0. Grade: all 8 settings present; per corner, "
      "code 0 <= %.1f dB, code 7 >= %.0f dB, peaking strictly increases with the code. Simulated." %
      (R10_LOW_TOL_DB, R10_HIGH_DB))
    w("")
    if r10:
        r10_section(w, r10)
    else:
        w("**Not graded.** %s." % why_not(["f4_ctle_ac_dense"], reps))
        w("")

    # ---- R5
    w("## R5: FFE de-emphasis per setting, loaded driver and pad")
    w("")
    w("Deck `f4_ffe_pulse_*.sp`: bias, two predrivers and `driver_ffe` with the `tx_sizing_*` pad load (4 ohm stand-in, "
      "70.66 fF extracted pad-metal C, PDK ESD clamps, 100 ohm differential). One transient per process corner steps the "
      "enable codes 000, 001, 011, 111 (`en2..en0`, 0..3 post-cursor slices) through a steady-low run, an isolated 1-UI "
      "pulse, a steady-high run and an isolated low pulse. Simulated.")
    w("")
    w("Definitions, from the simulated waveform: `A_ss` = half the steady-state swing after 6 identical bits; `A_tr` = "
      "mean of (isolated-pulse top - mid level) and (mid level - isolated-low-pulse bottom), the transition-bit amplitude. "
      "**De-emphasis D = 20 log10(A_tr / A_ss)** (the transition bit is boosted relative to the run; PCIe reports the "
      "same quantity negative). `r` = |post-cursor| / cursor of the sampled single-bit response 1 UI after the cursor. "
      "The pulse-derived de-emphasis requires r < 1. Grade: 4 usable settings per corner, code 0 <= %.1f dB, "
      "code 3 >= %.0f dB, and D strictly increases with the code." % (R5_LOW_TOL_DB, R5_HIGH_DB))
    w("")
    if r5:
        r5_section(w, r5)
    else:
        w("**Not graded.** %s." % why_not(MEMBERS[:3], reps))
        w("")

    # ---- combined
    w("## Combined TX FFE -> CH-A -> CTLE single-bit response")
    w("")
    w("**Simulated (behavioural composition over transistor-level records), never measured.** Up to 32 setting "
      "pairs per corner (4 FFE x 8 CTLE). FFE codes with undefined de-emphasis or pulse ratios and pairs without a "
      "usable composed main cursor are excluded from selection.")
    w("")
    w("- TX: the sampled single-bit response of this record's `f4_ffe_pulse_*` reports (32 samples per UI, -1..+5 UI), "
      "baseline-subtracted and taken as linear (superposition); the driver's pattern dependence enters only through the "
      "isolated pulse.")
    w("- Channel: CH-A of `spec/channel/channel_model.py` (R14, DR-004): IL = 1.2 sqrt(f) + 1.5 f dB, **pure 1.0 ns delay, "
      "no dispersion, no reflections** -- an analytic model, fitted to no transistor-level record by design.")
    w("- CTLE: the **measured small-signal complex response** of this record's `f4_ctle_ac_dense` report at 23 frequencies "
      "from 10 MHz to 15 GHz (real and imaginary parts of `dif`), linearly interpolated between them, DC point real, held "
      "flat above 15 GHz (an assumption, not data; the composition grid runs to 160 GHz). "
      "No phase or delay assumption beyond that interpolation; the pulse is re-centred on its peak and "
      "the cursors are read on a 1/32 UI grid.")
    w("")
    w("Rule for the setting pair: **least residual ISI per corner**, ISI = sum of |cursor| over +-12 UI excluding the "
      "main cursor, divided by the main cursor (worst-case figure). Ties: fewest slices, then lowest CTLE code. `isi` "
      "columns: `none` = FFE 0 + CTLE 0; `ctle` = best CTLE code with FFE off; `ffe` = best FFE code with CTLE 0. "
      "pre / post = largest |cursor| before / after the main one. No spec row sets an ISI limit; nothing here is graded.")
    w("")
    if comb:
        combined_section(w, comb)
    else:
        w("**Not composed.** No corner has both CTLE data and a usable FFE/CTLE setting pair. %s." % why_not(MEMBERS, reps))
        w("")

    w("## Limits missed")
    w("")
    for row, graded in (("R10", r10), ("R5", r5)):
        if graded:
            miss = sum(1 for v in graded.values() if v["reasons"])
            w("- %s: %d of %d graded corners miss the grade (listed above). The row is not relaxed; any re-sizing is "
              "proposed in its own issue." % (row, miss, len(graded)))
        else:
            w("- %s: not graded in this record." % row)
    w("- Neither run is PVT-full (see the corner set above).")
    w("")
    w("## Not simulated")
    w("")
    w("- The `ffe_en` CMOS cell loaded by the `vbp` tail bases (`tx_mos_ffe_en` covers its unloaded bias only).")
    w("- Bondwire, package, pad-to-pad coupling and a channel with reflections or dispersion; a fitted sampler, offset or "
      "noise (no Monte Carlo record exists, DR-002).")
    w("- Resistor corners on the CTLE, MOS corners anywhere in these decks, mismatch.")
    w("- Post-layout parasitics: every deck is a schematic bench.")
    w("")
    return "\n".join(L)


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except FileExistsError as exc:
        raise SystemExit(str(exc)) from None
