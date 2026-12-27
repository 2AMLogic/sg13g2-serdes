"""Render record.md and comparison.csv for a sim/tx/records/<id>-mux-w6-pvt/ directory (issue #336).

The 45-corner (5 process pairings x 3 supplies x 3 temperatures) batch runs of
the two archived fixed-drive requests of records/20261203-192946-4dd9cdc-cold-ckswing
at 0.400 Vpp per clock input: `control` (production cell, both second-inverter
NMOS at 8 um) and `w6` (the candidate, both at 6 um). The reports are paired by
corner id. Every settled clock cycle is graded against +33 mV and -33 mV on
v(mp)-v(mn); the worst-polarity margin, the collector voltage (against R3's
1.32 V ceiling), the reverse Vbe, Vce and the loaded-bench supply current are
compared with the control. Reads the reports, decks and requests in the record
directory; writes record.md and comparison.csv beside them. A missing report
is kept and named; reports whose staged deck hash or corner grid disagree
refuse to render. Simulated, not measured; no spec/ row is graded and nothing
in spec/ or design/ changes.
"""
import csv
import json
import pathlib
import sys

tx = pathlib.Path(__file__).resolve().parent
repo = tx.parent.parent
sys.path.insert(0, str(repo / "sim" / "tools"))
import record_common as rc  # noqa: E402

TAGS = ("control", "w6")            # 8 um production cell, 6 um candidate
WIDTH_UM = {"control": 8, "w6": 6}
ARCHIVE = "20261203-192946-4dd9cdc-cold-ckswing"   # the single-corner record these requests came from
COLD = "ss_wcs/1.080V/-40C"         # the DR-015 failing corner
TARGET = 0.033                      # V, +33 mV and -33 mV on v(mp)-v(mn) in each settled cycle
CYCLES = 20
VBE_CARDS = tuple(f"vbe_rev_max_mux_{d}" for d in ("a1", "a2", "b1", "b2"))
VCE_CARDS = tuple(f"vce_max_mux_{d}" for d in ("a1", "a2", "b1", "b2"))
# (label, grade key, limit in V or None, scale to print, unit): the stress and cost rows
QUANTITIES = (
    ("Collector peak, `vc_max_mux_out*`", "vc_max", 1.32, 1000, "mV"),     # R3
    ("Reverse Vbe, worst HBT", "vbe_rev_max", 1.0, 1000, "mV"),
    ("Vce, worst HBT", "vce_max", 1.4, 1000, "mV"),                       # open-base BVCEO
    ("Supply current `idd_avg`", "idd", None, 1e3, "mA"),
    ("Output swing `out_diff_max - out_diff_min`", "out_pp", None, 1000, "mV"),
)
CSV_COLUMNS = ("weak_high", "weak_low", "margin", "out_pp", "out_cm", "vc_max", "vbe_rev_max", "vce_max",
               "vce_lo", "gate_lo", "gate_hi")
sha = rc.sha


def mv(v):
    """Volts -> mV text at the report's 0.01 mV print resolution, or n/a."""
    return "n/a" if v is None else "%.4f" % (v * 1000)


def signed(v, scale):
    return "n/a" if v is None else f"{v * scale:+.4f}"


def corner_key(k):
    return (k["corner_id"], k.get("process"), json.dumps(k.get("supply_v"), sort_keys=True), k.get("temperature_c"))


