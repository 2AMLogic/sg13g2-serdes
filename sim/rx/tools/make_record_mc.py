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
import statistics
import sys

VC_MAX, VCE_MAX, VBE_REV = 1.32, 1.4, 1.0
K = 3.0
DATA_PERIOD = 400e-12  # one data bit; a later crossing belongs to another bit
IDEAL_CTLE_PEAK = 1.31451  # DR-018, "Revised transient stress"
IDEAL_CM = {"hbt_bcs/1.320V/125C": 0.7417, "hbt_typ/1.320V/125C": 0.7861, "hbt_wcs/1.320V/125C": 0.8422}
FAMILIES = {
    "latch": ["latch_xl_qs1_vc_max", "latch_xl_qh1_vc_max", "latch_xl_qs2_vc_max", "latch_xl_qh2_vc_max",
              "latch_xl_qts_vc_max", "latch_xl_qth_vc_max"],
    "clk1": ["clk_xclk_qi1a_vc_max", "clk_xclk_qi1b_vc_max", "clk_xclk_qq1a_vc_max", "clk_xclk_qq1b_vc_max"],
    "clk2": ["clk_xclk_qi2a_vc_max", "clk_xclk_qi2b_vc_max", "clk_xclk_qq2a_vc_max", "clk_xclk_qq2b_vc_max"],
}
REGEN_CARDS = ("latch_t_regen_up", "latch_t_regen_dn")
FLOOR_CARDS = ("latch_t_regen_up_lo", "latch_t_regen_dn_lo")


def load(path):
    with open(path) as f:
        return json.load(f)


def meas(report):
    return {m["name"]: m for m in report["measurements"]}


def window(b):
    """Mean + K sigma of a by_corner row with at least two readings."""
    if b["n"] < 2 or b["mean"] is None or b["stddev"] is None:
        return None
    return b["mean"] + K * b["stddev"]


def family_corner(ms, names, i):
    """Return the highest window and peak with their devices, and totals for n and errored."""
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


def collector_samples(report, names):
    """Count violating samples once per corner and count passes with every card present."""
    over, worst, passed = {}, None, 0
    for sample in report["corners"]:
        if sample["status"] == "error":
            continue
        readings = {m["name"]: m["value"] for m in sample["measurements"]
                    if m["name"] in names and m["value"] is not None}
        for name, value in readings.items():
            if worst is None or value > worst[0]:
                worst = (value, name, sample["corner_id"])
        if any(value > VC_MAX for value in readings.values()):
            cid = sample["corner_id"].rsplit("/", 1)[0]
            over[cid] = over.get(cid, 0) + 1
        elif len(readings) == len(names):
            passed += 1
    return over, worst, passed


def corners_without_windows(measurements, names, corners):
    return [cid for i, cid in enumerate(corners)
            if any(window(measurements[name]["monte_carlo"]["by_corner"][i]) is None for name in names)]


def peak_text(peak):
    if peak is None:
        return "No collector reading was available."
    return "The highest observed collector reading is %.5f V (`%s`, %s)." % peak


def window_coverage(corners):
    if not corners:
        return ""
    return (" No complete 3-sigma window at %s. Each collector needs at least two readings."
            % ", ".join(corners))


def stress_peak(measurements, suffix):
    return max(((m["monte_carlo"]["max"], m["name"]) for m in measurements
                if m["name"].endswith(suffix) and m["monte_carlo"]["max"] is not None),
               default=(None, None))


def errors_by_corner(report):
    out = {}
    for c in report["corners"]:
        if c["status"] == "error":
            cid = c["corner_id"].rsplit("/", 1)[0]
            out[cid] = out.get(cid, 0) + 1
    return out


def bound_regeneration(report):
    """Read a regeneration crossing later than one data period as unreached, in place.

    Reports from the unbounded `.meas` cards can carry a later bit's crossing as a delay.
    Return those readings as (sample, card, time in ps).
    """
    dropped = []
    for sample in report["corners"]:
        for m in sample["measurements"]:
            if (m["name"] in REGEN_CARDS + FLOOR_CARDS and m["value"] is not None
                    and m["value"] > DATA_PERIOD):
                dropped.append((sample["corner_id"], m["name"], m["value"] * 1e12))
                m.update(value=None, margin=None, status="not_reached")
    return dropped


