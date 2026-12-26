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
R5_LOW_TOL_DB = 0.5              # largest absolute departure from 0 dB at FFE-off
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


def finite(value):
    return value is not None and math.isfinite(value)


def analysis_completed(corner):
    """A failed scalar measurement can coexist with a completed ngspice analysis."""
    if corner.get("engine_exit_code", 0) != 0 or corner.get("engine_killed_by_signal") is not None:
        return False
    errors = [d["code"] for d in corner.get("diagnostics", []) if d["severity"] == "error"]
    if any(code != "measurement" for code in errors):
        return False
    if corner["status"] == "pass":
        return True
    return (corner["status"] in ("error", "fail") and corner.get("engine_exit_code") == 0
            and any(m.get("status") in ("error", "fail", "not_reached") for m in corner.get("measurements", [])))


def tx_codes(v):
    per = {}
    for k in CODES:
        prefix = f"ffe{k}_"
        code = {field: v.get(prefix + field + "_v") for field in ("ss_lo", "ss_hi", "tr_hi", "tr_lo")}
        code["h"] = [v.get(f"{prefix}h{j:03d}") for j in range(NS)]
        per[k] = code
    return per


def ctle_codes(v):
    per = {}
    for k in range(8):
        prefix = f"ctle_c{k}_"
        g01, g5 = v.get(prefix + "g0p1g_db"), v.get(prefix + "g5g_db")
        samples = [(v.get(f"{prefix}re{tag}_v"), v.get(f"{prefix}im{tag}_v"))
                   for tag in map(gen_f4.freq_tag, FREQS)]
        response = None
        if all(re is not None and im is not None for re, im in samples):
            response = np.array([complex(re, im) for re, im in samples])
        per[k] = dict(peak=g5 - g01 if g01 is not None and g5 is not None else None, H=response)
    return per


def corner_data(reps):
    tx, ct, excluded = {}, {}, []
    for member, rep in reps.items():
        is_tx = member in MEMBERS[:3]
        processes = [member.removeprefix("f4_ffe_pulse_")] if is_tx else PROC.values()
        expected = {cid_of((p, v, t)): (p, v, t) for p in processes
                    for v in gen_f4.SUPPLY_V for t in gen_f4.TEMPERATURE_C}
        for c in rep["corners"]:
            cid = c["corner_id"]
            point = expected.get(cid)
            if (point is None or c.get("process", point[0]) != point[0]
                    or c.get("supply_v", {"vdd": point[1]}) != {"vdd": point[1]}
                    or c.get("temperature_c", point[2]) != point[2]):
                excluded.append(f"{member}: reported {cid} (process {c.get('process', cid.split('/')[0])}) "
                                "does not match the request grid or reported axes")
                continue
            if not analysis_completed(c):
                excluded.append(f"{member}/{cid}: unusable analysis "
                                f"(status {c['status']}, engine exit {c.get('engine_exit_code')})")
                continue
            values = {m["name"]: m["value"] for m in c.get("measurements", [])
                      if m.get("status") == "pass" and finite(m.get("value"))}
            p, v, t = point
            if is_tx:
                tx[PROC[p], v, t] = dict(codes=tx_codes(values), corner_id=cid)
            else:
                ct[point] = ctle_codes(values)
    return tx, ct, excluded


def adjacent_steps(levels):
    return [b - a if a is not None and b is not None else None for a, b in zip(levels, levels[1:])]


# ---- R10 -------------------------------------------------------------------------------------
def r10_row(per):
    peak = [per[k]["peak"] for k in range(8)]
    reasons = [f"c{k}: missing peaking gain" for k, p in enumerate(peak) if p is None]
    if peak[0] is not None and peak[0] > R10_LOW_TOL_DB:
        reasons.append("c0 %.2f dB > %.1f" % (peak[0], R10_LOW_TOL_DB))
    if peak[7] is not None and peak[7] < R10_HIGH_DB:
        reasons.append("c7 %.2f dB < %.0f" % (peak[7], R10_HIGH_DB))
    steps = adjacent_steps(peak)
    negative = [s for s in steps if s is not None and s < 0]
    if negative:
        reasons.append("non-monotonic (min step %.2f dB)" % min(negative))
    for k, step in enumerate(steps):
        if step == 0:
            reasons.append("c%d/c%d repeat peaking (%.2f dB)" % (k, k + 1, peak[k]))
    return peak, steps, reasons