def grade(k):
    """Per-corner quantities of one klt corner dict; None where a card gave no value."""
    v = {m["name"]: m.get("value") for m in k.get("measurements", [])}
    g = {"corner_id": k["corner_id"], "status": k.get("status"), "process": k.get("process"),
         "vdd": (k.get("supply_v") or {}).get("vdd"), "temperature_c": k.get("temperature_c")}
    highs = [v.get(f"sw400_max_{i:02}") for i in range(CYCLES)]
    lows = [v.get(f"sw400_min_{i:02}") for i in range(CYCLES)]
    if None not in highs and None not in lows:
        g["weak_high"], g["weak_low"] = min(highs), max(lows)
        g["margin"] = min(g["weak_high"], -g["weak_low"]) - TARGET
        g["cycles"] = sum(h >= TARGET and l <= -TARGET for h, l in zip(highs, lows))
    else:
        g.update(weak_high=None, weak_low=None, margin=None, cycles=None)
    for name, cards, fn in (("vc_max", ("vc_max_mux_outp", "vc_max_mux_outn"), max),
                            ("vbe_rev_max", VBE_CARDS, max), ("vce_max", VCE_CARDS, max),
                            ("vce_lo", ("sw400_a_vce_lo", "sw400_b_vce_lo"), min),
                            ("gate_lo", ("sw400_a_gate_lo", "sw400_b_gate_lo"), min),
                            ("gate_hi", ("sw400_a_gate_hi", "sw400_b_gate_hi"), max)):
        vals = [v.get(c) for c in cards]
        g[name] = fn(vals) if None not in vals else None
    g["out_pp"] = None if None in (v.get("out_diff_max"), v.get("out_diff_min")) \
        else v["out_diff_max"] - v["out_diff_min"]
    g["out_cm"] = v.get("out_cm_avg")
    g["idd"] = v.get("idd_avg")
    g["pwr"] = None if g["idd"] is None or g["vdd"] is None else g["idd"] * g["vdd"]
    g["tail_avg"] = None if None in (v.get("sw400_a_tail_avg"), v.get("sw400_b_tail_avg")) \
        else 0.5 * (v["sw400_a_tail_avg"] + v["sw400_b_tail_avg"])
    return g


def worst(rows, key, fn=max):
    """(corner_id, value) where `key` is extreme over the rows that carry a value, else (None, None)."""
    have = [(r["corner_id"], r[key]) for r in rows if r.get(key) is not None]
    return fn(have, key=lambda t: t[1]) if have else (None, None)


def deltas(paired, key):
    """[(corner_id, candidate - control)] over the pairs where both carry `key`."""
    return [(w["corner_id"], w[key] - c[key]) for c, w in paired if c.get(key) is not None and w.get(key) is not None]


def count_over(rows, key, limit):
    return sum(1 for r in rows if r.get(key) is not None and r[key] > limit)


def at(cid, value, scale, unit):
    return "n/a" if cid is None else f"`{cid}` {value * scale:.4f} {unit}"


def passed(r):
    return r["cycles"] == CYCLES


def failing(rows, t):
    return [r for r in rows[t] if r["margin"] is not None and not passed(r)]


def min_margin(rows, t, pred=lambda r: True):
    have = [(r["corner_id"], r["margin"]) for r in rows[t] if r["margin"] is not None and pred(r)]
    return min(have, key=lambda x: x[1]) if have else (None, None)


def proc_min(side, p):
    have = [r["margin"] for r in side if r["process"] == p and r["margin"] is not None]
    return "n/a" if not have else f"{min(have) * 1000:.4f}"


