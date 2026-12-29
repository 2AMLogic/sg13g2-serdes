#!/usr/bin/env python3
"""Grade the F4 benches and render record.md for a sim/bench/records/<id>-f4-ffe-ctle/ directory (issue #460).

    python3 -I sim/bench/make_record_f4.py sim/bench/records/<id>

Reads the directory's klt sim reports (f4_ffe_pulse_{typ,bcs,wcs}, f4_ctle_ac_dense), the bench
generator sim/bench/gen_f4.py (deck geometry and frequency list, so the record cannot disagree
with the deck), spec/channel/channel_model.py (CH-A), sim/pdk.json and layout/toolchain.json.
Publishes grade.json and record.md beside the reports, recovering a missing output only after checking
the survivor. Each section is graded over the corners its own reports hold: R5 needs the FFE reports,
R10 the CTLE report, the combined response both. Every number is simulated, never measured, and
R5 / R10 are PROPOSED rows (issue #2, not ratified).
"""
from dataclasses import dataclass, field
import hashlib
import importlib.util
import json
import math
import os
import pathlib
import re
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
        per[k] = dict(peak=g5 - g01 if g01 is not None and g5 is not None else None, H=response,
                      g01=g01, g5=g5)
    return per


def corner_data(reps, executed):
    tx, ct, excluded = {}, {}, []
    for member, rep in reps.items():
        is_tx = member in MEMBERS[:3]
        processes = [member.removeprefix("f4_ffe_pulse_")] if is_tx else PROC.values()
        expected = {cid_of((p, v, t)): (p, v, t) for p in processes
                    for v in gen_f4.SUPPLY_V for t in gen_f4.TEMPERATURE_C if (PROC.get(p, p), v, t) in executed[member]}
        lost = sum(w is None for w in report_workers(rep))
        if lost:
            excluded.append(f"{member}: {lost} shard(s) returned no worker record; "
                            "only corners with a completed analysis are graded")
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
    il = channel_model.il_db("CH-A", np.maximum(f_hz, 0.0) / 1e9, np.sqrt)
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


def excluded_pairs(valid_tx, per_ctle, res, codes):
    """Why each setting pair of one corner has no composed response: [[ffe, ctle, reason], ...]."""
    why = []
    for k in CODES:
        if k not in valid_tx:
            reason = "; ".join(dict.fromkeys(codes[k]["reasons"])) or "incomplete pulse waveform"
            why += [[k, j, "FFE code %d: %s" % (k, reason)] for j in per_ctle]
    for j, code in per_ctle.items():
        if code["H"] is None:
            why += [[k, j, "CTLE code %d: missing or non-finite complex samples" % j] for k in valid_tx]
    for k in valid_tx:
        for j, code in per_ctle.items():
            if code["H"] is not None and (k, j) not in res:
                why.append([k, j, "non-positive or non-finite composed main cursor"])
    return why


def codes_span(codes):
    codes = sorted(codes)
    if len(codes) == 1:
        return str(codes[0])
    if codes == list(range(codes[0], codes[-1] + 1)):
        return "%d..%d" % (codes[0], codes[-1])
    return ", ".join(map(str, codes))


def describe_pairs(pairs):
    """'FFE 3 with CTLE 0..7' for a whole row or column, else the explicit FFE k / CTLE j list."""
    ffes, ctles = {k for k, _ in pairs}, {j for _, j in pairs}
    if (len(ffes) == 1 or len(ctles) == 1) and len(pairs) == len(ffes) * len(ctles):
        return "FFE %s with CTLE %s" % (codes_span(ffes), codes_span(ctles))
    return ", ".join("FFE %d / CTLE %d" % kj for kj in sorted(pairs))


def report_workers(rep):
    """klt's single-job or per-shard remote provenance; a lost shard is None."""
    remote = rep["environment"].get("remote") or {}
    return remote.get("fleet", [remote])


def report_job_ids(rep):
    """The job IDs of the workers that returned."""
    return [worker.get("job_id") for worker in report_workers(rep) if worker is not None]