def decision_census(report):
    """Per corner, converged samples with a decision-level crossing missing, and their |q| peak."""
    census = {}
    for sample in report["corners"]:
        if sample["status"] == "error":
            continue
        values = {m["name"]: m["value"] for m in sample["measurements"]}
        row = census.setdefault(sample["corner_id"].rsplit("/", 1)[0],
                                {"n": 0, "up": 0, "dn": 0, "either": 0, "both": 0, "q_max": []})
        up, dn = (values.get(name) is None for name in REGEN_CARDS)
        row["n"] += 1
        row["up"] += up
        row["dn"] += dn
        row["either"] += up or dn
        row["both"] += up and dn
        if values.get("latch_q_max_v") is not None:
            row["q_max"].append(values["latch_q_max_v"])
    return census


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


def floor_regeneration(report, measurements):
    limits = {name: measurements[name]["limits"]["max"] for name in FLOOR_CARDS}
    complete, misses, worst = 0, 0, None
    for sample in report["corners"]:
        if sample["status"] == "error":
            continue
        readings = {m["name"]: m["value"] for m in sample["measurements"]
                    if m["name"] in limits and m["value"] is not None}
        complete += len(readings) == len(FLOOR_CARDS)
        misses += any(value > limits[name] for name, value in readings.items())
        for name, value in readings.items():
            if worst is None or value > worst[0]:
                worst = (value, name, sample["corner_id"])

    line = "Floor level (0.10 V): both crossings were available in %d of %d samples." % (
        complete, report["corner_count"])
    if misses:
        line += " The 100 ps floor-level limit was exceeded in %d samples." % misses
    elif complete:
        line += " Every sample with both crossings met the 100 ps floor-level limit."
    if worst is not None:
        line += " Largest observed delay: %.2f ps (`%s`, %s)." % (worst[0] * 1e12, worst[1], worst[2])
    return line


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
    later_bit = bound_regeneration(lat)
    census = decision_census(lat)
    mc = lat["environment"]["monte_carlo"]
    ctle_mc = ctl["environment"]["monte_carlo"]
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
         "## Verdict", "",
         "The R3 collector cards take the maximum over the whole transient, including start-up. "
         "They have no `from=` or `to=` bound, as in the ideal-resistor study. The 2–3 ns latch "
         "functional window applies to separate cards.", ""]
    note = os.path.join(d, "numerics-note.md")
    if os.path.exists(note):
        with open(note) as fh:
            L += [fh.read().strip(), ""]
    # ---- driven CTLE: every verdict below is derived from the samples
    ccorners = [x["corner_id"] for x in ms_c["ctle_hi_c7_xdh7_q1_vc_max"]["monte_carlo"]["by_corner"]]
    ctle_names = [name for name in ms_c if name.endswith("_vc_max")]
    cwin = [(w, name, cid)
            for name in ctle_names
            for i, cid in enumerate(ccorners)
            if (w := window(ms_c[name]["monte_carlo"]["by_corner"][i])) is not None]
    chi, cdev, ccid = max(cwin) if cwin else (None, None, None)
    c_over_by_corner, cworst, c_passed = collector_samples(ctl, set(ctle_names))
    c_over = sum(c_over_by_corner.values())
    c_valid = sum(c["status"] != "error" for c in ctl["corners"])
    c_no_window = corners_without_windows(ms_c, ctle_names, ccorners)
    # ---- latch and clock buffer
    corners = [b["corner_id"] for b in ms_l["latch_xl_qs1_vc_max"]["monte_carlo"]["by_corner"]]
    latch_names = FAMILIES["latch"]
    clock_names = FAMILIES["clk1"] + FAMILIES["clk2"]
    lat_over, lat_peak, _ = collector_samples(lat, set(latch_names))
    clk_over, clk_peak, _ = collector_samples(lat, set(clock_names))
    errs = errors_by_corner(lat)
    fam = [family_corner(ms_l, latch_names, i) for i in range(len(corners))]
    c1s = [family_corner(ms_l, FAMILIES["clk1"], i) for i in range(len(corners))]
    c2s = [family_corner(ms_l, FAMILIES["clk2"], i) for i in range(len(corners))]
    violating = [cid for i, cid in enumerate(corners)
                 if lat_over.get(cid) or (fam[i][0] is not None and fam[i][0] > VC_MAX)]
    lat_uncovered = [cid for i, cid in enumerate(corners) if fam[i][4] == 0]
    lat_no_window = corners_without_windows(ms_l, latch_names, corners)
    latch_windows = [(row[0], row[1], i) for i, row in enumerate(fam) if row[0] is not None]
    clock_rows = [(w, stage, row)
                  for stage in (1, 2) for name in FAMILIES[f"clk{stage}"]
                  for row in ms_l[name]["monte_carlo"]["by_corner"]
                  if (w := window(row)) is not None]
    clock_hi, clock_stage, clock_row = max(clock_rows, key=lambda item: item[0]) if clock_rows else (None, None, None)
    clk_uncovered = [cid for i, cid in enumerate(corners) if c1s[i][4] == 0 or c2s[i][4] == 0]
    clk_no_window = corners_without_windows(ms_l, clock_names, corners)
    clk_binding_samples = []     # The ideal study's binding corners and the new runs that converged.
    for stage, cid in ((1, "hbt_wcs/1.320V/-40C"), (2, "hbt_bcs/1.320V/-40C")):
        if cid in corners:
            clk_binding_samples.append((stage, cid, mc["n"] - errs.get(cid, 0), mc["n"]))
    regen_misses = regeneration_misses(lat, ms_l)
    summary["coverage"] = {"latch_corners_without_samples": lat_uncovered,
                           "clock_corners_without_samples": clk_uncovered,
                           "latch_violating_corners": violating, "ctle_samples_over_1p32": c_over,
                           "ctle_converged_samples": c_valid}
    if violating:
        latch_verdict = "R3 is not met by the whole-run readings at %s" % ", ".join(violating)
    elif lat_no_window:
        latch_verdict = "R3 coverage is incomplete"
    else:
        latch_verdict = "Whole-run readings and 3-sigma estimates are within R3 at the campaign timestep"
    latch_line = "- **Latch: %s.** " % latch_verdict
    if lat_over:
        latch_line += " ".join("**%d of %d samples exceed 1.320 V** at %s." % (count, mc["n"], cid)
                               for cid, count in lat_over.items()) + " "
    latch_line += peak_text(lat_peak)
    if latch_windows:
        hi, device, i = max(latch_windows)
        row = ms_l[device]["monte_carlo"]["by_corner"][i]
        latch_line += (" The largest mean + 3 sigma is **%.5f V** (%s, `%s`, %d samples, %.2f mV margin)."
                       % (hi, corners[i], device, row["n"], (VC_MAX - hi) * 1e3))
    L.append(latch_line + window_coverage(lat_no_window))
    if lat_uncovered:
        L.append("- **Latch coverage is incomplete**: no converged collector reading at %s." %
                 ", ".join(lat_uncovered))

    if clk_over or (clock_hi is not None and clock_hi > VC_MAX):
        clk_verdict = "R3 is not met"
    elif clk_no_window or errs:
        clk_verdict = "R3 coverage is incomplete"
    else:
        clk_verdict = "Whole-run readings and 3-sigma estimates are within R3 at the campaign timestep"
    clock_line = "- **Clock buffer: %s.** " % clk_verdict
    if clk_over:
        clock_line += "%d samples exceed 1.320 V across %s. " % (sum(clk_over.values()), ", ".join(clk_over))
    clock_line += peak_text(clk_peak)
    if clock_row is not None:
        clock_line += " The largest mean + 3 sigma is %.5f V (stage %d, %s, %d samples)." % (
            clock_hi, clock_stage, clock_row["corner_id"], clock_row["n"])
    clock_line += window_coverage(clk_no_window)
    if clk_binding_samples:
        clock_line += " Converged samples at the ideal study's binding corners (%s)." % (
            ", ".join("stage %d %s: %d of %d" % row for row in clk_binding_samples))
        if any(n < requested or cid in clk_no_window for _, cid, n, requested in clk_binding_samples):
            clock_line += " The binding-corner margins with incomplete coverage are **still unbounded**."
    L.append(clock_line)
    if regen_misses:
        groups = [
            "%d at %s (up to %.3f ps)" % (len({row[0] for row in rows}), cid, max(row[2] for row in rows))
            for cid, rows in regen_misses.items()
        ]
        total = len({row[0] for rows in regen_misses.values() for row in rows})
        L.append("- **Latch regeneration missed the 100 ps decision-level limit in %d samples.** %s. "
                 "[Sample timings](#regeneration)" % (total, ", and ".join(groups)))
    never = sum(row["either"] for row in census.values())
    converged = sum(row["n"] for row in census.values())
    summary["decision_level"] = {
        cid: {**{k: row[k] for k in ("n", "up", "dn", "either", "both")},
              "q_max_median": statistics.median(row["q_max"]) if row["q_max"] else None}
        for cid, row in census.items()}
    L.append("- **Decision level (0.25 V): %d of %d converged samples do not reach it on at least one edge "
             "within one data period**, %d of them on neither edge. [Census](#regeneration)"
             % (never, converged, sum(row["both"] for row in census.values())))
    if c_over or (chi is not None and chi > VC_MAX):
        ctle_verdict = "R3 is not met on the resistor axis"
    elif c_no_window:
        ctle_verdict = "R3 coverage is incomplete on the resistor axis"
    else:
        ctle_verdict = "Whole-run readings and 3-sigma estimates are within R3 at the campaign timestep"
    ctle_line = ("- **Driven CTLE at +10 %% supply: %s.** %d of %d converged samples keep every collector "
                 "at or under 1.320 V." % (ctle_verdict, c_passed, c_valid))
    if c_over:
        ctle_line += " %d samples exceed 1.320 V across %s." % (c_over, ", ".join(c_over_by_corner))
    ctle_line += " " + peak_text(cworst)
    if chi is not None:
        ctle_line += (" The largest mean + 3 sigma is %.5f V (%s, `%s`, %.2f mV margin). "
                      "The ideal-resistor study recorded %.5f V (5.49 mV margin)."
                      % (chi, ccid, cdev, (VC_MAX - chi) * 1e3, IDEAL_CTLE_PEAK))
    if c_valid < ctl["corner_count"]:
        ctle_line += " %d of %d samples aborted." % (ctl["corner_count"] - c_valid, ctl["corner_count"])
    L.append(ctle_line + window_coverage(c_no_window))

    stresses = {}
    for suffix in ("_vce_max", "_vbe_rev_max"):
        stresses[suffix] = [stress_peak(report["measurements"], suffix) for report in (lat, ctl)]
    vce_w, vbe_w = (max((peak for peak, _ in readings if peak is not None), default=None)
                    for readings in stresses.values())
    stress_line = ("- **Vce and reverse Vbe**: highest observed Vce %s (limit %.1f V), highest observed "
                   "reverse Vbe %s (limit %.1f V)." %
                   (f(vce_w, "%.5f V"), VCE_MAX, f(vbe_w, "%.5f V"), VBE_REV))
    if any(peak is not None and peak > limit for peak, limit in ((vce_w, VCE_MAX), (vbe_w, VBE_REV))):
        stress_line += " An observed sample exceeds a limit."
    elif vce_w is not None and vbe_w is not None:
        stress_line += " No observed sample exceeds either limit."
    L += [stress_line,
          "- **Statistical claim: the per-corner 3-sigma window of the converged draws, and nothing beyond it.** "
          "The campaign has no seeded degradation control and supports no tail probability, yield or defect rate.", ""]
    owed = ["%s (%d of %d samples aborted)" % (cid, n, mc["n"]) for cid, n in errs.items() if cid.split("/")[2] == "-40C"]
    if owed:
        L += ["**Partially closed.** The latch and clock-buffer bound is still owed at: %s." % "; ".join(owed), ""]
    L += ["## Provenance", "",
          "| | `latch_regen_mc` | `ctle_tran_mc` |", "|---|---|---|"]
    pl, pc = summary["provenance"]["latch_regen_mc"], summary["provenance"]["ctle_tran_mc"]
    for key, label in (("engine", "ngspice"), ("host", "engine host"), ("backend", "backend"), ("client", "client klt"),
                       ("runner", "runner klt"), ("compat", "runner compatibility"), ("jobs", "fleet jobs"),
                       ("instance", "instance type"), ("units", "completed / total units"),
                       ("osdi_sha", "r3_cmc.osdi sha256 (runner)"), ("netlist_sha", "netlist content hash")):
        L.append("| %s | %s | %s |" % (label, pl.get(key), pc.get(key)))
    for key, label in (("n", "samples per corner"), ("seed", "seed"), ("vary", "variation"),
                       ("seed_scope", "seed scope"), ("quantiles", "quantiles")):
        L.append("| %s | %s | %s |" % (label, mc.get(key), ctle_mc.get(key)))
    L += ["", "The decks and requests for both benches come from `sim/rx/tools/gen_requests.py`. "
          "The raw reports list the staged model input hashes in `environment.staged_model_inputs`.", "",
          "## Latch and clock buffer: `latch_regen_mc`, %d corners x %d samples" % (len(corners), mc["n"]), "",
          "Status `%s`: %d units, %d pass, %d fail, %d errored. Mean, sigma, mean + 3 sigma and max are over the "
          "valid samples of each corner. The latch mean and sigma are for `latch_xl_qs1_vc_max`. "
          "The windows and peaks are the largest across each device family, and n/err counts device readings. "
          "`n/s` marks an unavailable statistic." %
          (lat["status"], lat["corner_count"], lat["passed"], lat["failed"], lat["errored"]), "",
          "| Corner | Latch mean (V) | sigma (mV) | mean+3sigma (V) | max (V) | over 1.32 V | Latch n/err | Clock 1 mean+3sigma / max (V) | Clock 2 mean+3sigma / max (V) |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for i, cid in enumerate(corners):
        lb = ms_l["latch_xl_qs1_vc_max"]["monte_carlo"]["by_corner"][i]
        lh, _, lmx, _, ln, ler = fam[i]
        c1, c2 = c1s[i], c2s[i]
        ov = lat_over.get(cid, 0)
        summary["latch"][cid] = {"latch": {"mean": lb["mean"], "stddev": lb["stddev"], "mean_plus_3sigma": lh,
                                            "max": lmx, "n": ln, "errored": ler, "over_1p32": ov},
                                 "clk1": {"mean_plus_3sigma": c1[0], "max": c1[2], "n": c1[4], "errored": c1[5]},
                                 "clk2": {"mean_plus_3sigma": c2[0], "max": c2[2], "n": c2[4], "errored": c2[5]},
                                 "input_cm_mean": ms_l["latch_input_cm_v"]["monte_carlo"]["by_corner"][i]["mean"]}
        L.append("| %s | %s | %s | %s | %s | %s | %d/%d | %s (%d/%d) / %s | %s (%d/%d) / %s |" % (
            cid, f(lb["mean"]), mv(lb["stddev"]), f(lh), f(lmx), ov if lmx is not None else "n/s", ln, ler,
            f(c1[0]), c1[4], c1[5], f(c1[2]), f(c2[0]), c2[4], c2[5], f(c2[2])))
    L.append("")
    if errs:
        L += ["Aborted samples in this run: %d of %d (%s)." % (
            sum(errs.values()), lat["corner_count"], abort_codes(lat) or "no diagnostic code"), ""]
    L += ["### Latch input common mode", "",
          "The latch bench takes its data common mode from a quiescent code-7 CTLE in the same deck. "
          "The table compares it with the ideal-resistor study.", "",
          "| Corner | Ideal-resistor CM (V) | Mean (V) | sigma (mV) | min (V) | max (V) |",
          "|---|---:|---:|---:|---:|---:|"]
    cm_by_corner = {row["corner_id"]: row for row in ms_l["latch_input_cm_v"]["monte_carlo"]["by_corner"]}
    for cid, ideal in IDEAL_CM.items():
        bb = cm_by_corner.get(cid, {})
        L.append("| %s | %.4f | %s | %s | %s | %s |" % (
            cid, ideal, f(bb.get("mean")), mv(bb.get("stddev")), f(bb.get("min")), f(bb.get("max"))))
    L += ["", "### Vce and signed reverse Vbe, latch and clock buffer", "",
          "Max over all devices, corners and valid samples of the transient maxima. The limits are 1.4 V and 1.0 V.", "",
          "| Limit | Worst sample (V) | Device | Corner |", "|---|---:|---|---|"]
    for suffix, label in (("_vce_max", "Vce"), ("_vbe_rev_max", "Reverse Vbe (signed)")):
        peak, device = stresses[suffix][0]
        sample_id = next((c["corner_id"] for c in lat["corners"] if c["status"] != "error"
                          and any(x["name"] == device and x["value"] == peak for x in c["measurements"])), "n/s")
        L.append("| %s | %s | %s | %s |" % (label, f(peak), f"`{device}`" if device else "n/s", sample_id))
        summary["latch"][label] = {"max": peak, "device": device}
    L += ["", "### Regeneration", "", floor_regeneration(lat, ms_l), "",
          "Decision level (0.25 V, `on_unreached: null`): an unreached crossing has no timing value. "
          "A crossing is counted only within one data period (400 ps)%s" % (
              "; these recorded readings were later than that, are a following bit's crossing, and are "
              "counted as unreached: %s." % ", ".join("%s `%s` %.3f ps" % row for row in later_bit)
              if later_bit else "."), "",
          "Converged samples that do not reach 0.25 V, per corner (rising `up`, falling `dn`). Corners where "
          "every converged sample reaches it on both edges are omitted. `q max` is `latch_q_max_v`.", "",
          "| Corner | Converged | No up | No dn | Either edge | Neither edge | q max median / min / max (V) |",
          "|---|---:|---:|---:|---:|---:|---:|"]
    for cid, row in census.items():
        if row["either"]:
            q = row["q_max"]
            L.append("| %s | %d | %d | %d | %d | %d | %s |" % (
                cid, row["n"], row["up"], row["dn"], row["either"], row["both"],
                "%.4f / %.4f / %.4f" % (statistics.median(q), min(q), max(q)) if q else "n/s"))
    L.append("")
    if regen_misses:
        L += ["The following simulated crossings exceeded the 100 ps decision-level limit.", "",
              "| Sample | Card | Time (ps) | Margin (ps) |", "|---|---|---:|---:|"]
        for rows in regen_misses.values():
            for sample, name, time, margin in rows:
                L.append("| %s | `%s` | %.3f | %.3f |" % (sample, name, time, margin))
        L.append("")
    c_err_ids = [c["corner_id"] for c in ctl["corners"] if c["status"] == "error"]
    L += ["## Driven CTLE at +10 %% supply: `ctle_tran_mc`, the 1.320 V row x %d samples" % ctle_mc["n"], "",
          "Status `%s`: %d units, %d pass, %d fail, %d errored%s. The binding copy in each row is the "
          "device with the largest mean + 3 sigma, or the device with the highest reading if the window is unavailable."
          % (ctl["status"], ctl["corner_count"], ctl["passed"], ctl["failed"], ctl["errored"],
             " (%s%s)" % (", ".join(c_err_ids[:8]) + (" and %d more" % (len(c_err_ids) - 8) if len(c_err_ids) > 8 else ""),
                          "; " + abort_codes(ctl) if abort_codes(ctl) else "") if c_err_ids else ""), "",
          "| Corner | Binding device | Mean (V) | sigma (mV) | mean+3sigma (V) | Margin at 3 sigma (mV) | Max (V) | n/err |",
          "|---|---|---:|---:|---:|---:|---:|---:|"]
    for i, cid in enumerate(ccorners):
        rows = [(name, ms_c[name]["monte_carlo"]["by_corner"][i]) for name in ctle_names]
        windows = [(w, name, row) for name, row in rows if (w := window(row)) is not None]
        peak_rows = [(name, row) for name, row in rows if row["max"] is not None]
        peak_device, peak_row = max(peak_rows, key=lambda item: item[1]["max"]) if peak_rows else (None, rows[0][1])
        w, device, bb = max(windows, key=lambda item: item[0]) if windows else (None, peak_device, peak_row)
        mx = peak_row["max"]
        margin = None if w is None else VC_MAX - w
        summary["ctle"][cid] = {"device": device, "mean": bb["mean"], "stddev": bb["stddev"], "mean_plus_3sigma": w,
                                "max": mx, "n": bb["n"], "errored": bb["errored"]}
        L.append("| %s | %s | %s | %s | %s | %s | %s | %d/%d |" % (
            cid, f"`{device}`" if device else "n/s", f(bb["mean"]), mv(bb["stddev"]), f(w), mv(margin), f(mx),
            bb["n"], bb["errored"]))
    for suffix, label, limit in (("_vce_max", "Vce", VCE_MAX), ("_vbe_rev_max", "Reverse Vbe (signed)", VBE_REV)):
        peak, device = stresses[suffix][1]
        summary["ctle"][label] = {"max": peak, "device": device}
        detail = "%s V (`%s`)" % (f(peak), device) if peak is not None else "n/s"
        L += ["", "Worst %s over all devices and valid samples is %s (limit %.1f V)." % (label, detail, limit)]
    L += ["", "## Limits of this record", "",
          "- HBT, capacitor and diode mismatch are not varied; a resistor-only bound, one axis of the PVT-full "
          "definition. Extracted resistor parasitics and the leaf's `vss` strap impedance are not in the deck.",
          "- Convergence: %s %s" % (
              "The clock-buffer stage margins at the corners without a converged sample (%s) are unbounded." %
              ", ".join(clk_uncovered) if clk_uncovered else "Every corner has converged clock-buffer samples.",
              "The latch has no converged sample at %s, so its margin there is unbounded." % ", ".join(lat_uncovered)
              if lat_uncovered else "Every corner has converged latch samples."),
          "- %d requested samples per latch corner. The 3-sigma windows summarize the available draws. "
          "Estimating a tail probability requires more evidence." % mc["n"],
          "- The latch bench keeps every limit of the ideal-resistor study: one latch, ideal clock, CTLE common "
          "mode, 20 fF per clock output, unloaded latch outputs. R3 is unchanged and not relaxed.",
          "- The driven CTLE windows cover resistor mismatch. HBT mismatch remains outside this campaign.", "",
          "## Reproduction", "",
          "To run a new campaign on the design in your checkout, start at the root and provision it with `scripts/setup-env.sh`.", "",
          "```bash", "source scripts/env.sh && sim/rx/run_sizing.sh mc", "```", "",
          "The netlist check uses the project's klt. For both Monte Carlo submissions, the script runs "
          "`uvx --isolated --from klayout-tools==0.10.0 klt sim` with the same PDK environment.", "",
          "`run_sizing.sh mc` creates a new `sim/rx/records/<id>-mc/` directory for both raw `klt` reports (`latch_regen_mc.report.json`, "
          "`ctle_tran_mc.report.json`: every sample's measurements), each client's stderr and `exit-codes.txt`; "
          "`r3-mc-summary.json` is the per-corner statistics rendered above. Report status: latch `%s`, CTLE `%s` "
          "(`status: error` when units errored, which `run_sizing.sh` records as found)." % (lat["status"], ctl["status"]), ""]
    if os.path.exists(os.path.join(d, "campaign-notes.md")):
        L += ["Campaign history of this record (resume, archive, probes): [campaign-notes.md](campaign-notes.md).", ""]
    erratum = os.path.join(d, "erratum.md")
    if os.path.exists(erratum):
        with open(erratum) as fh:
            L += [fh.read().strip(), ""]
    with open(os.path.join(d, "record.md"), "w") as fh:
        fh.write("\n".join(L))
    with open(os.path.join(d, "r3-mc-summary.json"), "w") as fh:
        json.dump(summary, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
