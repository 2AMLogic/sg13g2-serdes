#!/usr/bin/env python3
"""Render sim/rx/records/<id>-mc/record.md from the two physical-resistor Monte Carlo
reports (issue #349): latch_regen_mc.report.json and ctle_tran_mc.report.json.

    python3 -I sim/rx/tools/make_record_mc.py <record-dir>

Also writes r3-mc-summary.json, the per-corner statistics of the R3 stress rows, so the
record stays readable without the hundreds-of-megabyte reports (archived gzipped).
Simulated, never measured.
"""
import json
import os
import sys

VC_MAX, VCE_MAX, VBE_REV = 1.32, 1.4, 1.0
K = 3.0
IDEAL_LATCH = "sim/rx/records/20261207-rx-collector-ceiling/after"   # archived: inputs-and-reports.tar.gz
IDEAL_CTLE = "sim/rx/records/20261123-102613-14d2158/ctle_tran.report.json"
# The ideal-resistor maxima the record compares against (DR-018 "Revised transient stress").
IDEAL = {"latch": 1.31076, "clk1": 1.30223, "clk2": 1.30691, "ctle": 1.31451}
IDEAL_CM = {"hbt_bcs/1.320V/125C": 0.7417, "hbt_typ/1.320V/125C": 0.7861, "hbt_wcs/1.320V/125C": 0.8422}
FAMILIES = {
    "latch": ["latch_xl_qs1_vc_max", "latch_xl_qh1_vc_max", "latch_xl_qs2_vc_max", "latch_xl_qh2_vc_max",
              "latch_xl_qts_vc_max", "latch_xl_qth_vc_max"],
    "clk1": ["clk_xclk_qi1a_vc_max", "clk_xclk_qi1b_vc_max", "clk_xclk_qq1a_vc_max", "clk_xclk_qq1b_vc_max"],
    "clk2": ["clk_xclk_qi2a_vc_max", "clk_xclk_qi2b_vc_max", "clk_xclk_qq2a_vc_max", "clk_xclk_qq2b_vc_max"],
}
REGEN_CARDS = ("latch_t_regen_up", "latch_t_regen_dn")


def load(path):
    with open(path) as f:
        return json.load(f)


def meas(report):
    return {m["name"]: m for m in report["measurements"]}


def window(b):
    """mean + K sigma of one by_corner row, or None without a population."""
    if b["mean"] is None or b["stddev"] is None:
        return None
    return b["mean"] + K * b["stddev"]


def family_corner(ms, names, i):
    """The worst of one device family at corner index i: (mean+3sigma, its device, max, its
    device, n, errored, over-limit sample count from the raw corner list is added later)."""
    hi, hi_dev, mx, mx_dev, n, er = None, None, None, None, 0, 0
    for name in names:
        b = ms[name]["monte_carlo"]["by_corner"][i]
        w = window(b)
        if w is not None and (hi is None or w > hi):
            hi, hi_dev = w, name
        if b["max"] is not None and (mx is None or b["max"] > mx):
            mx, mx_dev = b["max"], name
        n += b["n"]
        er += b["errored"]
    return hi, hi_dev, mx, mx_dev, n, er


def over_limit(report, prefix, suffix, limit):
    """{corner (no /mcK): device-samples above limit}; and the worst sample value."""
    out, worst = {}, None
    for c in report["corners"]:
        if c["status"] == "error":
            continue
        cid = c["corner_id"].rsplit("/", 1)[0]
        hit = False
        for m in c["measurements"]:
            if m["name"].startswith(prefix) and m["name"].endswith(suffix) and m["value"] is not None:
                hit = hit or m["value"] > limit
                if worst is None or m["value"] > worst[0]:
                    worst = (m["value"], m["name"], c["corner_id"])
        if hit:
            out[cid] = out.get(cid, 0) + 1
    return out, worst


def errors_by_corner(report):
    out = {}
    for c in report["corners"]:
        if c["status"] == "error":
            cid = c["corner_id"].rsplit("/", 1)[0]
            out[cid] = out.get(cid, 0) + 1
    return out