def verify_hash_scope(member, rep):
    """A digest taken by the collecting client describes its checkout, not what was simulated.
    klt then has to say that the worker or the submit receipt corroborated it."""
    env = rep["environment"]
    workers = [w for w in report_workers(rep) if w is not None]
    collected = "client-at-collection" in (env.get("netlist_sha256_scope"), env.get("netlist_closure_scope"))
    corroborated = (env.get("netlist_closure_scope") == "staged"
                    or bool(workers) and all(w.get("netlist_closure_verified_by") for w in workers))
    # An explicit null submit time marks a shard this client only collected.
    bare = any("client_submitted_at" in w and w["client_submitted_at"] is None
               and not w.get("netlist_closure_verified_by") for w in workers)
    if bare or (collected and not corroborated):
        raise ValueError(f"{member}: circuit hashes were taken at collection time and neither the worker "
                         "nor the submit receipt corroborates them")


def verify_request(member, out):
    """Verify the request run_f4.sh submitted and return the (process, vdd, temperature) points it ran.

    klt reports name neither the model sections nor the .meas cards, so the snapshot of the
    submitted request is what binds them. It must equal the generated request, except that
    the corner axes may be a subset of the grid.
    """
    path = out / "inputs/sim/bench" / (member + ".request.json")
    if not path.is_file():
        raise ValueError(f"{member}: no submitted request snapshot {path.relative_to(out)}")
    data = path.read_bytes()
    actual = json.loads(data)
    if member == "f4_ctle_ac_dense":
        expected = gen_f4.ctle_request()
    else:
        process = member.removeprefix("f4_ffe_pulse_")
        expected = gen_f4.ffe_request(process, process)
    expected = json.loads(json.dumps(expected))     # tuples -> lists
    try:
        ran, full = actual.pop("corners"), expected.pop("corners")
        sections = {p["name"]: p for p in full["process"]}
        processes = [p["name"] for p in ran["process"]]
        supplies, temperatures = ran["supply_v"]["vdd"], ran["temperature_c"]
        matches = (actual == expected and set(ran) == set(full) and set(ran["supply_v"]) == {"vdd"}
                   and all(p == sections.get(p["name"]) for p in ran["process"])
                   and set(supplies) <= set(full["supply_v"]["vdd"])
                   and set(temperatures) <= set(full["temperature_c"]))
    except (KeyError, TypeError, AttributeError):
        matches = False
    if not matches:
        raise ValueError(f"{member}: submitted request differs from the generated request "
                         "(sections, measurements, analysis or corner axes)")
    # The TX request names its process typ/bcs/wcs; the CTLE request hbt_typ/bcs/wcs.
    points = {(PROC.get(p, p), v, t) for p in processes for v in supplies for t in temperatures}
    return points, path.relative_to(out).as_posix(), hashlib.sha256(data).hexdigest()


def verify_deck(member, rep):
    """Verify the simulated circuit against the inputs used to generate this member."""
    if member == "f4_ctle_ac_dense":
        expected = rc.sha(gen_f4.RXDECK)
    else:
        process = member.removeprefix("f4_ffe_pulse_")
        deck = gen_f4.ffe_deck(gen_f4.RSCALE[process])
        expected = hashlib.sha256(deck.encode("utf-8")).hexdigest()
    env = rep.get("environment", {})
    verify_hash_scope(member, rep)
    actual = env.get("netlist_sha256")
    if actual != expected:
        raise ValueError(f"{member}: netlist_sha256 {actual!r} does not match the expected deck {expected}")

    if member == "f4_ctle_ac_dense":
        # klt lists the root deck first, then the resolved includes. Compare
        # original bytes in that order so the check also works in relocated runs.
        circuit = "design/rx/netlists/ctle.spice"
        expected_hashes = (expected, rc.sha(repo / circuit))
        match env.get("netlist_closure"):
            case [{"sha256": root}, {"sha256": include}] if (root, include) == expected_hashes:
                return
        raise ValueError(f"{member}: netlist_closure must match the RX deck and its {circuit} include")


@dataclass
class CollectedMember:
    request: dict
    report: dict | None = None
    points: set = field(default_factory=set)
    inputs: dict = field(default_factory=dict)
    late: str | None = None
    missing: str | None = None


def input_hashes(batch_digest, members):
    pins = {"batch-set.json": batch_digest}
    for name in MEMBERS:  # stable renderer order, independent of the batch envelope's request order
        if name in members:
            pins.update(members[name].inputs)
    return pins


