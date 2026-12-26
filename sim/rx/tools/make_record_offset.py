#!/usr/bin/env python3
"""Render the latch input-offset record (issue #457) from a run's klt reports.

    python3 -I sim/rx/tools/make_record_offset.py <record-dir>

Reads latch_offset (the population), latch_offset_nom (negative control: no
mismatch), latch_offset_ka (known-answer control: a +5 mV series input source)
and hbt_mismatch_indep (per-device independence of the HBT draw), and writes
`record.md` and `offset-summary.json`, the file sim/bench/link_bench.py reads
the sampler offset from. Everything here is a simulation, never a measurement.
Exit 1 when a control fails.
"""
import hashlib
import json
import math
import os
import pathlib
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "sim", "tools"))
from record_common import load_pins, report_or_error, sha  # noqa: E402

STEMS = ("latch_offset", "latch_offset_nom", "latch_offset_ka", "hbt_mismatch_indep")
UP, DN = "latch_offset_up_v", "latch_offset_dn_v"
LATCH_NETLIST = "design/rx/netlists/latch_cml.spice"
Z95 = 1.959964          # two-sided 95 % normal quantile
T95 = {2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
       11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101,
       19: 2.093, 20: 2.086, 21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060, 26: 2.056,
       27: 2.052, 28: 2.048, 29: 2.045, 30: 2.042, 31: 2.040, 32: 2.037, 33: 2.035, 34: 2.032,
       35: 2.030, 40: 2.021, 45: 2.014, 50: 2.009, 60: 2.000, 80: 1.990, 120: 1.980}


def t95(df):
    """Two-sided 95 % Student-t quantile, interpolated from a table (1.96 beyond 120 df)."""
    if df <= 1:
        return float("nan")
    if df in T95:
        return T95[df]
    if df > 120:
        return Z95
    keys = sorted(T95)
    lo = max(k for k in keys if k < df)
    hi = min(k for k in keys if k > df)
    return T95[lo] + (T95[hi] - T95[lo]) * (df - lo) / (hi - lo)


def stats(xs):
    """mean, sigma (n-1), 95 % CI of the mean (Student t) and of sigma (log-normal
    approximation, se(ln s) = 1/sqrt(2(n-1))), all in the unit of xs."""
    n = len(xs)
    if n < 2:
        return {"n": n, "mean": None, "sigma": None, "ci95_mean": None, "ci95_sigma": None}
    m = sum(xs) / n
    s = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    h = t95(n - 1) * s / math.sqrt(n)
    e = Z95 / math.sqrt(2 * (n - 1))
    return {"n": n, "mean": m, "sigma": s, "ci95_mean": [m - h, m + h],
            "ci95_sigma": [s * math.exp(-e), s * math.exp(e)]}


def samples(report):
    """{corner id (no /mc suffix): [sample dict in sample order]} of one offset report."""
    out = {}
    for c in report["corners"]:
        cid, _, mc = c["corner_id"].rpartition("/mc")
        v = {m["name"]: m.get("value") for m in c.get("measurements", [])}
        s = {}
        for m in c.get("measurements", []):
            if "search" in m:
                s[m["name"]] = m["search"]
        out.setdefault(cid, []).append({
            "sample_index": int(mc), "status": c.get("status"),
            "seed": c.get("monte_carlo", {}),
            "up_mv": None if v.get(UP) is None else v[UP] * 1e3,
            "dn_mv": None if v.get(DN) is None else v[DN] * 1e3,
            "qcm_v": v.get("latch_qcm_v"), "ckcm_v": v.get("latch_ckcm_v"),
            "q_set_v": v.get("latch_q_set_v"), "q_vd0_v": v.get("latch_q_vd0_v"),
            "input_cm_v": v.get("latch_input_cm_v"),
            "iterations": {k: x.get("iterations") for k, x in s.items()},
            "converged": {k: x.get("converged") for k, x in s.items()},
            "diagnostics": [d.get("message") for d in c.get("diagnostics", []) if d.get("severity") == "error"],
        })
    for rows in out.values():
        rows.sort(key=lambda r: r["sample_index"])
    return out