def render(out):
    pdk, tool = rc.load_pins(repo)

    # --- load and check the two reports ---
    reps, missing = rc.load_reports(out, [(t, t) for t in TAGS])
    reps = {t: reps[t] for t in TAGS if t in reps}
    problems = []
    for t, rep in reps.items():
        staged = rep["environment"].get("netlist_sha256")
        if staged != sha(out / (t + ".sp")):
            problems.append(f"{t}: the report's staged deck hash {staged} is not the sha256 of {t}.sp in this record")
        if (rep["environment"].get("remote") or {}).get("runner_compatibility") != "match":
            problems.append(f"{t}: runner_compatibility is not 'match'")
    grid = {t: [corner_key(c) for c in rep["corners"]] for t, rep in reps.items()}
    if len({json.dumps(g) for g in grid.values()}) > 1:
        problems.append("the two reports do not cover the same corners in the same order: "
                        + "; ".join(f"{t} has {len(g)}" for t, g in grid.items()))
    if problems:
        sys.exit("make_record_muxpvt.py: refusing to render a paired comparison: " + "; ".join(problems))

    rows = {t: [grade(c) for c in rep["corners"]] for t, rep in reps.items()}
    paired = list(zip(rows["control"], rows["w6"])) if len(reps) == 2 else []
    errs = {t: sum(1 for r in rows[t] if r["margin"] is None) for t in reps}

    L = [f"# TX mux at 0.400 Vpp per clock input across 45 corners: 8 µm control against 6 µm candidate {out.name}", "",
         rc.SIZING_BANNER + " **Simulated, not measured.** This record pairs the two archived 45-corner batch requests of "
         f"`records/{ARCHIVE}/` (issue #336) at 0.400 Vpp per clock input: `control` is the production "
         "`mux2to1_cml` with both second-inverter NMOS devices at 8 µm; `w6` narrows `XMN2a` and `XMN2b` to 6 µm "
         "and changes nothing else. Where both reports returned they are paired by process, supply and temperature. "
         "No `spec/` row is graded, DR-015 is not edited and nothing in `design/` or `layout/` changes.", ""]

    if reps:
        t0 = next(iter(reps))
        rem = reps[t0]["environment"].get("remote") or {}
        L += ["## Pins and inputs",
              f"- PDK: {pdk['source']} {pdk['release_tag']} (sim/pdk.json), tarball sha256 `{pdk['tarball_sha256']}`",
              f"- requests and decks: the `batch/` members of `records/{ARCHIVE}/inputs-and-reports.zip`, byte for "
              "byte (`python3 -I sim/tx/mux_cold.py <dir> {control,w6} --pvt` at generator commit `4dd9cdc`)",
              *[f"- `{t}.sp` sha256 `{sha(out / (t + '.sp'))}`; `{t}.request.json` sha256 "
                f"`{sha(out / (t + '.request.json'))}`" for t in reps],
              f"- client klt `{reps[t0]['provenance'].get('klt_version')}` (the layout/toolchain.json pin), fleet "
              f"runner klt `{rem.get('runner_klt_version')}` (`runner_compatibility` `{rem.get('runner_compatibility')}`), "
              f"image `{rem.get('ami_id')}`",
              "- ideal complementary 5 GHz clock about 0.6 V with 20 ps transitions, 0.400 Vpp per side (the DR-015 "
              "lower bound); data A held 1 / B held 0; production predriver load with 20 fF per predriver output; "
              "`.tran 2p 10n`, settled window 6-10 ns",
              ""]

    L += ["## Run", "- " + "; ".join(rc.exit_codes(out))]
    for t, msg in missing:
        L.append(f"- {t}: NO REPORT: {msg}")
    for t, rep in reps.items():
        rem = rep["environment"].get("remote") or {}
        L.append(f"- {t} ({WIDTH_UM[t]} µm `XMN2a`/`XMN2b`): status **{rep['status']}** ({rep['passed']}/{rep['corner_count']} "
                 f"corners pass, {rep.get('failed', 0)} fail, {rep['errored']} error), backend job `{rem.get('job_id')}` on "
                 f"`{rem.get('instance_type')}` ({rem.get('lifecycle')}, {rem.get('availability_zone')}), "
                 f"{rem.get('elapsed_seconds')} s after launch, state `{rem.get('state')}`")
    L += ["- An `error` corner is one whose fixed +-30 mV `rise_pm30mv_s` / `fall_pm30mv_s` cards never cross because "
          "the output never reaches either threshold; its 40 `sw400_*` cycle cards are `fail`. The cycle grading "
          "below reads the `sw400_*` values, not the corner status."]
    earlier = sorted(out.glob("w6.attempt*.stderr.txt"))
    if earlier:
        why = []
        for p in earlier:
            text = p.read_text()
            if "batch_no_capacity" in text:
                why.append(f"`{p.name}` (`batch_no_capacity`: the fleet's shared vCPU budget was spent through the "
                           "client's capacity wait, so no instance launched)")
            elif "owned by another run" in text:
                why.append(f"`{p.name}` (client-side refusal: klt's `.klt/sim` output directory was owned by the "
                           "concurrent control client; nothing was submitted)")
            else:
                why.append(f"`{p.name}`")
        L.append(f"- The earlier `w6` lines above are kept failed attempts, one per saved stderr file: "
                 + "; ".join(why) + ". None of them simulated anything; "
                 + ("the `w6` report read here is the attempt of the last `w6` line." if "w6" in reps
                    else "no `w6` attempt returned a report."))
    L.append("")
    L += rc.bad_corner_lines({t: rep["corners"] for t, rep in reps.items()}, sort_rows=True)

    if not paired:
        L += ["## No paired comparison", "", "Both reports are needed to pair the corners; none is rendered.", ""]
    else:
        n = len(paired)
        ctrl, cand = [c for c, _ in paired], [w for _, w in paired]
        # --- switching ---
        L += ["## Switching against +-33 mV", "",
              f"Each of the {CYCLES} settled 200 ps periods in 6-10 ns must reach both +33 mV and -33 mV on "
              "`v(mp)-v(mn)` (3 mV beyond each existing +-30 mV timing threshold). The margin is the smaller of the "
              "weakest positive peak and the magnitude of the weakest negative peak, minus 33 mV. A corner passes when "
              f"all {CYCLES} cycles pass.", "",
              "| Cell | NMOS width per device (µm) | Corners passing 20/20 | Corners failing | No cycle values | "
              "Worst passing margin (mV) | Smallest margin (mV) |",
              "|---|---:|---:|---:|---:|---:|---:|"]
        for t in TAGS:
            wp, wa = min_margin(rows, t, passed), min_margin(rows, t)
            L.append(f"| {t} | {WIDTH_UM[t]} | {n - len(failing(rows, t)) - errs[t]} of {n} | {len(failing(rows, t))} | "
                     f"{errs[t]} | {'n/a' if wp[0] is None else f'{wp[1] * 1000:.4f} (`{wp[0]}`)'} | "
                     f"{'n/a' if wa[0] is None else f'{wa[1] * 1000:.4f} (`{wa[0]}`)'} |")
        L.append("")
        for t in TAGS:
            for r in failing(rows, t):
                L.append(f"- {t} fails `{r['corner_id']}`: {r['cycles']}/{CYCLES} cycles, weakest high "
                         f"{mv(r['weak_high'])} mV, weakest low {mv(r['weak_low'])} mV, margin {r['margin'] * 1000:.4f} mV, "
                         f"klt status `{r['status']}`.")
        L += ["", "Smallest margin per process pairing (mV; a negative value is a failing corner):", "",
              "| Process | Control (8 µm) | Candidate (6 µm) |", "|---|---:|---:|"]
        for p in dict.fromkeys(c["process"] for c in ctrl):
            L.append(f"| {p} | {proc_min(ctrl, p)} | {proc_min(cand, p)} |")
        L.append("")

        # --- stress and cost against the control ---
        L += ["## Stress and cost against the control", "",
              "Worst value of each quantity over the grid with its corner, how many corners exceed the limit, and the "
              "range of candidate minus control. The current and power are the loaded bench's (bias, mux, predriver, "
              "20 fF per predriver output) averaged over 6-10 ns; the power is that current times the corner's own supply.",
              "",
              "| Quantity | Limit | Control | Candidate | Corners over limit, control / candidate | Candidate minus control |",
              "|---|---|---|---|---:|---|"]
        for label, key, limit, scale, unit in QUANTITIES:
            a, b, ds = worst(ctrl, key), worst(cand, key), deltas(paired, key)
            lo, hi = (min(ds, key=lambda x: x[1]), max(ds, key=lambda x: x[1])) if ds else ((None, None), (None, None))
            L.append(f"| {label} | {'none' if limit is None else f'{limit:g} V'} | {at(*a, scale, unit)} | "
                     f"{at(*b, scale, unit)} | "
                     f"{'n/a' if limit is None else f'{count_over(ctrl, key, limit)} / {count_over(cand, key, limit)}'} | "
                     f"{signed(lo[1], scale)} (`{lo[0]}`) to {signed(hi[1], scale)} (`{hi[0]}`) |")
        dp, di = deltas(paired, "pwr"), deltas(paired, "idd")
        if dp and di:
            L += ["", f"- Additional loaded-bench power of the candidate: mean "
                      f"**{sum(d for _, d in dp) / len(dp) * 1000:.4f} mW**, largest "
                      f"**{max(d for _, d in dp) * 1000:.4f} mW** (`{max(dp, key=lambda x: x[1])[0]}`); additional "
                      f"supply current mean **{sum(d for _, d in di) / len(di) * 1e3:.4f} mA**, largest "
                      f"**{max(d for _, d in di) * 1e3:.4f} mA**.", ""]
        cold = next(((c, w) for c, w in paired if c["corner_id"] == COLD), None)
        if cold:
            c, w = cold
            L += [f"- At `{COLD}`: control {c['cycles']}/{CYCLES} cycles, margin {mv(c['margin'])} mV, "
                  f"{mv(c['out_pp'])} mVpp, {c['idd'] * 1e3:.4f} mA; candidate {w['cycles']}/{CYCLES} cycles, margin "
                  f"{mv(w['margin'])} mV, {mv(w['out_pp'])} mVpp, {w['idd'] * 1e3:.4f} mA "
                  f"({(w['pwr'] - c['pwr']) * 1000:+.4f} mW at {c['vdd']:g} V). Tail gates: control "
                  f"{mv(c['gate_lo'])} to {mv(c['gate_hi'])} mV, candidate {mv(w['gate_lo'])} to {mv(w['gate_hi'])} mV; "
                  f"mean tail current per side control {c['tail_avg'] * 1e6:.4f} uA, candidate "
                  f"{w['tail_avg'] * 1e6:.4f} uA.", ""]
        L += ["### Per-corner comparison", "",
              "Margins and swings in mV; `cyc` is cycles passing of 20; `Vc` is the higher collector peak; `dI` and `dP` "
              "are candidate minus control.", "",
              "| Corner | Control margin | cyc | Candidate margin | cyc | Control mVpp | Candidate mVpp | Control Vc | "
              "Candidate Vc | dI (mA) | dP (mW) |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for c, w in paired:
            L.append(f"| {c['corner_id']} | {mv(c['margin'])} | {c['cycles']} | {mv(w['margin'])} | {w['cycles']} | "
                     f"{mv(c['out_pp'])} | {mv(w['out_pp'])} | {mv(c['vc_max'])} | {mv(w['vc_max'])} | "
                     f"{signed(w['idd'] - c['idd'], 1e3)} | {signed(w['pwr'] - c['pwr'], 1000)} |")
        L.append("")

        # --- cross-check with the archived single-corner runs ---
        swing = tx / "records" / ARCHIVE / "swing.csv"
        if swing.exists() and cold:
            with swing.open() as f:
                arch = {r["run"]: r for r in csv.DictReader(f)}
            parts = []
            for t, r in zip(TAGS, cold):
                a = arch.get(t)
                if a and r["weak_high"] is not None:
                    parts.append(f"{t}: fleet weakest high {r['weak_high'] * 1000:.4f} against archived "
                                 f"{a['weakest_high_mV']} mV, weakest low {r['weak_low'] * 1000:.4f} against archived "
                                 f"{a['weakest_low_mV']} mV ({a['passing_cycles_of_20']}/20 archived)")
            if parts:
                L += ["### Cross-check with the archived single-corner runs", "",
                      f"The archived local runs (`swing.csv` of `records/{ARCHIVE}/`, klt 0.9.0) and this fleet record at "
                      f"`{COLD}`: " + "; ".join(parts) + ".", ""]

        # --- decision basis ---
        cand_fail, ctrl_fail = failing(rows, "w6"), failing(rows, "control")
        over = {key: (count_over(ctrl, key, limit), count_over(cand, key, limit))
                for _, key, limit, _, _ in QUANTITIES if limit is not None}
        wm = min_margin(rows, "w6")
        L += ["## What the comparison supports", ""]
        if errs["w6"]:
            L.append(f"- INCOMPLETE: {errs['w6']} candidate corners carry no cycle values; no verdict is drawn.")
        elif cand_fail:
            L.append(f"- The candidate fails the +-33 mV criterion at {len(cand_fail)} of {n} corners: "
                     + ", ".join(f"`{r['corner_id']}` ({r['margin'] * 1000:.4f} mV)" for r in cand_fail)
                     + ". It does not meet 0.400 Vpp per input across PVT and is not a drop-in replacement.")
        else:
            L.append(f"- The candidate passes the +-33 mV criterion in all {CYCLES} settled cycles at all {n} corners at "
                     f"0.400 Vpp per input; its smallest margin is {wm[1] * 1000:.4f} mV at `{wm[0]}`. The control fails at "
                     f"{len(ctrl_fail)} of {n}: " + ", ".join(f"`{r['corner_id']}` ({r['margin'] * 1000:.4f} mV)" for r in ctrl_fail) + ".")
            L.append(f"- Stress: {over['vc_max'][1]} candidate corners exceed the 1.32 V collector ceiling (control "
                     f"{over['vc_max'][0]}), {over['vbe_rev_max'][1]} exceed the 1.0 V reverse-Vbe limit (control "
                     f"{over['vbe_rev_max'][0]}), {over['vce_max'][1]} exceed the 1.4 V Vce limit (control {over['vce_max'][0]}).")
            if dp:
                less = [f"`{w['corner_id']}`" for c, w in paired if w["out_pp"] < c["out_pp"]]
                cost = (f"- Cost: {sum(d for _, d in dp) / len(dp) * 1000:.4f} mW mean and "
                        f"{max(d for _, d in dp) * 1000:.4f} mW largest additional loaded-bench power; output swing is ")
                L.append(cost + ("never below the control's." if not less else
                                 "below the control's at " + ", ".join(less) + "."))
            if any(c for _, c in over.values()):
                L.append("- Verdict: the switching target is met, but a stress limit is exceeded at the corners named "
                         "above. The comparison does not support adoption as it stands; that stress is design work.")
            else:
                L.append("- Verdict: on this schematic evidence the 6 µm cell meets the 0.400 Vpp per-input bound at all "
                         f"{n} corners with no collector, reverse-Vbe or Vce limit exceeded, at the power cost above. The "
                         "comparison supports adoption. Adoption still needs the xschem cell, both exported netlists and "
                         "the TX layout regenerated and re-verified (extracted widths, DRC, LVS), the errata that DR-016 "
                         "owes every record pinning the production netlists, and a separately ratified DR-015 update. "
                         "None of that is in this record.")
        L.append("")
        with (out / "comparison.csv").open("w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["corner", "cell", "nmos_width_um", "weakest_high_mV", "weakest_low_mV", "margin_mV",
                        "cycles_passing_of_20", "klt_status", "out_mVpp", "out_cm_mV", "vc_max_mV", "vbe_rev_max_mV",
                        "vce_max_mV", "vce_lo_mV", "gate_lo_mV", "gate_hi_mV", "tail_avg_uA", "idd_mA", "pwr_mW"])
            for c, ww in paired:
                for t, r in zip(TAGS, (c, ww)):
                    w.writerow([r["corner_id"], t, WIDTH_UM[t],
                                *("" if r[k] is None else f"{r[k] * 1000:.4f}" for k in CSV_COLUMNS[:3]),
                                "" if r["cycles"] is None else r["cycles"], r["status"],
                                *("" if r[k] is None else f"{r[k] * 1000:.4f}" for k in CSV_COLUMNS[3:]),
                                "" if r["tail_avg"] is None else f"{r['tail_avg'] * 1e6:.4f}",
                                "" if r["idd"] is None else f"{r['idd'] * 1e3:.4f}",
                                "" if r["pwr"] is None else f"{r['pwr'] * 1000:.4f}"])

    L += ["## Caveats", "",
          "- Simulated, not measured. One transient per corner on the batch fleet; the input drive is ideal and the "
          "load is the production predriver with 20 fF per output, not the extracted top level.",
          "- The +-33 mV criterion is the bench's stated alternating-output test (3 mV beyond the +-30 mV timing "
          "thresholds), not a ratified spec row. DR-015's bound is a lower bound on the clock; its 'not switched' note "
          "at the slow corner is removed only by a ratified PR.",
          "- The candidate exists only in this bench deck. Schematic, netlists and layout still specify 8 µm; extracted "
          "parasitics, mismatch Monte Carlo and the loaded-pad R4 verification are not covered here.",
          "- Values are ngspice's print (0.01 mV in V) with no rounding added.", ""]

    (out / "record.md").write_text("\n".join(L))
    print(f"make_record_muxpvt.py: wrote {out / 'record.md'}" + (f" and {out / 'comparison.csv'}" if paired else ""))


if __name__ == "__main__":
    render(pathlib.Path(sys.argv[1]))