# ---- R5 --------------------------------------------------------------------------------------
def pulse_cursors(h):
    """Baseline-referenced main cursor (peak at 0.5..1 UI) and signed post-cursor one UI later."""
    baseline, window = h[:M // 2], h[3 * M // 2:2 * M]
    if not all(finite(x) for x in baseline + window):
        return None, None
    base = baseline[0] + sum(x - baseline[0] for x in baseline) / len(baseline)
    ci = 3 * M // 2 + int(np.argmax(window))
    post = h[ci + M]
    return h[ci] - base, post - base if finite(post) else None


def r5_code(d):
    """Keep defined measurements and explain any undefined ratio for one TX setting."""
    ss_lo, ss_hi, tr_lo, tr_hi = (d[k] for k in ("ss_lo", "ss_hi", "tr_lo", "tr_hi"))
    swing = ss_hi - ss_lo if finite(ss_hi) and finite(ss_lo) else None
    a_tr = (tr_hi - tr_lo) / 2 if finite(tr_hi) and finite(tr_lo) else None
    D, post_over_main, D_pulse = None, None, None
    reasons = []
    if swing is None or a_tr is None:
        reasons.append("missing or non-finite swing measurement")
    elif swing <= 0 or a_tr <= 0:
        reasons.append("non-positive steady-state or transition swing")
    else:
        D = 20.0 * (math.log10(a_tr) - math.log10(swing) + math.log10(2.0))

    main, post = pulse_cursors(d["h"])
    if main is None or post is None:
        reasons.append("missing or non-finite pulse sample")
    elif main <= 0:
        reasons.append("non-positive pulse main cursor")
    else:
        post_over_main = post / main
        if not math.isfinite(post_over_main):
            post_over_main = None
            reasons.append("non-finite post-cursor ratio")
        elif abs(post_over_main) >= 1:
            reasons.append("post-cursor magnitude meets or exceeds the main cursor")
        else:
            D_pulse = 20.0 * (math.log1p(-post_over_main) - math.log1p(post_over_main)) / math.log(10.0)
    complete = None not in (swing, a_tr, main, post)
    r = abs(post_over_main) if post_over_main is not None else None
    return dict(D=D, r=r, post_over_main=post_over_main, swing=swing, a_tr=a_tr, D_pulse=D_pulse,
                reasons=reasons, complete=complete)


def r5_row(per):
    """Per code: de-emphasis D (dB), post-cursor ratio r, steady swing (V ppd), transition half-swing."""
    rows = [r5_code(per[k]) for k in CODES]
    reasons = ["code %d: %s" % (k, reason) for k in CODES for reason in rows[k]["reasons"]]
    de = [row["D"] for row in rows]
    if de[0] is not None and abs(de[0]) > R5_LOW_TOL_DB:
        reasons.append("code 0 %.2f dB outside ±%.1f dB" % (de[0], R5_LOW_TOL_DB))
    if de[-1] is not None and de[-1] < R5_HIGH_DB:
        reasons.append("code 3 %.2f dB < %.0f" % (de[-1], R5_HIGH_DB))
    steps = adjacent_steps(de)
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
    interpolation of the simulated re / im parts, held flat above 15 GHz."""
    fi = np.array([0.0] + FREQS)
    hi = np.concatenate(([abs(H[0]).real], H))
    return np.interp(f_hz, fi, hi.real) + 1j * np.interp(f_hz, fi, hi.imag)


def combined(per_tx, per_ctle):
    """{(ffe, ctle): dict(cursors over -KCUR..+KCUR UI normalised to the main cursor, cursor V, isi)}
    for one corner: TX single-bit record -> CH-A -> CTLE, on a 256-UI record."""
    f = np.fft.rfftfreq(NFFT, UI / M)
    ch_a = channel_tf(f)
    channels = {j: ch_a * ctle_tf(code["H"], f) for j, code in per_ctle.items() if code["H"] is not None}
    offsets = np.arange(-KCUR, KCUR + 1) * M
    res = {}
    for k, d in per_tx.items():
        h = np.array(d["h"])
        tx = (h - h[:M // 2].mean()) / 2.0      # single-bit response per unit symbol, volts
        htx = np.fft.rfft(tx, NFFT)
        for j, channel in channels.items():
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


def collected_reports(out):
    """Reconcile the portable batch envelope with the archived inputs before publication."""
    batch = out / "batch-set.json"
    reps, missing = rc.load_reports(out, [(m, m) for m in MEMBERS])
    if not batch.exists():
        if not reps or (out / "members").exists():
            raise ValueError("No completed batch-set.json or collected F4 reports")
        return reps, missing, []  # standalone flat reports (e.g. a single-corner probe)

    requests = json.loads(batch.read_text())["requests"]
    members = {m + ".request.json": m for m in MEMBERS}
    if sorted(r["request"] for r in requests) != sorted(members):
        raise ValueError("Incomplete batch-set.json: expected one entry per F4 request")
    for r in requests:
        member = members[r["request"]]
        if member in reps:
            consistent = r["report"] == member + ".report.json" and r["status"] == reps[member]["status"]
        else:
            original = out / "members" / member / "report.json"
            consistent = r["report"] is None and r["status"] == "error" and not original.exists()
        if not consistent:
            raise ValueError(f"Incomplete report collection for {member}: reconcile batch-set.json "
                             f"with {member}.report.json before publishing")
    return reps, missing, requests


def main(out):
    out = pathlib.Path(out).resolve()
    for path in (out / "grade.json", out / "record.md"):
        if os.path.lexists(path):
            raise FileExistsError(f"{path} already exists. F4 records are append-only.")
    reps, missing, requests = collected_reports(out)
    tx, ct, excluded = corner_data(reps)
    r10, r5, comb = {}, {}, {}
    for k in sorted(ct, key=order):
        peak, steps, reasons = r10_row(ct[k])
        if any(p is not None for p in peak):
            r10[cid_of(k)] = dict(peaking=peak, steps=steps, reasons=reasons, complete=None not in peak)
    for k in sorted(tx, key=order):
        rows, dsteps, dreasons = r5_row(tx[k]["codes"])
        r5[cid_of(k)] = dict(codes=rows, steps=dsteps, reasons=dreasons, complete=all(d["complete"] for d in rows),
                             tx_corner_id=tx[k]["corner_id"])
    for k in sorted(set(tx) & set(ct), key=order):
        cid = cid_of(k)
        valid_tx = {code: d for code, d in tx[k]["codes"].items()
                    if not r5[cid]["codes"][code]["reasons"] and all(finite(x) for x in d["h"])}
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
             "ctle_corners": len(ct), "excluded_corners": excluded}
    text = render(out, grade, reps, missing, requests)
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
    return ", ".join("%s (%s)" % (c, "; ".join(r["reasons"])) for c, r in rows.items()
                     if r["complete"] and r["reasons"]) or "none"


def verdict(label, rows):
    graded = [r for r in rows.values() if r["complete"]]
    passed = sum(not r["reasons"] for r in graded)
    if graded:
        result = f"{label} verdict: **{passed} of {len(graded)} graded corners** meet the grade."
    else:
        result = f"{label} has no fully graded corner."
    partial = len(rows) - len(graded)
    if partial:
        result += f" Corners with incomplete measurements: {partial}."
    return result


def margin_sentence(r10):
    """Code-7 peaking against the R10 figure and the CH-A loss, both taken from the data."""
    c7 = [r["peaking"][7] for r in r10.values() if r["peaking"][7] is not None]
    if not c7:
        return "Code-7 peaking is unavailable for comparison with R10 and CH-A."
    reach = sum(1 for x in c7 if x >= R10_HIGH_DB)
    loss = -20.0 * math.log10(abs(channel_tf(np.array([5e9]))[0]))
    head = "No graded corner reaches" if not reach else "%d of %d graded corners reach" % (reach, len(c7))
    if not all(r["complete"] for r in r10.values()):
        head = "%d of %d corners with code-7 data reach" % (reach, len(c7))
    return ("%s the %.0f dB R10 asks for at code 7. The largest code-7 peaking is %.2f dB, %s the %.2f dB CH-A loses "
            "at 5 GHz." % (head, R10_HIGH_DB, max(c7), "above" if max(c7) > loss else "not above", loss))


def r10_section(w, r10):
    ids = list(r10)
    w(coverage_line({c for c in ids if r10[c]["complete"]}))
    w("")
    w("| code | min peaking (corner) | max peaking (corner) | mean peaking |")
    w("|---|---|---|---|")
    for k in range(8):
        pairs = [(c, r10[c]["peaking"][k]) for c in ids if r10[c]["peaking"][k] is not None]
        if not pairs:
            w("| %d | n/a | n/a | n/a |" % k)
            continue
        lo, hi = minmax(pairs)
        w("| %d | %s (%s) | %s (%s) | %s |" % (k, fmt(lo[1]), lo[0], fmt(hi[1]), hi[0],
                                             fmt(sum(p for _, p in pairs) / len(pairs))))
    w("")
    steps = [s for c in ids for s in r10[c]["steps"] if s is not None]
    w("Defined step sizes (peaking[k+1] - peaking[k]) across available pairs: min %s dB, max %s dB (8 settings = 7 steps)."
      % (fmt(min(steps, default=None)), fmt(max(steps, default=None))))
    w("")
    w(verdict("R10", r10) + " " + margin_sentence(r10))
    w("")
    w("| corner | c0 | c1 | c2 | c3 | c4 | c5 | c6 | c7 | grade |")
    w("|---|---|---|---|---|---|---|---|---|---|")
    for c in ids:
        w("| %s | %s | %s |" % (c, " | ".join(fmt(x) for x in r10[c]["peaking"]),
                              "ok" if not r10[c]["reasons"] else "; ".join(r10[c]["reasons"])))
    w("")
    w("R10 misses among fully graded corners: %s." % missed(r10))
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
    w(coverage_line({c for c in ids if r5[c]["complete"]}))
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
        w("Defined step sizes (D[k+1] - D[k]) across available pairs: min %s dB, max %s dB (4 settings = 3 steps)."
          % (fmt(min(dsteps)), fmt(max(dsteps))))
    else:
        w("No adjacent codes have defined de-emphasis values for a step size.")
    w("")
    w(verdict("R5", r5))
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
    w("R5 misses among fully graded corners: %s." % missed(r5))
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


def absent_requests(w, out, missing, requests):
    """Table of the requests that wrote no report, as the batch-set envelope records them."""
    if not missing or not requests:
        return
    w("## Requests without a report")
    w("")
    w("From the batch-set envelope beside this file (`batch-set.json`; `batch-set.stderr.txt` is the client's log).")
    w("")
    w("| request | status | code | job ids |")
    w("|---|---|---|---|")
    absent = {"%s.request.json" % label for label, _ in missing}
    for r in requests:
        if r.get("request") in absent:
            err = r.get("error") or {}
            w("| %s | %s | %s | %s |" % (r.get("request"), r.get("status"), err.get("code"),
                                         ", ".join(r.get("job_ids") or [])))
    w("")
    log = out / "batch-set.stderr.txt"
    if log.exists() and "batch_no_capacity" in log.read_text():
        w("The client log holds `batch_no_capacity` launch refusals.")
        w("")


def render(out, grade, reps, missing, requests):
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
    w("The F4 requests target the **27-point HBT-family grid**: `hbt_typ/bcs/wcs` x 1.08/1.2/1.32 V x -40/27/125 C, "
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
    if requests:
        w("- command: `cd sim/bench && klt sim --batch-set f4_ffe_pulse_{typ,bcs,wcs} f4_ctle_ac_dense (.request.json) "
          "--max-in-flight 4 --wait-for-capacity 600 --capacity-retries 1 --format json -o records/%s/members` "
          "(`sim/bench/run_f4.sh`; the set envelope is `batch-set.json`)" % out.name)
    else:
        w("- Input: standalone F4 reports.")
    for line in rc.run_status_lines(reps, missing):
        w(line)
    for label, rep in reps.items():
        for c in rep["corners"]:
            for diag in c.get("diagnostics", []):
                w(f"- {label}/{c['corner_id']} ({c['status']}): {diag['severity']} "
                  f"`{diag['code']}` — {diag['message']}")
    for reason in grade["excluded_corners"]:
        w("- Excluded corner: " + reason)
    w("")
    absent_requests(w, out, missing, requests)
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
      "same quantity negative). The signed ratio `post_over_main` divides the post-cursor by the main cursor of the "
      "sampled single-bit response, 1 UI apart. The table reports its magnitude `r`. The two-tap estimate is "
      "`D_pulse = 20 log10((1-post_over_main)/(1+post_over_main))` for r < 1. "
      "Grade: 4 usable settings per corner, code 0 within ±%.1f dB of zero, "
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
      "pairs per corner (4 FFE x 8 CTLE). Each eligible pair requires a complete TX waveform, defined FFE de-emphasis "
      "and pulse ratios, all CTLE complex samples for that code, and a positive composed main cursor.")
    w("")
    w("- TX: the sampled single-bit response of this record's `f4_ffe_pulse_*` reports (32 samples per UI, -1..+5 UI), "
      "baseline-subtracted and taken as linear (superposition); the driver's pattern dependence enters only through the "
      "isolated pulse.")
    w("- Channel: CH-A of `spec/channel/channel_model.py` (R14, DR-004): IL = 1.2 sqrt(f) + 1.5 f dB, **pure 1.0 ns delay, "
      "no dispersion, no reflections** -- an analytic model, fitted to no transistor-level record by design.")
    w("- CTLE: the **simulated small-signal complex response** of this record's `f4_ctle_ac_dense` report at 23 frequencies "
      "from 10 MHz to 15 GHz (real and imaginary parts of `dif`). ngspice interpolates off-grid measurements on the "
      "1501-point linear sweep (9.99333 MHz spacing). The composition linearly interpolates between the 23 samples, "
      "uses a real DC point and holds the response flat above 15 GHz (the composition grid runs to 160 GHz). "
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
    for row, results in (("R10", r10), ("R5", r5)):
        graded = [r for r in results.values() if r["complete"]]
        if graded:
            miss = sum(1 for v in graded if v["reasons"])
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
    except (FileExistsError, ValueError) as exc:
        raise SystemExit(str(exc)) from None