def collected_reports(out):
    """Resolve original member reports and verify any legacy flat copies."""
    batch = out / "batch-set.json"
    if not batch.exists():
        raise ValueError("No completed batch-set.json: only run_f4.sh record directories can be graded")
    data = batch.read_bytes()
    requests = json.loads(data)["requests"]
    if sorted(r["request"] for r in requests) != sorted(m + ".request.json" for m in MEMBERS):
        raise ValueError("Incomplete batch-set.json: expected one entry per F4 request")
    batch_digest = hashlib.sha256(data).hexdigest()
    members = {}

    for entry in requests:
        member = entry["request"].removesuffix(".request.json")
        collected = CollectedMember(entry)
        members[member] = collected
        flat = member + ".report.json"
        original = f"members/{member}/report.json"
        copies = {path: (out / path).read_bytes() for path in (original, flat) if (out / path).exists()}
        if len(copies) == 2 and copies[flat] != copies[original]:
            raise ValueError(f"Conflicting reports for {member}: {flat} disagrees with {original}")

        if entry["report"] is not None:
            # Batch records point directly at the member file in its original
            # directory; a legacy envelope may name a flat copy.
            path = entry["report"]
            if path not in copies:
                raise ValueError(f"Incomplete report collection for {member}: missing {path}")
            data = copies[path]
            rep = json.loads(data)
            verify_deck(member, rep)
            jobs = {job for job in report_job_ids(rep) if job}
            agree = entry["status"] == rep["status"]
            if "job_ids" in entry:
                expected_jobs = set(entry["job_ids"])
                if None in report_workers(rep):
                    # A lost shard has no worker record: the returning ones must still be ours.
                    agree = agree and bool(jobs) and jobs <= expected_jobs
                else:
                    agree = agree and jobs == expected_jobs
            if not agree:
                raise ValueError(f"Inconsistent report for {member}: status or job IDs disagree with batch-set.json")
            points, snapshot, digest = verify_request(member, out)
        else:
            if entry["status"] != "error":
                raise ValueError(f"Incomplete report collection for {member}: null report with {entry['status']} status")
            if not copies:
                _, collected.missing = rc.report_or_error(out, member)
                continue

            # klt can freeze a not_launched outcome and still collect a report
            # from the allocated job before exiting. Keep the frozen outcome
            # intact, and use the late result only with verified job provenance.
            path, data = next(iter(copies.items()))
            try:
                rep = json.loads(data)
                jobs = report_job_ids(rep)
                expected = entry.get("expected_report") or ""
                if ((entry.get("error") or {}).get("code") != "not_launched"
                        or (expected != flat and pathlib.Path(expected).parts[-3:] != pathlib.Path(original).parts)):
                    raise ValueError("batch outcome does not identify this member's pending report")
                if not jobs or not all(jobs) or not set(jobs) <= set(entry.get("job_ids") or []):
                    raise ValueError(f"job IDs {jobs} do not match the recorded request")
                verify_deck(member, rep)
                points, snapshot, digest = verify_request(member, out)
                collected.late = f"Late report accepted (status {rep['status']}, jobs {', '.join(jobs)})"
            except (ValueError, KeyError, TypeError, AttributeError) as exc:
                collected.late = collected.missing = f"Late report excluded: {exc}"
                collected.inputs[path] = hashlib.sha256(data).hexdigest()
                continue

        collected.inputs[path] = hashlib.sha256(data).hexdigest()
        collected.inputs[snapshot] = digest
        collected.points = points
        collected.report = rep

    return batch_digest, members


def grade_corners(tx, ct):
    """Grade R5 and R10 independently, and account for every pair where both analyses ran."""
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
        winner = res.get(best, {})
        no_eq = res.get((0, 0), {})
        ctle_only = choose({kj: v for kj, v in res.items() if kj[0] == 0})
        ffe_only = choose({kj: v for kj, v in res.items() if kj[1] == 0})
        comb[cid] = dict(
            best=list(best) if best is not None else None, isi=winner.get("isi"),
            cursor_v=winner.get("cursor_v"), cursors=winner.get("cursors"),
            isi_no_eq=no_eq.get("isi"), isi_ctle_only=res.get(ctle_only, {}).get("isi"),
            isi_ffe_only=res.get(ffe_only, {}).get("isi"),
            isi_grid=[[res.get((a, b), {}).get("isi") for b in range(8)] for a in CODES],
            cursor_no_eq_v=no_eq.get("cursor_v"), pairs=len(res),
            excluded_pairs=excluded_pairs(valid_tx, ct[k], res, r5[cid]["codes"]))
    return r10, r5, comb


# ---- comparison with the earlier CTLE (issue #475) ------------------------------------------
GAIN_KEYS = ("c0_g0p1g_db", "c7_g0p1g_db", "c0_g5g_db", "c7_g5g_db")