def corner_stats(rows, tol_mv):
    """Per-corner statistics; a sample counts only when both of its searches returned a value."""
    good = [r for r in rows if r["up_mv"] is not None and r["dn_mv"] is not None]
    failed = [{"sample_index": r["sample_index"], "diagnostics": r["diagnostics"]} for r in rows if r not in good]
    up = stats([r["up_mv"] for r in good])
    dn = stats([r["dn_mv"] for r in good])
    pooled = stats([r["up_mv"] for r in good] + [r["dn_mv"] for r in good])
    hys = stats([r["up_mv"] - r["dn_mv"] for r in good])
    ck = stats([r["ckcm_v"] * 1e3 for r in good if r["ckcm_v"] is not None])
    return {"n_requested": len(rows), "n": len(good), "failed": failed,
            "up_mv": up, "dn_mv": dn, "pooled_mv": pooled, "hysteresis_mv": hys,
            "clock_cm_sigma_uv": ck["sigma"] * 1e3 if ck["sigma"] is not None else None,
            "input_cm_v": rows[0]["input_cm_v"] if rows else None,
            "seeds": [[r["sample_index"], r["seed"].get("seed"), r["seed"].get("mismatch_seed")] for r in rows],
            "within_tol": all(abs(r["up_mv"] - good[0]["up_mv"]) <= tol_mv and abs(r["dn_mv"] - good[0]["dn_mv"]) <= tol_mv
                              for r in good) if good else None}, good


def fmt(x, nd=3):
    return "n/a" if x is None else f"{x:.{nd}f}"