def regeneration_misses(report, measurements):
    """Group graded decision-level timing misses by process, supply and temperature."""
    limits = {name: measurements[name]["limits"]["max"] for name in REGEN_CARDS}
    misses = {}
    for sample in report["corners"]:
        if sample["status"] != "fail":
            continue
        sample_id = sample["corner_id"]
        cid = sample_id.rsplit("/", 1)[0]
        for m in sample["measurements"]:
            name, value = m["name"], m["value"]
            if name in limits and m["status"] == "fail" and value is not None and value > limits[name]:
                misses.setdefault(cid, []).append((sample_id, name, value * 1e12, m["margin"] * 1e12))
    return misses


def abort_codes(report):
    """'code xN, ...' over the errored samples' non-measurement diagnostics, or ''."""
    n = {}
    for c in report["corners"]:
        if c["status"] == "error":
            for code in {d.get("code") for d in c.get("diagnostics") or []} - {"measurement", None}:
                n[code] = n.get(code, 0) + 1
    return ", ".join("`%s` x%d" % kv for kv in sorted(n.items()))


def f(v, fmt="%.5f"):
    return "n/s" if v is None else fmt % v


def mv(v):
    return "n/s" if v is None else "%.2f" % (v * 1e3)


def provenance(report):
    env = report["environment"]
    rem = env.get("remote", {}) or {}
    fleet = rem.get("fleet") or []
    prov = report.get("provenance", {}) or {}
    return {
        "engine": env.get("engine_version"), "host": env.get("engine_host"), "backend": (env.get("backend") or {}).get("resolved") if isinstance(env.get("backend"), dict) else env.get("backend"),
        "client": sorted({(j.get("client_klt_version") or "?") for j in fleet}) if fleet else None,
        "runner": sorted({(j.get("runner_klt_version") or "?") for j in fleet}) if fleet else None,
        "units": "%s / %s" % ((rem.get("run") or {}).get("completed_units"), (rem.get("run") or {}).get("total_units")),
        "osdi_sha": sorted({o.get("sha256") for o in env.get("osdi_preload_runner_resolved") or []}) or None,
        "compat": rem.get("runner_compatibility"), "jobs": len(fleet) or len(rem.get("job_ids") or []) or None,
        "instance": sorted({(j.get("instance_type") or "?") for j in fleet}) if fleet else None,
        "klt_version": prov.get("klt_version"), "netlist_sha": (prov.get("input") or {}).get("content_hash"),
        "models_lib_sha": env.get("models_lib_sha256"),
    }