def ctle_helps(row):
    """The least-ISI pair uses a nonzero CTLE code and its ISI is below the best CTLE-code-0 pair
    (None where no setting pair was composed)."""
    if row["best"] is None or row["isi"] is None or row["isi_ffe_only"] is None:
        return None
    return row["best"][1] != 0 and row["isi"] < row["isi_ffe_only"]


def corner_figure(per_ctle, row):
    """The CTLE gains at 0.1 GHz and 5 GHz (codes 0 and 7) and the chosen pair of one corner."""
    gains = {} if per_ctle is None else {
        "c%d_%s" % (k, name): per_ctle[k][short] for k in (0, 7)
        for name, short in (("g0p1g_db", "g01"), ("g5g_db", "g5"))}
    row = row or {}
    return dict(gains, cursor_v=row.get("cursor_v"), isi=row.get("isi"),
                best=list(row["best"]) if row.get("best") is not None else None)


def load_baseline(path):
    """The composed F4 record of the earlier CTLE: per corner the CTLE gains of its dense AC report
    and the chosen pair's main cursor and ISI. Refuses a record that does not carry both."""
    path = pathlib.Path(path).resolve()
    grade_bytes = (path / "grade.json").read_bytes()
    grade = json.loads(grade_bytes)
    ctle_dir = path.parent / grade["sources"]["ctle"] if "sources" in grade else path
    candidates = [ctle_dir / "members" / MEMBERS[3] / "report.json", ctle_dir / (MEMBERS[3] + ".report.json")]
    report_path = next((c for c in candidates if c.is_file()), candidates[0])
    try:
        report_bytes = report_path.read_bytes()
    except OSError as exc:
        raise ValueError(f"{path.name}: the baseline record carries no {MEMBERS[3]} report ({exc.strerror})") from None
    rep = json.loads(report_bytes)
    gains = {}
    for c in rep["corners"]:
        if not analysis_completed(c):
            continue
        values = {m["name"]: m["value"] for m in c.get("measurements", [])
                  if m.get("status") == "pass" and finite(m.get("value"))}
        per = ctle_codes(values)
        gains[c["corner_id"]] = {"c%d_%s" % (k, name): per[k][short] for k in (0, 7)
                                 for name, short in (("g0p1g_db", "g01"), ("g5g_db", "g5"))}
    combined = grade.get("combined") or {}
    if not combined or not all(cid in gains for cid in combined):
        raise ValueError(f"{path.name}: the baseline record must carry a combined response and a CTLE report "
                         "with every composed corner")
    return dict(record=path.name, grade_sha256=hashlib.sha256(grade_bytes).hexdigest(),
                ctle_report=report_path.relative_to(path.parent).as_posix(),
                ctle_report_sha256=hashlib.sha256(report_bytes).hexdigest(),
                corners={cid: dict(gains[cid], cursor_v=row.get("cursor_v"), isi=row.get("isi"), best=row.get("best"))
                         for cid, row in combined.items()})


def comparison(ct, comb, baseline):
    """Today's figures beside the revised circuit's, and the CTLE-contributes rule of issue #475."""
    corners = {}
    for cid in sorted(set(comb) & set(baseline["corners"]), key=lambda cid: order(GRID_ID[cid])):
        revised = corner_figure(ct.get(GRID_ID.get(cid)), comb[cid])
        corners[cid] = dict(today=baseline["corners"][cid], revised=revised, ctle_helps=ctle_helps(comb[cid]))
    return dict(baseline={key: baseline[key] for key in ("record", "grade_sha256", "ctle_report", "ctle_report_sha256")},
                corners=corners, unshared=sorted(set(comb) ^ set(baseline["corners"])))


GRID_ID = {cid_of(k): k for k in GRID}


