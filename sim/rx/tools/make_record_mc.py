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
    # driven CTLE: binding device and corner of the largest mean + 3 sigma
    ccorners = [x["corner_id"] for x in ms_c["ctle_hi_c7_xdh7_q1_vc_max"]["monte_carlo"]["by_corner"]]
    crows = [(window(m["monte_carlo"]["by_corner"][i]) or -9, m["name"], cid)
             for m in ctl["measurements"] if m["name"].endswith("_vc_max") for i, cid in enumerate(ccorners)]
    chi, cdev, ccid = max(crows)
    cworst = over_limit(ctl, "", "_vc_max", VC_MAX)[1]
    # ---- latch and clock buffer
    corners = [b["corner_id"] for b in ms_l["latch_xl_qs1_vc_max"]["monte_carlo"]["by_corner"]]
    lat_over = over_limit(lat, "latch_xl_", "_vc_max", VC_MAX)
    errs = errors_by_corner(lat)
    cold_full_supply = [cid for cid in corners if cid.endswith("/1.320V/-40C")]
    clock_hi, clock_stage, clock_row = max(
        ((w, stage, row)
         for stage in (1, 2) for name in FAMILIES[f"clk{stage}"]
         for row in ms_l[name]["monte_carlo"]["by_corner"]
         if (w := window(row)) is not None),
        key=lambda item: item[0],
    )
    regen_misses = regeneration_misses(lat, ms_l)
    bcs_i = corners.index("hbt_bcs/1.320V/125C")
    b = ms_l["latch_xl_qs1_vc_max"]["monte_carlo"]["by_corner"][bcs_i]
    L += ["- **Latch: R3 is not met at its binding corner on the implemented resistors.** At "
          "hbt_bcs/1.320 V/125 C `latch_xl_qs1_vc_max` (the `qn` node) has mean %.5f V, sigma %.2f mV, max "
          "%.5f V over %d samples; **%d of %d samples exceed 1.320 V** (`qs1` and `qh1` share the `qn` node), and mean + 3 sigma is **%.5f V** "
          "(%.2f mV over the ceiling). The ideal-resistor study recorded %.5f V here (9.24 mV margin). The "
          "per-resistor mismatch contributes a sigma of under 1 mV; most of the loss is systematic: the "
          "physical models move the mean by %+.2f mV." %
          (b["mean"], b["stddev"] * 1e3, b["max"], b["n"], lat_over[0].get("hbt_bcs/1.320V/125C", 0), b["n"], window(b), (window(b) - VC_MAX) * 1e3, IDEAL["latch"], (b["mean"] - IDEAL["latch"]) * 1e3),
          "- **Latch at the other 1.320 V corners that simulated**: mean + 3 sigma stays under 1.320 V "
          "(hbt_typ/125 C %.5f V, hbt_wcs/125 C %.5f V; 27 C corners at most %.5f V)." % (
              window(ms_l["latch_xl_qs1_vc_max"]["monte_carlo"]["by_corner"][corners.index("hbt_typ/1.320V/125C")]),
              window(ms_l["latch_xl_qs1_vc_max"]["monte_carlo"]["by_corner"][corners.index("hbt_wcs/1.320V/125C")]),
              max(window(ms_l["latch_xl_qs1_vc_max"]["monte_carlo"]["by_corner"][corners.index(c)])
                  for c in corners if c.endswith("/27C") and "1.320V" in c)),
          "- **Clock buffer: bounded only at 27 C and 125 C.** At 1.320 V / -40 C, ngspice aborted "
          "in %d of %d samples (`timestep_too_small` at start-up, with `singular_matrix` at an `r3_cmc` `dt` node), "
          "including %d of %d at hbt_wcs. The stage 1 and 2 margins at their ideal-study binding corners "
          "(hbt_wcs/-40 C and hbt_bcs/-40 C, respectively) are **still unbounded**. Across corners with "
          "converged samples, the largest mean + 3 sigma is %.5f V (stage %d, %s, %d samples)." % (
              sum(errs.get(cid, 0) for cid in cold_full_supply), len(cold_full_supply) * mc["n"],
              errs.get("hbt_wcs/1.320V/-40C", 0), mc["n"],
              clock_hi, clock_stage, clock_row["corner_id"], clock_row["n"])]
    if regen_misses:
        groups = [
            "%d at %s (up to %.3f ps)" % (len({row[0] for row in rows}), cid, max(row[2] for row in rows))
            for cid, rows in regen_misses.items()
        ]
        total = len({row[0] for rows in regen_misses.values() for row in rows})
        L.append("- **Latch regeneration missed the 100 ps decision-level limit in %d samples.** %s. "
                 "[Sample timings](#regeneration)" % (total, ", and ".join(groups)))
    L += [
          "- **Driven CTLE at +10 %% supply: R3 holds on the resistor axis.** %d of %d samples keep every "
          "collector at or under 1.320 V; the worst is %.5f V (%s), and the largest mean + 3 sigma is %.5f V "
          "at %s (`%s`, %.2f mV margin). The ideal-resistor study recorded %.5f V (5.49 mV margin). The "
          "rail-returned 60 ohm loads are left as they are on this evidence; HBT mismatch is not covered, "
          "and the margin is 3 mV." % (
              sum(1 for c in ctl["corners"] if c["status"] != "error"), ctl["corner_count"],
              cworst[0], cworst[2], chi, ccid, cdev, (VC_MAX - chi) * 1e3, IDEAL["ctle"]),
          "- **Vce and reverse Vbe**: no sample approaches either limit (tables below).", ""]
    L += ["## Provenance", "",
          "| | `latch_regen_mc` | `ctle_tran_mc` |", "|---|---|---|"]
    pl, pc = summary["provenance"]["latch_regen_mc"], summary["provenance"]["ctle_tran_mc"]
    for key, label in (("engine", "ngspice"), ("host", "engine host"), ("backend", "backend"), ("client", "client klt"),
                       ("runner", "runner klt"), ("compat", "runner compatibility"), ("jobs", "fleet jobs"),
                       ("instance", "instance type"), ("units", "completed / total units"),
                       ("osdi_sha", "r3_cmc.osdi sha256 (runner)"), ("netlist_sha", "netlist content hash")):
        L.append("| %s | %s | %s |" % (label, pl.get(key), pc.get(key)))
    L += ["", "Both runs: %d samples per corner, seed %d, `vary: mismatch`, `seed_scope: point`, quantiles %s; "
          "`r3_cmc.osdi` runner-resolved from the fleet image; the staged model libraries include "
          "`resistors_mod_mismatch.lib` (sha256 `f0aa7d90...`). Bench commit `365d48c` (generator "
          "`sim/rx/tools/gen_requests.py`); decks and requests `sim/rx/latch_regen_mc.sp` / `ctle_tran_mc.sp`."
          % (mc["n"], mc["seed"], mc["quantiles"]), "",
          "`klt`'s `family_mismatch` report classifies the `rsil`/`rppd` X-calls as `other` (`active: null`): "
          "it has no curated entry for the sg13g2 resistor subcircuits. That the resistor mismatch was sampled "
          "is shown by the data: every stress row has a non-zero per-corner `stddev` (for example %.2f mV on "
          "`latch_xl_qs1_vc_max` at hbt_bcs/1.320 V/125 C) while the HBT and CAP sections are plain. The "
          "two-sample debug probe on this host (1 corner, `--backend local`) moved `latch_xl_qs1_vc_max` by "
          "6.5 mV between samples under the same sections. "
          "[Upstream `family_mismatch` issue](https://github.com/2AMLogic/klayout-tools/issues/9479)"
          % (b["stddev"] * 1e3), "",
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
          "at that corner, not of a draw. The 1.080 V and 1.200 V rows all simulated and sit under 1.20 V.", "",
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
    L += ["## Driven CTLE at +10 %% supply: `ctle_tran_mc`, the 1.320 V row x %d samples" % mc["n"], "",
          "Status `%s`: %d units, %d pass, %d fail, %d errored (two `timestep_too_small` aborts at 125 C: "
          "hbt_typ/125C/mc12, hbt_bcs/125C/mc72). Where the 3-sigma window is available, the binding copy "
          "is `hi_c7` (800 mVppd, code 7), as in the ideal-resistor study."
          % (ctl["status"], ctl["corner_count"], ctl["passed"], ctl["failed"], ctl["errored"]), "",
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
          "- Incomplete convergence at the -40 C binding corners (above) means the "
          "clock-buffer stage margins stay unbounded and the latch margin at hbt_bcs/-40 C is unbounded.",
          "- 100 samples per corner: a 3 sigma window estimated from 100 draws, not a tail probability. The "
          "three over-limit latch samples are a 3 % count at one corner, not a predicted defect rate.",
          "- The latch bench keeps every limit of the ideal-resistor study: one latch, ideal clock, CTLE common "
          "mode, 20 fF per clock output, unloaded latch outputs. R3 is unchanged and not relaxed.",
          "- The driven CTLE holds by 3 mV at 3 sigma on the resistor axis alone; with HBT mismatch unbuilt, "
          "this is not a closure of R3 for the stage.", "",
          "## Reproduction", "",
          "```sh", "source scripts/env.sh && sim/rx/run_sizing.sh mc", "```", "",
          "Archives: `reports.tar.gz` holds both raw `klt` reports (every sample's measurements) and the latch "
          "run's `batch-complete.json` (its 47 fleet jobs); `r3-mc-summary.json` is the per-corner statistics "
          "rendered above. The latch run's first client was killed at its tool timeout after launching 37 of "
          "47 shards; `klt sim --resume` collected those and launched the other 10, so the report is one "
          "resume (`--resume` is refused a changed fingerprint, the request and decks are the committed ones). "
          "`exit-codes.txt` keeps all three client exits; both final reports are `status: error` because "
          "units errored, which `run_sizing.sh mc` records as found (it runs the two requests in sequence, "
          "so the directory lock that refused the first latch submit here cannot arise).", ""]
    with open(os.path.join(d, "record.md"), "w") as fh:
        fh.write("\n".join(L))
    with open(os.path.join(d, "r3-mc-summary.json"), "w") as fh:
        json.dump(summary, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