def main(argv):
    d = argv[1]
    lat = load(os.path.join(d, "latch_regen_mc.report.json"))
    ctl = load(os.path.join(d, "ctle_tran_mc.report.json"))
    ms_l, ms_c = meas(lat), meas(ctl)
    mc = lat["environment"]["monte_carlo"]
    summary = {"provenance": {"latch_regen_mc": provenance(lat), "ctle_tran_mc": provenance(ctl)},
               "monte_carlo": {k: v for k, v in mc.items() if k != "family_mismatch"},
               "units": {n: {k: r[k] for k in ("status", "corner_count", "passed", "failed", "errored")}
                         for n, r in (("latch_regen_mc", lat), ("ctle_tran_mc", ctl))},
               "latch": {}, "ctle": {}}
    L = ["# RX R3 collector-ceiling margins under per-resistor mismatch", "",
         "Simulated, never measured. Two `klt sim` Monte Carlo campaigns re-run the `latch_regen` and "
         "`ctle_tran` benches with every resistor of `ctle`, `latch_cml` and `clk_buf_quad` the drawn PDK "
         "`rsil`/`rppd` device (`r3_cmc` OSDI) under the `cornerRES.lib` `res_<idx>_mismatch` section ganged "
         "to the HBT / CAP / DIO index. Each instance draws its own local mismatch "
         "(`smm_rsh` 1.2 % for `rsil`, 1.5 % for `rppd`; `smm_w` = `smm_l` = 0.01 um; Pelgrom-scaled by "
         "1/sqrt(L*W)), independent per device. The models also carry the sheet corner and the temperature "
         "coefficient the ideal `res` lines of the 27-corner study had none of. HBT, CAP and DIO sections "
         "stay plain: HBT mismatch is **not** in this campaign. [Design decision](../../../../spec/decisions/DR-018-rx-collector-ceiling-at-plus-10pct-supply.md)", "",
         "## Verdict", ""]
    # ---- driven CTLE: every verdict below is derived from the samples
    ccorners = [x["corner_id"] for x in ms_c["ctle_hi_c7_xdh7_q1_vc_max"]["monte_carlo"]["by_corner"]]
    cwin = [(w, m["name"], cid)
            for m in ctl["measurements"] if m["name"].endswith("_vc_max")
            for i, cid in enumerate(ccorners)
            if (w := window(m["monte_carlo"]["by_corner"][i])) is not None]
    chi, cdev, ccid = max(cwin) if cwin else (None, None, None)
    c_over_by_corner, cworst = over_limit(ctl, "", "_vc_max", VC_MAX)
    c_over = sum(c_over_by_corner.values())          # samples with at least one collector over
    c_valid = sum(1 for c in ctl["corners"] if c["status"] != "error")
    c_empty = [cid for i, cid in enumerate(ccorners)
               if all(window(m["monte_carlo"]["by_corner"][i]) is None
                      for m in ctl["measurements"] if m["name"].endswith("_vc_max"))]
    # ---- latch and clock buffer
    corners = [b["corner_id"] for b in ms_l["latch_xl_qs1_vc_max"]["monte_carlo"]["by_corner"]]
    lat_over = over_limit(lat, "latch_xl_", "_vc_max", VC_MAX)
    clk_over = over_limit(lat, "clk_xclk_", "_vc_max", VC_MAX)
    errs = errors_by_corner(lat)
    fam = [family_corner(ms_l, FAMILIES["latch"], i) for i in range(len(corners))]
    c1s = [family_corner(ms_l, FAMILIES["clk1"], i) for i in range(len(corners))]
    c2s = [family_corner(ms_l, FAMILIES["clk2"], i) for i in range(len(corners))]
    violating = [cid for i, cid in enumerate(corners)
                 if lat_over[0].get(cid) or (fam[i][0] is not None and fam[i][0] > VC_MAX)]
    lat_uncovered = [cid for i, cid in enumerate(corners) if fam[i][4] == 0]
    pool = [i for i, cid in enumerate(corners) if cid in violating] or [i for i in range(len(corners)) if fam[i][0] is not None]
    bi = max(pool, key=lambda i: fam[i][0] if fam[i][0] is not None else -9) if pool else 0
    bcid, bdev = corners[bi], fam[bi][1] or "latch_xl_qs1_vc_max"
    b = ms_l[bdev]["monte_carlo"]["by_corner"][bi]
    clock_rows = [(w, stage, row)
                  for stage in (1, 2) for name in FAMILIES[f"clk{stage}"]
                  for row in ms_l[name]["monte_carlo"]["by_corner"]
                  if (w := window(row)) is not None]
    clock_hi, clock_stage, clock_row = max(clock_rows, key=lambda item: item[0]) if clock_rows else (None, None, None)
    clk_uncovered = [cid for i, cid in enumerate(corners) if c1s[i][4] == 0 or c2s[i][4] == 0]
    clk_shortfall = []     # the ideal study's binding corners and how many samples converged there
    for stage, cid, rows in ((1, "hbt_wcs/1.320V/-40C", c1s), (2, "hbt_bcs/1.320V/-40C", c2s)):
        if cid in corners:
            clk_shortfall.append((stage, cid, rows[corners.index(cid)][4] // len(FAMILIES[f"clk{stage}"]), mc["n"]))
    regen_misses = regeneration_misses(lat, ms_l)
    summary["coverage"] = {"latch_corners_without_samples": lat_uncovered,
                           "clock_corners_without_samples": clk_uncovered,
                           "latch_violating_corners": violating, "ctle_samples_over_1p32": c_over,
                           "ctle_converged_samples": c_valid}
    if not pool or fam[bi][0] is None:
        L.append("- **Latch: insufficient coverage.** No corner produced a converged sample, so R3 is not "
                 "assessed for the latch.")
    elif violating:
        L.append("- **Latch: R3 is not met on the implemented resistors** at %d corner(s): %s. The binding corner "
                 "is %s: `%s` has mean %.5f V, sigma %s mV, max %.5f V over %d samples; **%d of %d samples exceed "
                 "1.320 V**, and mean + 3 sigma is **%.5f V** (%.2f mV margin to the ceiling).%s" % (
                     len(violating), ", ".join(violating), bcid, bdev, b["mean"], mv(b["stddev"]), b["max"], b["n"],
                     lat_over[0].get(bcid, 0), b["n"], fam[bi][0], (VC_MAX - fam[bi][0]) * 1e3,
                     (" The ideal-resistor study recorded %.5f V here (9.24 mV margin); the mean moved %+.2f mV." %
                      (IDEAL["latch"], (b["mean"] - IDEAL["latch"]) * 1e3)) if bcid == "hbt_bcs/1.320V/125C" else ""))
        rest = [(fam[i][0], cid) for i, cid in enumerate(corners) if cid not in violating and fam[i][0] is not None]
        if rest:
            top = max(rest)
            L.append("- **Latch at the other corners that simulated**: no sample over 1.320 V; the largest "
                     "mean + 3 sigma is %.5f V (%s)." % top)
    else:
        L.append("- **Latch: R3 holds at every corner that simulated.** No sample exceeds 1.320 V; the largest "
                 "mean + 3 sigma is %.5f V (%s, `%s`, %.2f mV margin) and the largest sample %.5f V." % (
                     fam[bi][0], bcid, bdev, (VC_MAX - fam[bi][0]) * 1e3, max(x[2] for x in fam if x[2] is not None)))
    if lat_uncovered:
        L.append("- **Latch coverage is incomplete**: no converged sample at %s, so the margin there is "
                 "unbounded." % ", ".join(lat_uncovered))
    if clock_hi is None:
        L.append("- **Clock buffer: insufficient coverage.** No corner produced a converged sample.")
    else:
        clk_bad = clock_hi > VC_MAX or bool(clk_over[0])
        clk_part = bool(clk_uncovered) or any(errs.get(cid) for cid in corners)
        L.append("- **Clock buffer: %s.** %d of %d samples aborted in ngspice (%s)%s%s Across corners with converged "
                 "samples, the largest mean + 3 sigma is %.5f V (stage %d, %s, %d samples)." % (
                     "R3 is not met" if clk_bad else ("bounded only where samples converged" if clk_part else "R3 holds"),
                     sum(errs.values()), len(corners) * mc["n"], abort_codes(lat) or "no diagnostic code",
                     "; no converged sample at %s." % ", ".join(clk_uncovered) if clk_uncovered else ".",
                     " Converged samples at the ideal study's binding corners: %s%s" % (
                         ", ".join("stage %d %s: %d of %d" % s for s in clk_shortfall),
                         "; these margins are **still unbounded**." if any(s[2] < s[3] for s in clk_shortfall) else ".")
                     if clk_shortfall else "",
                     clock_hi, clock_stage, clock_row["corner_id"], clock_row["n"]))
    if regen_misses:
        groups = [
            "%d at %s (up to %.3f ps)" % (len({row[0] for row in rows}), cid, max(row[2] for row in rows))
            for cid, rows in regen_misses.items()
        ]
        total = len({row[0] for rows in regen_misses.values() for row in rows})
        L.append("- **Latch regeneration missed the 100 ps decision-level limit in %d samples.** %s. "
                 "[Sample timings](#regeneration)" % (total, ", and ".join(groups)))
    if chi is None or c_valid == 0:
        L.append("- **Driven CTLE at +10 %% supply: insufficient coverage.** %d of %d samples converged and none "
                 "gives a 3-sigma window, so R3 is not assessed." % (c_valid, ctl["corner_count"]))
    else:
        c_ok = c_over == 0 and chi <= VC_MAX
        L.append("- **Driven CTLE at +10 %% supply: R3 %s on the resistor axis.** %d of %d converged samples keep "
                 "every collector at or under 1.320 V; the worst is %.5f V (%s), and the largest mean + 3 sigma is "
                 "%.5f V at %s (`%s`, %.2f mV margin to the ceiling). The ideal-resistor study recorded %.5f V "
                 "(5.49 mV margin). %s%s" % (
                     "holds" if c_ok else "is not met", c_valid - c_over, c_valid,
                     cworst[0], cworst[2], chi, ccid, cdev, (VC_MAX - chi) * 1e3, IDEAL["ctle"],
                     "The rail-returned 60 ohm loads are left as they are on this evidence; HBT mismatch is not "
                     "covered, and the margin is %.2f mV." % ((VC_MAX - chi) * 1e3) if c_ok else
                     "The load return needs operator disposition; R3 is not relaxed.",
                     " %d of %d samples aborted and are not counted%s." % (
                         ctl["corner_count"] - c_valid, ctl["corner_count"],
                         "; no converged sample at %s" % ", ".join(c_empty) if c_empty else "")
                     if c_valid < ctl["corner_count"] else ""))
    vce_w = max((m["monte_carlo"]["max"] for r in (lat, ctl) for m in r["measurements"]
                 if m["name"].endswith("_vce_max") and m["monte_carlo"]["max"] is not None), default=None)
    vbe_w = max((m["monte_carlo"]["max"] for r in (lat, ctl) for m in r["measurements"]
                 if m["name"].endswith("_vbe_rev_max") and m["monte_carlo"]["max"] is not None), default=None)
    L += ["- **Vce and reverse Vbe**: %s (tables below)." % (
        "no converged sample" if vce_w is None or vbe_w is None else
        "%s: worst Vce %.5f V (limit %.1f V), worst reverse Vbe %.5f V (limit %.1f V)" % (
            "a limit is exceeded" if vce_w > VCE_MAX or vbe_w > VBE_REV else "no sample exceeds either limit",
            vce_w, VCE_MAX, vbe_w, VBE_REV)), ""]
    L += ["## Provenance", "",
          "| | `latch_regen_mc` | `ctle_tran_mc` |", "|---|---|---|"]
    pl, pc = summary["provenance"]["latch_regen_mc"], summary["provenance"]["ctle_tran_mc"]
    for key, label in (("engine", "ngspice"), ("host", "engine host"), ("backend", "backend"), ("client", "client klt"),
                       ("runner", "runner klt"), ("compat", "runner compatibility"), ("jobs", "fleet jobs"),
                       ("instance", "instance type"), ("units", "completed / total units"),
                       ("osdi_sha", "r3_cmc.osdi sha256 (runner)"), ("netlist_sha", "netlist content hash")):
        L.append("| %s | %s | %s |" % (label, pl.get(key), pc.get(key)))
    L += ["", "Both runs: %d samples per corner, seed %d, `vary: mismatch`, `seed_scope: point`, quantiles %s; "
          "generator `sim/rx/tools/gen_requests.py`; decks and requests `sim/rx/latch_regen_mc.sp` / "
          "`ctle_tran_mc.sp`. Model library hashes and the bench commit are in the per-run provenance of the "
          "raw reports (`r3-mc-summary.json`)."
          % (mc["n"], mc["seed"], mc["quantiles"]), "",
          "`klt`'s `family_mismatch` report classifies the `rsil`/`rppd` X-calls as `other` (`active: null`): "
          "it has no curated entry for the sg13g2 resistor subcircuits. That the resistor mismatch was sampled "
          "is shown by the data: the stress rows have a non-zero per-corner `stddev` (for example %s mV on "
          "`%s` at %s) while the HBT and CAP sections are plain. "
          "[Upstream `family_mismatch` issue](https://github.com/2AMLogic/klayout-tools/issues/9479)"
          % (mv(b["stddev"]), bdev, bcid), "",
          "## Latch and clock buffer: `latch_regen_mc`, 27 corners x %d samples" % mc["n"], "",
          "Status `%s`: %d units, %d pass, %d fail, %d errored. Mean, sigma, mean + 3 sigma and max are over the "
          "valid samples of each corner; a device family's row is its worst device. n/err counts device-rows "
          "over the family's devices." % (lat["status"], lat["corner_count"], lat["passed"], lat["failed"], lat["errored"]), "",
          "| Corner | Latch mean (V) | sigma (mV) | mean+3sigma (V) | max (V) | over 1.32 V | Latch n/err | Clock 1 mean+3sigma / max (V) | Clock 2 mean+3sigma / max (V) |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for i, cid in enumerate(corners):
        lb = ms_l["latch_xl_qs1_vc_max"]["monte_carlo"]["by_corner"][i]
        lh, _, lmx, _, ln, ler = family_corner(ms_l, FAMILIES["latch"], i)
        c1 = family_corner(ms_l, FAMILIES["clk1"], i)
        c2 = family_corner(ms_l, FAMILIES["clk2"], i)
        ov = lat_over[0].get(cid, 0)
        summary["latch"][cid] = {"latch": {"mean": lb["mean"], "stddev": lb["stddev"], "mean_plus_3sigma": lh,
                                            "max": lmx, "n": ln, "errored": ler, "over_1p32": ov},
                                 "clk1": {"mean_plus_3sigma": c1[0], "max": c1[2], "n": c1[4], "errored": c1[5]},
                                 "clk2": {"mean_plus_3sigma": c2[0], "max": c2[2], "n": c2[4], "errored": c2[5]},
                                 "input_cm_mean": ms_l["latch_input_cm_v"]["monte_carlo"]["by_corner"][i]["mean"]}
        L.append("| %s | %s | %s | %s | %s | %s | %d/%d | %s / %s | %s / %s |" % (
            cid, f(lb["mean"]), mv(lb["stddev"]), f(lh), f(lmx), ov if lb["mean"] is not None else "n/s", ln, ler,
            "%s (%d/%d)" % (f(c1[0]), c1[4], c1[5]) if c1[0] is not None else "not simulated (%d/%d)" % (c1[4], c1[5]), f(c1[2]) if c1[0] is not None else "n/s",
            "%s (%d/%d)" % (f(c2[0]), c2[4], c2[5]) if c2[0] is not None else "not simulated (%d/%d)" % (c2[4], c2[5]), f(c2[2]) if c2[0] is not None else "n/s"))
    L += ["", "`not simulated (n/err)`: every sample of that corner aborted in ngspice before producing a "
          "measurement (`timestep_too_small`; `singular_matrix` naming an `r3_cmc` `dt` node, for example "
          "`xclk.xrlq1b.dt`), independent of the sample, so it is a property of the physical-resistor deck "
          "at that corner, not of a draw. Aborted samples in this run: %d of %d (%s)." % (
              sum(errs.values()), lat["corner_count"], abort_codes(lat) or "no diagnostic code"), "",
          "### Latch input common mode", "",
          "The latch bench takes its data common mode from a quiescent code-7 CTLE in the same deck, so the "
          "CTLE's physical resistors move it too. At 125 C the `rsil` temperature coefficient (3100 ppm/C) "
          "lowers it against the ideal-resistor study.", "",
          "| Corner | Ideal-resistor CM (V) | Mean (V) | sigma (mV) | min (V) | max (V) |",
          "|---|---:|---:|---:|---:|---:|"]
    for cid, ideal in IDEAL_CM.items():
        bb = ms_l["latch_input_cm_v"]["monte_carlo"]["by_corner"][corners.index(cid)]
        L.append("| %s | %.4f | %.5f | %.2f | %.5f | %.5f |" % (cid, ideal, bb["mean"], bb["stddev"] * 1e3, bb["min"], bb["max"]))
    L += ["", "### Vce and signed reverse Vbe, latch and clock buffer", "",
          "Max over all devices, corners and valid samples of the transient maxima. The limits are 1.4 V and 1.0 V.", "",
          "| Limit | Worst sample (V) | Device | Corner |", "|---|---:|---|---|"]
    for suffix, label in (("_vce_max", "Vce"), ("_vbe_rev_max", "Reverse Vbe (signed)")):
        rows = [m for m in lat["measurements"] if m["name"].endswith(suffix)]
        best = max((m["monte_carlo"]["max"] or -9, m["name"]) for m in rows)
        wc = [c for c in lat["corners"] if any(x["name"] == best[1] and x["value"] == best[0] for x in c["measurements"])]
        L.append("| %s | %.5f | `%s` | %s |" % (label, best[0], best[1], wc[0]["corner_id"] if wc else "?"))
        summary["latch"][label] = {"max": best[0], "device": best[1]}
    L += ["", "### Regeneration", "",
          "Floor level (0.10 V): every valid sample of every corner crosses within 100 ps (largest %.2f ps, "
          "`latch_t_regen_up_lo`). Decision level (0.25 V, `on_unreached: null`): at corners whose ideal-resistor "
          "peak |q| sits at the level, mismatch decides the sample. hbt_bcs/1.200 V/-40 C (ideal peak |q| 0.2549 V) "
          "reaches it on the rise in %d and on the fall in %d of %d samples; hbt_wcs/1.080 V/125 C (ideal 0.241 V) "
          "in %d and %d. The request's aggregate lists those as `errored` samples of the decision-level cards; "
          "they are unreached crossings, the disclosed swing limit of DR-018, now sampled." % (
              ms_l["latch_t_regen_up_lo"]["monte_carlo"]["max"] * 1e12,
              ms_l["latch_t_regen_up"]["monte_carlo"]["by_corner"][corners.index("hbt_bcs/1.200V/-40C")]["n"],
              ms_l["latch_t_regen_dn"]["monte_carlo"]["by_corner"][corners.index("hbt_bcs/1.200V/-40C")]["n"], mc["n"],
              ms_l["latch_t_regen_up"]["monte_carlo"]["by_corner"][corners.index("hbt_wcs/1.080V/125C")]["n"],
              ms_l["latch_t_regen_dn"]["monte_carlo"]["by_corner"][corners.index("hbt_wcs/1.080V/125C")]["n"]), ""]
    if regen_misses:
        L += ["The following simulated crossings exceeded the 100 ps decision-level limit.", "",
              "| Sample | Card | Time (ps) | Margin (ps) |", "|---|---|---:|---:|"]
        for rows in regen_misses.values():
            for sample, name, time, margin in rows:
                L.append("| %s | `%s` | %.3f | %.3f |" % (sample, name, time, margin))
        L.append("")
    c_err_ids = [c["corner_id"] for c in ctl["corners"] if c["status"] == "error"]
    L += ["## Driven CTLE at +10 %% supply: `ctle_tran_mc`, the 1.320 V row x %d samples" % mc["n"], "",
          "Status `%s`: %d units, %d pass, %d fail, %d errored%s. The binding copy in each row is the "
          "device with the largest mean + 3 sigma."
          % (ctl["status"], ctl["corner_count"], ctl["passed"], ctl["failed"], ctl["errored"],
             " (%s%s)" % (", ".join(c_err_ids[:8]) + (" and %d more" % (len(c_err_ids) - 8) if len(c_err_ids) > 8 else ""),
                          "; " + abort_codes(ctl) if abort_codes(ctl) else "") if c_err_ids else ""), "",
          "| Corner | Binding device | Mean (V) | sigma (mV) | mean+3sigma (V) | Margin at 3 sigma (mV) | Max (V) | n/err |",
          "|---|---|---:|---:|---:|---:|---:|---:|"]
    for i, cid in enumerate(ccorners):
        rows = [(name, m["monte_carlo"]["by_corner"][i]) for name, m in ms_c.items() if name.endswith("_vc_max")]
        windows = [(w, name, row) for name, row in rows if (w := window(row)) is not None]
        w, device, bb = max(windows, key=lambda item: item[0]) if windows else (None, None, rows[0][1])
        mx = max((row["max"] for _, row in rows if row["max"] is not None), default=None)
        margin = None if w is None else VC_MAX - w
        summary["ctle"][cid] = {"device": device, "mean": bb["mean"], "stddev": bb["stddev"], "mean_plus_3sigma": w,
                                "max": mx, "n": bb["n"], "errored": bb["errored"]}
        L.append("| %s | %s | %s | %s | %s | %s | %s | %d/%d |" % (
            cid, f"`{device}`" if device else "n/s", f(bb["mean"]), mv(bb["stddev"]), f(w), mv(margin), f(mx),
            bb["n"], bb["errored"]))
    for suffix, label in (("_vce_max", "Vce"), ("_vbe_rev_max", "Reverse Vbe (signed)")):
        best = max(((m["monte_carlo"]["max"] if m["monte_carlo"]["max"] is not None else -9), m["name"])
                   for m in ctl["measurements"] if m["name"].endswith(suffix))
        summary["ctle"][label] = {"max": best[0], "device": best[1]}
        L += ["", "Worst %s over all devices and valid samples: %.5f V (`%s`); limit %s V." % (
            label, best[0], best[1], "1.4" if suffix == "_vce_max" else "1.0")]
    L += ["", "## Limits of this record", "",
          "- HBT, capacitor and diode mismatch are not varied; a resistor-only bound, one axis of the PVT-full "
          "definition. Extracted resistor parasitics and the leaf's `vss` strap impedance are not in the deck.",
          "- Convergence: %s %s" % (
              "The clock-buffer stage margins at the corners without a converged sample (%s) are unbounded." %
              ", ".join(clk_uncovered) if clk_uncovered else "Every corner has converged clock-buffer samples.",
              "The latch has no converged sample at %s, so its margin there is unbounded." % ", ".join(lat_uncovered)
              if lat_uncovered else "Every corner has converged latch samples."),
          "- 100 samples per corner: a 3 sigma window estimated from 100 draws, not a tail probability. The "
          "%d latch samples over 1.320 V across %d corner(s) are sample counts, not a predicted defect rate." % (
              sum(lat_over[0].values()), len(lat_over[0])),
          "- The latch bench keeps every limit of the ideal-resistor study: one latch, ideal clock, CTLE common "
          "mode, 20 fF per clock output, unloaded latch outputs. R3 is unchanged and not relaxed.",
          "- The driven CTLE margin at 3 sigma (%s mV) is on the resistor axis alone; with HBT mismatch unbuilt, "
          "this is not a closure of R3 for the stage." % (mv(VC_MAX - chi) if chi is not None else "n/s"), "",
          "## Reproduction", "",
          "```sh", "source scripts/env.sh && sim/rx/run_sizing.sh mc", "```", "",
          "`run_sizing.sh mc` writes into this directory both raw `klt` reports (`latch_regen_mc.report.json`, "
          "`ctle_tran_mc.report.json`: every sample's measurements), each client's stderr and `exit-codes.txt`; "
          "`r3-mc-summary.json` is the per-corner statistics rendered above. Report status: latch `%s`, CTLE `%s` "
          "(`status: error` when units errored, which `run_sizing.sh` records as found)." % (lat["status"], ctl["status"]), ""]
    if os.path.exists(os.path.join(d, "campaign-notes.md")):
        L += ["Campaign history of this record (resume, archive, probes): [campaign-notes.md](campaign-notes.md).", ""]
    with open(os.path.join(d, "record.md"), "w") as fh:
        fh.write("\n".join(L))
    with open(os.path.join(d, "r3-mc-summary.json"), "w") as fh:
        json.dump(summary, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