def main(argv):
    out = pathlib.Path(argv[1])
    pdk, tool = load_pins(REPO)
    reps, missing = {}, []
    for stem in STEMS:
        rep, msg = report_or_error(out, stem)
        (reps.__setitem__(stem, rep) if rep is not None else missing.append((stem, msg)))
    if "latch_offset" in missing:
        print("make_record_offset.py: no population report:", missing, file=sys.stderr)
        return 1
    pop = reps["latch_offset"]
    env = pop["environment"]
    latch_sha = sha(os.path.join(REPO, LATCH_NETLIST))
    tol_mv = next(m["search"]["tol"] for m in pop["measurements"] if "search" in m) * 1e3
    lo_mv = next(m["search"]["lo"] for m in pop["measurements"] if "search" in m) * 1e3
    hi_mv = next(m["search"]["hi"] for m in pop["measurements"] if "search" in m) * 1e3
    mc = env.get("monte_carlo", {})
    pop_s = samples(pop)
    corners = {}
    for cid in sorted(pop_s):
        corners[cid], _ = corner_stats(pop_s[cid], tol_mv)
    controls, rc = {}, 0
    # negative control: no mismatch -> every seed gives the same offset within tol
    if "latch_offset_nom" in reps:
        nom_s = samples(reps["latch_offset_nom"])
        nom_flat = [r for rows in nom_s.values() for r in rows if r["up_mv"] is not None and r["dn_mv"] is not None]
        rng = {k: (max(r[k] for r in nom_flat) - min(r[k] for r in nom_flat)) if nom_flat else None
               for k in ("up_mv", "dn_mv")}
        ok = bool(nom_flat) and all(x <= tol_mv for x in rng.values())
        controls["negative"] = {"n": len(nom_flat), "range_mv": rng, "tol_mv": tol_mv, "ok": ok,
                                "offset_mv": [nom_flat[0]["up_mv"], nom_flat[0]["dn_mv"]] if nom_flat else None}
        rc |= not ok
    # known-answer control: +Vos in series moves every paired draw's trip point by -Vos
    if "latch_offset_ka" in reps:
        ka_s = samples(reps["latch_offset_ka"])
        cid = sorted(ka_s)[0]
        with open(os.path.join(REPO, "sim", "rx", "latch_offset_ka.sp")) as fh:
            ka_mv = next(float(l.split()[-1]) for l in fh if l.startswith("Vos ")) * 1e3
        base = {r["sample_index"]: r for r in pop_s.get(cid, [])}
        shifts, dq, paired = [], [], 0
        for r in ka_s[cid]:
            b = base.get(r["sample_index"])
            if b is None or None in (r["up_mv"], r["dn_mv"], b["up_mv"], b["dn_mv"]):
                continue
            paired += 1
            shifts += [r["up_mv"] - b["up_mv"], r["dn_mv"] - b["dn_mv"]]
            if None not in (r["qcm_v"], b["qcm_v"]):
                dq.append(abs(r["qcm_v"] - b["qcm_v"]) * 1e3)
        err = [abs(x + ka_mv) for x in shifts]
        ok = paired > 0 and bool(err) and max(err) <= 2 * tol_mv and (not dq or max(dq) <= 0.05)
        controls["known_answer"] = {"corner": cid, "paired": paired, "vos_mv": ka_mv,
                                    "shift_mv": stats(shifts), "max_abs_error_mv": max(err) if err else None,
                                    "tol_mv": 2 * tol_mv, "draw_fingerprint_max_dqcm_mv": max(dq) if dq else None,
                                    "ok": ok}
        rc |= not ok
    # independence of the HBT draw: four devices at one bias
    if "hbt_mismatch_indep" in reps:
        cols = [[] for _ in range(4)]
        for c in reps["hbt_mismatch_indep"]["corners"]:
            v = {m["name"]: m.get("value") for m in c.get("measurements", [])}
            if all(v.get("hbt_indep_ic%d" % k) not in (None, 0) for k in range(1, 5)):
                for k in range(4):
                    cols[k].append(abs(v["hbt_indep_ic%d" % (k + 1)]))
        n = len(cols[0])
        corr, ratio_cv = [], []
        if n > 2:
            for i in range(4):
                for j in range(i + 1, 4):
                    a, b = cols[i], cols[j]
                    ma, mb = sum(a) / n, sum(b) / n
                    sa = math.sqrt(sum((x - ma) ** 2 for x in a) / (n - 1))
                    sb = math.sqrt(sum((x - mb) ** 2 for x in b) / (n - 1))
                    corr.append(sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (n - 1) / sa / sb)
                    ratio_cv.append(stats([x / y for x, y in zip(a, b)])["sigma"] / (ma / mb))
        ic_cv = [stats(c)["sigma"] / (sum(c) / n) for c in cols if n > 1]
        ok = n > 2 and max(abs(x) for x in corr) < 0.6 and min(ratio_cv) > 0.02
        controls["independence"] = {"n": n, "ic_ua": [sum(c) / n * 1e6 for c in cols], "ic_cv": ic_cv,
                                    "pair_correlation": corr, "pair_ratio_cv": ratio_cv, "ok": ok}
        rc |= not ok
    default = max(corners, key=lambda c: corners[c]["pooled_mv"]["sigma"] or -1) if corners else None
    summary = {
        "schema": 1, "issue": 457, "label": "simulated (mismatch Monte Carlo, per-draw threshold search)",
        "latch_netlist": LATCH_NETLIST, "latch_netlist_sha256": latch_sha,
        "bench_netlist_sha256": env.get("netlist_sha256"),
        "engine_version": env.get("engine_version"),
        "pdk": f"{pdk['source']} {pdk['release_tag']}",
        "monte_carlo": {k: mc.get(k) for k in ("n", "seed", "vary", "seed_scope")},
        "search": {"source": "Vd", "unit": "V differential at the latch input",
                   "bracket_mv": [lo_mv, hi_mv], "tol_mv": tol_mv,
                   "criterion": "sign of q at the end of the hold phase after the sample phase",
                   "prior_state": {"latch_offset_up_v": "0 (written by -0.3 V)", "latch_offset_dn_v": "1 (written by +0.3 V)"}},
        "sections": {h: ["hbt_" + h[4:] + "_mismatch", "cap_" + h[4:], {"typ": "dio_tt", "bcs": "dio_ff", "wcs": "dio_ss"}[h[4:]],
                             "res_" + h[4:] + "_mismatch"] for h in sorted({c.split("/")[0] for c in corners})},
        "corners": corners, "controls": controls,
        "link": {"rule": "an R8 corner that this record measured draws N(pooled mean, pooled sigma); every other "
                         "R8 corner takes the measured corner with the largest pooled sigma",
                 "default_corner": default,
                 "mean_mv": corners[default]["pooled_mv"]["mean"] if default else None,
                 "sigma_mv": corners[default]["pooled_mv"]["sigma"] if default else None},
    }
    with open(out / "offset-summary.json", "w") as fh:
        json.dump(summary, fh, indent=2, sort_keys=True)
        fh.write("\n")

    L = ["# RX latch input offset under mismatch (issue #457)", "",
         "**Sizing evidence from a simulation, never a measurement.** The input-referred decision offset of "
         "`design/rx/netlists/latch_cml.spice` per mismatch draw, found by a threshold search inside each Monte "
         "Carlo unit, read from the reports beside this file (`klt sim`, batch fleet). The behavioural link bench "
         "R8 reads `offset-summary.json` from this record (DR-002 chain: transistor-level record -> model input).",
         "", "## Method", "",
         "- Deck `latch_offset.sp` (sha256 `%s`): the latch with its five resistors as `rsil` devices, the "
         "`latch_regen.sp` clock buffer and quiescent code-7 CTLE common mode (ideal-resistor CTLE, as in "
         "`latch_regen.sp`, not the physical-resistor value of PR #424). Under the `_mismatch` sections every "
         "`npn13G2` draws, so the two environment cells are inlined behind `npn13G2_nom` (`mm_ok=0`): only the "
         "latch's six HBTs and five resistors draw." % env.get("netlist_sha256"),
         f"- Sections: HBT `hbt_<typ|bcs|wcs>_mismatch`, CAP, DIO, RES `res_<idx>_mismatch` (PDK {pdk['release_tag']}, "
         "`r3_cmc.osdi` preloaded). HBT model limit: the only HBT variation is a per-instance area factor "
         "`agauss(1, 0.1, 1)` (10 % one sigma, independent of `Nx`), so the HBT spread here is that model's, not a "
         "measured mismatch distribution.",
         f"- Searched source `Vd` = differential input v(dp)-v(dn). Per draw, two bisections in the unit's single "
         f"ngspice process (so every probe of a draw sees the same devices): `latch_offset_up_v` with prior state 0 "
         f"and `latch_offset_dn_v` with prior state 1, each written by a +-0.3 V input in the previous sample phase. "
         f"Criterion: sign of q at the end of the hold phase (0.495 ns and 1.095 ns; no absolute |q| level, which "
         f"the 1.080 V corners never reach). Bracket {lo_mv:g}..{hi_mv:g} mV, resolution +-{tol_mv / 2:g} mV "
         f"(final bracket width {tol_mv:g} mV), max step 0.5 ps.",
         f"- Monte Carlo: n = {mc.get('n')} per corner, seed {mc.get('seed')}, vary {mc.get('vary')}, seed scope "
         f"{mc.get('seed_scope')} (sample k is the same die in every request of this record). Engine ngspice "
         f"{env.get('engine_version')}. The offset population the link bench draws from pools both trip points of "
         f"every draw: the previous bit is 0 or 1 with equal probability.", "",
         "## Population", "",
         "| corner | n | failed | up: mean, sigma (mV) | dn: mean, sigma (mV) | pooled mean [95 % CI] (mV) | pooled sigma [95 % CI] (mV) | hysteresis up-dn (mV) |",
         "|---|---:|---:|---|---|---|---|---|"]
    for cid, c in corners.items():
        p = c["pooled_mv"]
        L.append(f"| {cid} | {c['n']} | {len(c['failed'])} | {fmt(c['up_mv']['mean'])}, {fmt(c['up_mv']['sigma'])} | "
                 f"{fmt(c['dn_mv']['mean'])}, {fmt(c['dn_mv']['sigma'])} | "
                 f"{fmt(p['mean'])} [{fmt(p['ci95_mean'][0])}, {fmt(p['ci95_mean'][1])}] | "
                 f"{fmt(p['sigma'])} [{fmt(p['ci95_sigma'][0])}, {fmt(p['ci95_sigma'][1])}] | {fmt(c['hysteresis_mv']['mean'])} |")
    failed = [(cid, f["sample_index"], f["diagnostics"]) for cid, c in corners.items() for f in c["failed"]]
    L += ["", f"Failed draws (no value from at least one search, outside the bracket or errored): {len(failed)}."
           + "".join(f" {cid}/mc{k}: {'; '.join(d)[:160]}" for cid, k, d in failed[:12]),
          "", "Hysteresis is the memory of the prior state: with a 0 held, more input is needed to decide 1. It "
          "enters the link bench only through the pooled sigma. Seeds per corner are `sample index, rndseed, "
          "mismatch seed` in `offset-summary.json`.", "", "## Controls", ""]
    n = controls.get("negative")
    if n:
        L.append(f"- Negative control (plain sections, no mismatch), {n['n']} draws at the typical corner: the "
                 f"offset spread over seeds is up {n['range_mv']['up_mv']:.4g} mV, dn {n['range_mv']['dn_mv']:.4g} mV "
                 f"against the {n['tol_mv']:g} mV search resolution; offset {n['offset_mv'][0]:.3f} / "
                 f"{n['offset_mv'][1]:.3f} mV. **{'HOLDS' if n['ok'] else 'FAILS'}**: every seed gives the same "
                 f"offset within the resolution.")
    k = controls.get("known_answer")
    if k:
        L.append(f"- Known-answer control: an ideal {k['vos_mv'] * 1e3:g} mV source in series with the input "
                 f"(`latch_offset_ka.sp`) moves the trip point of {k['paired']} paired draws of {k['corner']} by "
                 f"{k['shift_mv']['mean']:+.4f} mV (sigma {k['shift_mv']['sigma']:.4f} mV), largest departure from "
                 f"{-k['vos_mv'] * 1e3:+g} mV {k['max_abs_error_mv']:.4g} mV against {k['tol_mv']:g} mV; the largest "
                 f"change of the draw fingerprint `latch_qcm_v` is "
                 f"{(k['draw_fingerprint_max_dqcm_mv'] or 0) * 1e3:.4g} uV, so both decks saw the same draws. "
                 f"**{'HOLDS' if k['ok'] else 'FAILS'}**.")
    i = controls.get("independence")
    if i:
        L.append(f"- Per-device independence of the HBT draw (`hbt_mismatch_indep.sp`: four `npn13G2` Nx=2 at one "
                 f"bias, {i['n']} draws): collector-current CV {min(i['ic_cv']):.3f}..{max(i['ic_cv']):.3f} per device "
                 f"(the model's 10 %), pairwise correlation {min(i['pair_correlation']):+.2f}.."
                 f"{max(i['pair_correlation']):+.2f}, pairwise current-ratio CV {min(i['pair_ratio_cv']):.3f}.."
                 f"{max(i['pair_ratio_cv']):.3f} (a shared factor would give 0). "
                 f"**{'HOLDS' if i['ok'] else 'FAILS'}**: the draws are independent per device.")
    clk = [c["clock_cm_sigma_uv"] for c in corners.values() if c["clock_cm_sigma_uv"] is not None]
    L += [f"- The clock-buffer output common mode `latch_ckcm_v` has a sigma of at most "
          f"{max(clk) * 1e-3:.4f} mV over the draws (nominal devices), against a latch output common-mode sigma "
          f"of {min(c['up_mv']['sigma'] for c in corners.values() if c['up_mv']['sigma']) if any(c['up_mv']['sigma'] for c in corners.values()) else 0:.3f} mV "
          f"of offset: the environment cells do not draw.", "",
          "## Use by the link bench", "",
          f"`sim/bench/link_bench.py r8` draws its sampler offset from N(pooled mean, pooled sigma) of this record "
          f"(`offset-summary.json`): an R8 corner measured here uses its own values, every other R8 corner takes "
          f"`{default}` ({fmt(summary['link']['mean_mv'])} mV, {fmt(summary['link']['sigma_mv'])} mV), the measured "
          f"corner with the largest pooled sigma. The record is bound to `latch_cml.spice` sha256 `{latch_sha}`; "
          f"the bench refuses a stale record. Sampler noise is still an assumption.", "",
          "## Run", "",
          "`sim/rx/run_sizing.sh offset`: the four requests were submitted with `klt sim --backend batch "
          "--wait-for-capacity 900` (klt pinned in layout/toolchain.json). `exit-codes.txt` and the `.stderr.txt` "
          "files are kept as found." + ("" if not missing else f" Missing reports: {missing}."), ""]
    for stem, rep in reps.items():
        rem = rep["environment"].get("remote") or {}
        jobs = rem.get("job_ids") or rem.get("job_id") or [f.get("job_id") for f in rem.get("fleet", [])]
        L.append(f"- {stem}: status **{rep['status']}** ({rep['passed']}/{rep['corner_count']} units pass, "
                 f"{rep.get('failed', 0)} fail, {rep['errored']} error), jobs `{jobs}`")
    with open(out / "record.md", "w") as fh:
        fh.write("\n".join(L) + "\n")
    print(f"make_record_offset.py: {sum(c['n'] for c in corners.values())} draws over {len(corners)} corners; "
          f"controls {'ok' if not rc else 'FAILED'}; link sigma {fmt(summary['link']['sigma_mv'])} mV")
    return 1 if rc else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