def build_record(out, members, inputs, sources=None, baseline=None):
    requests = [m.request for m in members.values()]
    reps = {name: members[name].report for name in MEMBERS if members[name].report is not None}
    missing = [(name, members[name].missing) for name in MEMBERS if members[name].missing is not None]
    late = {name: m.late for name, m in members.items() if m.late is not None}
    tx, ct, excluded = corner_data(reps, {name: members[name].points for name in reps})
    r10, r5, comb = grade_corners(tx, ct)
    grade = {"record": out.name, "corner_set": "27-point HBT-family grid (hbt_typ/bcs/wcs x 1.08/1.2/1.32 V x -40/27/125 C)",
             "r10": r10, "r5": r5, "combined": comb, "tx_corners": sorted("/".join(map(str, k)) for k in tx),
             "ctle_corners": len(ct), "excluded_corners": excluded,
             "input_sha256": inputs, "late_reports": late}
    if sources is not None:
        grade["sources"] = sources
    if baseline is not None:
        grade["comparison"] = comparison(ct, comb, baseline)
    text = render(out, grade, reps, missing, requests)
    grade["rendered_record_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return grade, text


def main(out, baseline=None):
    out = pathlib.Path(out).resolve()
    if all(os.path.lexists(out / name) for name in ("grade.json", "record.md")):
        raise FileExistsError(f"{out}: both outputs already exist. F4 records are append-only.")
    batch_digest, members = collected_reports(out)
    grade, text = build_record(out, members, input_hashes(batch_digest, members),
                               baseline=load_baseline(baseline) if baseline is not None else None)
    publish(out, grade_json(grade), text)
    return grade, text


def grade_json(grade):
    """The published bytes of a grade."""
    return json.dumps(grade, indent=1, sort_keys=True, allow_nan=False) + "\n"


def verify_existing(path, content):
    """Check a surviving output without modifying it or its appended errata."""
    existing = path.read_bytes()
    expected = content.encode("utf-8")
    if existing == expected:
        return
    if path.name == "record.md" and existing.startswith(expected):
        suffix = existing[len(expected):].lstrip()
        if re.match(rb"(?:#+ *)?Erratum *\(?\d{4}-\d{2}-\d{2}\b", suffix):
            return
    detail = ""
    if path.name == "grade.json":
        # Name the changed inputs, when the difference is in the input pins.
        try:
            old, new = json.loads(existing)["input_sha256"], json.loads(content)["input_sha256"]
            changed = sorted(name for name in old.keys() | new.keys() if old.get(name) != new.get(name))
        except (ValueError, KeyError, TypeError, AttributeError):
            changed = []
        if changed:
            detail = f" Changed input_sha256: {', '.join(changed)}."
    raise ValueError(f"{path} disagrees with the current inputs.{detail} F4 records are append-only.")


def verify_survivors(out, grade, record):
    """Read-only: every output already in `out` must agree with the recomputed one."""
    for name, content in (("grade.json", grade), ("record.md", record)):
        if os.path.lexists(out / name):
            verify_existing(out / name, content)


def publish(out, grade, record):
    """Publish missing outputs exclusively, with a checked retry after interruption."""
    outputs = {"grade.json": grade, "record.md": record}
    # Validate every survivor before writing either missing output.
    verify_survivors(out, grade, record)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        stage = pathlib.Path(tmp)
        for name, content in outputs.items():
            (stage / name).write_bytes(content.encode("utf-8"))
        for name, content in outputs.items():
            try:
                os.link(stage / name, out / name)
            except FileExistsError:
                # A retry or another publisher may have linked it first.
                verify_existing(out / name, content)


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


def why_not(members, reps, late):
    """Plain statement of what each of `members` delivered."""
    status = {m: "report excluded" for m in late if m not in reps}
    status.update({m: "report present" for m in reps})
    return "; ".join(f"`{m}`: {status.get(m, 'no report')}" for m in members)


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
    graded = [c for c, row in comb.items() if row["pairs"]]
    w(coverage_line(graded, "missing data or no usable setting pair"))
    w("")
    w("| corner | pair FFE/CTLE | pairs composed (of 32) | main cursor (mV) | pre | post | ISI chosen | ISI none | ISI ctle only | ISI ffe only |")
    w("|---|---|---|---|---|---|---|---|---|---|")
    for c, cb in comb.items():
        if cb["best"] is None:
            w(f"| {c} | n/a | 0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |")
            continue
        cur = cb["cursors"]
        w("| %s | %d / %d | %d | %.1f | %.3f | %.3f | %.3f | %s | %s | %s |" % (
            c, cb["best"][0], cb["best"][1], cb["pairs"], cb["cursor_v"] * 1e3, max(abs(x) for x in cur[:KCUR]),
            max(abs(x) for x in cur[KCUR + 1:]), cb["isi"], fmt(cb["isi_no_eq"], "{:.3f}"),
            fmt(cb["isi_ctle_only"], "{:.3f}"), fmt(cb["isi_ffe_only"], "{:.3f}")))
    w("")
    whole = sum(row["pairs"] == 32 for row in comb.values())
    w("Setting pairs accounted for: all 32 (4 FFE x 8 CTLE) are composed at %d of %d corners." % (whole, len(GRID)))
    missing = [cid_of(k) for k in GRID if cid_of(k) not in comb]
    if missing:
        w("All 32 pairs are unavailable where a TX or CTLE analysis is missing: %s." % ", ".join(missing))
    for c in comb:
        groups = {}
        for k, j, reason in comb[c]["excluded_pairs"]:
            groups.setdefault(reason, []).append((k, j))
        if groups:
            w("")
            w("- `%s`: %d of 32 pairs composed. Not composed: %s." % (
                c, comb[c]["pairs"], "; ".join("%s (%s)" % (reason, describe_pairs(pairs))
                                               for reason, pairs in groups.items())))
    w("")
    if not graded:
        w("**Not composed.** No corner has both CTLE data and a usable FFE/CTLE setting pair.")
        w("")
        return
    w("Cursors of the chosen pair (normalised to the main cursor), -3..+6 UI:")
    w("")
    w("| corner | -3 | -2 | -1 | 0 | +1 | +2 | +3 | +4 | +5 | +6 |")
    w("|---|---|---|---|---|---|---|---|---|---|---|")
    for c in graded:
        cur = comb[c]["cursors"]
        w("| %s | %s |" % (c, " | ".join("%.3f" % cur[KCUR + i] for i in range(-3, 7))))
    w("")
    mid = graded[len(graded) // 2]
    w("ISI grid of one corner (rows FFE code, columns CTLE code): %s." % mid)
    w("")
    w("| FFE \\ CTLE | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |")
    w("|---|---|---|---|---|---|---|---|---|")
    for a in CODES:
        w("| %d | %s |" % (a, " | ".join(fmt(x, "{:.3f}") for x in comb[mid]["isi_grid"][a])))
    w("")
    w("Per-corner numbers, the full cursor sets and the ISI grid of every corner are in `grade.json`, "
      "with `pairs` and `excluded_pairs` (FFE code, CTLE code, reason) accounting for all 32 setting pairs.")
    w("")


def pair_text(best):
    return "n/a" if best is None else "%d / %d" % tuple(best)


def comparison_section(w, cmp, combined, ctle_sha=None):
    b = cmp["baseline"]
    corners = cmp["corners"]
    w("## Revised CTLE against the earlier circuit (issue #475)")
    w("")
    intro = ("Today's figures come from the composed record `%s` (`grade.json` sha256 `%s`) and the CTLE report it names, "
             "`%s` (sha256 `%s`)" % (b["record"], b["grade_sha256"], b["ctle_report"], b["ctle_report_sha256"]))
    # Preserve the published description only for the two circuits it actually compared.
    if (ctle_sha == "228843ad51aeb305b9ea23b73c5f1d0a6b0b8b21938d6f1dc560a61c69c39fda"
            and b["record"] == "20261226-122000-43fbdc0-f4-ffe-ctle-composed"):
        intro += (": the CTLE it graded is `design/rx/netlists/ctle.spice` before issue #475 (Rt1 220 ohm, "
                  "Rca 2 kohm, 10 um AC-coupling MIM, RU 440 ohm). This record's CTLE moves the boost zero to about 4 GHz "
                  "(Rca 40 ohm, 26 um MIM, RU 510 ohm) and gives the flat pair more of the tail current (Rt1 130 ohm)")
    w(intro + ". Gains are the simulated differential gain of the dense AC bench at 0.1 GHz and 5 GHz for codes 0 and 7; "
      "the main cursor and ISI are those of the least-ISI pair. Simulated, never measured.")
    w("")
    w("Rule of issue #475: at every corner the least-ISI pair uses a nonzero CTLE code and its ISI is below the "
      "best CTLE-code-0 pair. Not a spec row; nothing here is graded.")
    w("")
    helps = [c["ctle_helps"] for c in corners.values()]
    met = sum(1 for x in helps if x is True)
    unmet = [c for c in corners if corners[c]["ctle_helps"] is False]
    uncomposed = [c for c in corners if corners[c]["ctle_helps"] is None]
    w("**CTLE lowers the residual ISI at %d of %d compared corners.**" % (met, len(corners)))
    w("")
    if unmet:
        w("Corners where the criterion is **unmet**: %s." % "; ".join(
            "%s (pair %s, ISI %s against %s with CTLE 0)" % (
                c, pair_text(corners[c]["revised"]["best"]), fmt(corners[c]["revised"]["isi"], "{:.3f}"),
                fmt(combined[c]["isi_ffe_only"], "{:.3f}"))
            for c in unmet))
        w("")
    if uncomposed:
        w("Corners with no composed setting pair in this record: %s." % ", ".join(uncomposed))
        w("")
    if cmp["unshared"]:
        w("Corners in only one of the two records: %s." % ", ".join(cmp["unshared"]))
        w("")
    w("| corner | LF gain c0 today / revised (dB) | LF gain c7 | 5 GHz gain c0 | 5 GHz gain c7 | main cursor today / "
      "revised (mV) | ISI today / revised | pair FFE/CTLE today / revised | CTLE lowers ISI |")
    w("|---|---|---|---|---|---|---|---|---|")
    for c, row in corners.items():
        t, r = row["today"], row["revised"]

        def gain(fig, key):
            return fmt(fig.get(key), "{:+.2f}")

        w("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            c, " / ".join(gain(x, "c0_g0p1g_db") for x in (t, r)), " / ".join(gain(x, "c7_g0p1g_db") for x in (t, r)),
            " / ".join(gain(x, "c0_g5g_db") for x in (t, r)), " / ".join(gain(x, "c7_g5g_db") for x in (t, r)),
            " / ".join(fmt(None if x["cursor_v"] is None else x["cursor_v"] * 1e3, "{:.1f}") for x in (t, r)),
            " / ".join(fmt(x["isi"], "{:.3f}") for x in (t, r)),
            " / ".join(pair_text(x["best"]) for x in (t, r)),
            {True: "yes", False: "no", None: "n/a"}[row["ctle_helps"]]))
    w("")
    w("Per-corner figures are in `grade.json` under `comparison`.")
    w("")


def absent_requests(w, out, requests, late, sources):
    """Preserve the original outcomes, including any separately verified late reports."""
    absent = [r for r in requests if r["report"] is None]
    if not absent:
        return
    w("## Requests without a report in the batch outcome")
    w("")
    if sources:
        w(f"The TX requests come from `{sources['tx']}/batch-set.json` and the CTLE request "
          f"from `{sources['ctle']}/batch-set.json`.")
    else:
        w("From the batch-set envelope beside this file (`batch-set.json`; `batch-set.stderr.txt` is the client's log).")
    w("")
    w("| request | status | code | job ids | subsequent report |")
    w("|---|---|---|---|---|")
    for r in absent:
        err = r.get("error") or {}
        member = r["request"].removesuffix(".request.json")
        w("| %s | %s | %s | %s | %s |" % (r["request"], r["status"], err.get("code"),
                                         ", ".join(r.get("job_ids") or []), late.get(member, "none")))
    w("")
    log = out / "batch-set.stderr.txt"
    if not sources and log.exists() and "batch_no_capacity" in log.read_text():
        w("The client log holds `batch_no_capacity` launch refusals.")
        w("")


def render(out, grade, reps, missing, requests):
    r10, r5, comb = grade["r10"], grade["r5"], grade["combined"]
    late = grade["late_reports"]
    L = []
    w = L.append
    w("# F4 record %s: CTLE and FFE settings across PVT and their combined CH-A pulse response (issue #460)" % out.name)
    w("")
    w("**Simulated, never measured; not a signoff.** R5 and R10 are PROPOSED rows of `spec/target-spec.md` (issue #2, "
      "not ratified) and are graded here against the first-look rules stated in each section. The operator ruling of "
      "2026-12-25 on PR #47 holds ratification until EE findings F1 to F4 are simulated; this record is F4.")
    w("")
    if "sources" in grade:
        tx, ctle = grade["sources"]["tx"], grade["sources"]["ctle"]
        w(f"**Composed from two fleet records.** The TX members come from `{tx}` and the CTLE member from `{ctle}`; "
          "no member was re-run and no report was altered. Each source record passes the renderer's checks on its "
          "own; the reports stay where their batch envelopes put them, and every CTLE input path below is "
          f"prefixed with `{ctle}`. Only the combined response needed both in one place.")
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
    w("What that leaves open: the loaded FFE figures hold for an ideal enable drive, so what the `ffe_en` cell's own "
      "drive of the `vbp` bases costs the de-emphasis is not in them; the CTLE peaking is what ideal resistors give, "
      "so the spread of real resistors is not in these numbers; and no figure here is a distribution over mismatch. "
      "The per-corner extrema bound the HBT family, supply and temperature only, and nothing on an omitted axis is graded.")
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
    for path, digest in grade["input_sha256"].items():
        w(f"- Input `{path}`: sha256 `{digest}`")
    w("")
    w("## Runs")
    w("")
    w("- Runner: `sim/bench/run_f4.sh`. The set envelope is `batch-set.json` "
      "(four members, up to four in flight, 600 s capacity wait per pass). Capacity re-submits per "
      "request in this run: %s." % ", ".join(
          "`%s` %d" % (r["request"].removesuffix(".request.json"), r.get("capacity_retries") or 0)
          for r in requests))
    for line in rc.run_status_lines(reps, [(m, msg) for m, msg in missing if m not in late]):
        w(line)
    for label, rep in reps.items():
        for c in rep["corners"]:
            for diag in c.get("diagnostics", []):
                w(f"- {label}/{c['corner_id']} ({c['status']}): {diag['severity']} "
                  f"`{diag['code']}` — {diag['message']}")
    for reason in grade["excluded_corners"]:
        w("- Excluded corner: " + reason)
    w("")
    absent_requests(w, out, requests, late, grade.get("sources"))
    if not r10 and not r5:
        w("## Result: no graded corner")
        w("")
        if reps or late:
            w("Reports were collected, but none supplied a usable R5 or R10 corner. %s." % why_not(MEMBERS, reps, late))
        else:
            w("No request produced a report. This record carries **no transistor-level result**. %s." %
              why_not(MEMBERS, reps, late))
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
        w("**Not graded.** %s." % why_not(["f4_ctle_ac_dense"], reps, late))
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
        w("**Not graded.** %s." % why_not(MEMBERS[:3], reps, late))
        w("")

    # ---- combined
    w("## Combined TX FFE -> CH-A -> CTLE single-bit response")
    w("")
    w("**Simulated (behavioural composition over transistor-level records), never measured.** 32 setting "
      "pairs per corner (4 FFE x 8 CTLE), each either composed or listed with the reason it is not. A pair is "
      "composed only with a complete TX waveform, defined FFE de-emphasis "
      "and pulse ratios, all CTLE complex samples for that code, and a positive composed main cursor.")
    w("")
    w("- TX: the sampled single-bit response of this record's `f4_ffe_pulse_*` reports (32 samples per UI, -1..+5 UI), "
      "baseline-subtracted and taken as linear (superposition); the driver's pattern dependence enters only through the "
      "isolated pulse.")
    w("- Channel: CH-A of `spec/channel/channel_model.py` (R14, DR-004): IL = %s sqrt(f) + %s f dB, **pure %s ns delay, "
      "no dispersion, no reflections** -- an analytic model, fitted to no transistor-level record by design."
      % (*channel_model.CHANNELS["CH-A"], channel_model.TD_NS))
    w("- CTLE: the **simulated small-signal complex response** of this record's `f4_ctle_ac_dense` report at 23 frequencies "
      "from 10 MHz to 15 GHz (real and imaginary parts of `dif`). All 23 frequencies lie on the 10 MHz linear AC "
      "sweep grid. The composition linearly interpolates between the 23 samples, "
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
        w("**Not composed.** No corner has both CTLE data and a usable FFE/CTLE setting pair. %s." % why_not(MEMBERS, reps, late))
        w("")

    cmp = grade.get("comparison")
    if cmp:
        closure = reps.get(MEMBERS[3], {}).get("environment", {}).get("netlist_closure", [])
        ctle_sha = closure[1]["sha256"] if len(closure) == 2 else None  # verified root deck, then CTLE include
        comparison_section(w, cmp, comb, ctle_sha)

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
    if cmp:
        helps = [row["ctle_helps"] for row in cmp["corners"].values()]
        w("- CTLE lowers the residual ISI (issue #475): met at %d of %d compared corners%s." % (
            sum(1 for x in helps if x is True), len(helps),
            "; unmet at " + ", ".join(c for c in cmp["corners"] if cmp["corners"][c]["ctle_helps"] is False)
            if any(x is False for x in helps) else ""))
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
    if len(sys.argv) not in (2, 3):
        raise SystemExit("usage: make_record_f4.py <record directory> [<baseline composed record directory>]")
    try:
        main(*sys.argv[1:])
    except (FileExistsError, ValueError, OSError) as exc:
        raise SystemExit(str(exc)) from None
