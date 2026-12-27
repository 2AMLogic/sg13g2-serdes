"""Render record.md for a sim/tx/records/<id>-mux-vc-bound/ directory (issue #272).

Numerical bound on the tx_mos_mux2to1_cml collector peak at the worst corner of
records/20261123-211956-ee22e3c-vce (ss_wcs/1.320V/-40C, vc_max_mux_outn
1.31848 V against R3's 1.32 V ceiling): the same deck and clock swing, one
tx_mosvc_* request per .tran tmax, the reltol/abstol/vntol ladder as
corners.options units, and the two R3 collector cards re-measured in earlier
and later windows. Reads the bound reports, the requests and the bounded
record's own report; writes record.md beside the reports. Erroring and missing
units are kept and listed. Simulated, not measured; no spec/ row is graded.
"""
import argparse
import json
import pathlib
import sys

parser = argparse.ArgumentParser(description=__doc__)
mode = parser.add_mutually_exclusive_group(required=True)
mode.add_argument("--check-inputs", action="store_true", help="verify every request's deck before submission")
mode.add_argument("out", type=pathlib.Path, nargs="?", help="directory containing the sweep reports")
cli = parser.parse_args()

tx = pathlib.Path(__file__).resolve().parent
inputs = tx / "vcbound"
repo = tx.parent.parent
sys.path.insert(0, str(repo / "sim" / "tools"))
import record_common as rc  # noqa: E402

BOUND = "20261123-211956-ee22e3c-vce"      # the record this one bounds
DECK = "tx_mos_mux2to1_cml"
CORNER = "ss_wcs/1.320V/-40C"
REQS = ["tx_mosvc_mux2to1_cml_" + p for p in ("base", "tmax2p", "rt", "tmax0p5", "tmax0p1")]
CEIL = 1.32                                # R3 collector ceiling, V
OUTP, OUTN = "vc_max_mux_outp", "vc_max_mux_outn"
# window tag -> (from, to) ns; the R3 window of the bounded record is p2 + p3
WINDOWS = [("s1", 0, 2), ("s2", 2, 4), ("p1", 4, 6), ("p2", 6, 8), ("p3", 8, 10), ("all", 0, 10)]
# "well under the margin" (issue #272) is read here as: spread over all settings
# at most this fraction of the margin, and no setting at or above the ceiling.
WELL_UNDER = 3

deck = inputs / (DECK + ".sp")
deck_hash = rc.sha(deck)


def verify_report_deck(report, source):
    staged = (report.get("environment") or {}).get("netlist_sha256")
    if staged != deck_hash:
        sys.exit(f"{source}: staged deck SHA-256 {staged!r} differs from vcbound/{deck.name} ({deck_hash})")


def mv(v):
    """Volts from a report -> mV text at the report's own 0.01 mV print resolution."""
    return "n/a" if v is None else "%.2f" % (v * 1000)


def spread_mv(vs):
    vs = [v for v in vs if v is not None]
    return None if len(vs) < 2 else (max(vs) - min(vs)) * 1000


def banner(env):
    lines = ((env.get("engine_build") or {}).get("version_banner") or "").splitlines()
    return next((ln.strip("* ") for ln in lines if "ngspice-" in ln), "?")


# --- the bounded record: its own values at this corner, from its own report ---
baseline = tx / "records" / BOUND / (DECK + ".report.json")
brep = json.loads(baseline.read_text())
verify_report_deck(brep, baseline)
requests = {}
for req in REQS:
    path = inputs / (req + ".request.json")
    request = json.loads(path.read_text())
    if request.get("netlist") != deck.name:
        sys.exit(f"{path}: expected netlist {deck.name!r}, got {request.get('netlist')!r}")
    requests[req] = request
if cli.check_inputs:
    sys.exit(0)

out = cli.out
pdk, tool = rc.load_pins(repo)
bcorner = next(c for c in brep["corners"] if c["corner_id"] == CORNER)
b_outp, b_outn = rc.val(bcorner, OUTP), rc.val(bcorner, OUTN)
margin_mv = (CEIL - max(b_outp, b_outn)) * 1000
b_env = brep["environment"]
b_rem = b_env.get("remote") or {}

# --- the bound reports: one unit per (request, corner) ---
units, missing, by_req = [], [], {}
for req in REQS:
    rep, msg = rc.report_or_error(out, req)
    if rep is None:
        missing.append((req, msg))
        continue
    verify_report_deck(rep, req)
    args = requests[req]["analysis"]["args"]
    by_req[req] = []
    for i, k in enumerate(rep["corners"]):
        u = {"req": req, "tag": req.rsplit("_", 1)[1], "corner": k, "args": args, "rep": rep,
             "unit": ("single" if "/options:" not in k["corner_id"] else "rung %d" % i)}
        units.append(u)
        by_req[req].append(k)


def unit_ok(u):
    return u["corner"].get("status") in ("pass", "ok") and None not in (
        rc.val(u["corner"], OUTP), rc.val(u["corner"], OUTN))


ok = [u for u in units if unit_ok(u)]

L = [f"# mux2to1_cml collector-peak numerical bound record {out.name}", "",
     rc.SIZING_BANNER + " **Simulated, not measured.** This record bounds the numerical "
     "uncertainty of the worst mux collector peak in `records/" + BOUND + "/` (issue #272): "
     "the same deck, models and assumed clock at that record's worst corner, re-run with "
     "tighter solver tolerances, finer time steps and later measurement windows. No `spec/` "
     "row is graded and nothing in `spec/` or `design/` changes.", "",
     *rc.pins_header(pdk, tool),
     f"- bounds record `records/{BOUND}/` (read from its `{DECK}.report.json`, corner "
     f"`{CORNER}`); its staged `environment.netlist_sha256` `{b_env.get('netlist_sha256')}`",
     f"- frozen 8 µm deck `vcbound/{deck.name}` sha256 `{deck_hash}`",
     *[f"- `vcbound/{r}.request.json` sha256 `{rc.sha(inputs / (r + '.request.json'))}`" for r in REQS],
     "- ideal 5 GHz clock at the assumed 0.4 V per side (0.8 V differential), an assumption, "
     "not a spec value (DR-015, `Status: proposed`, from the issue #98 sweep, unratified "
     "under #2 / #44); data A held 1 / B held 0. Clock swing unchanged here by design.",
     ""]
if units:
    e = units[0]["rep"]["environment"]
    bk = (e.get("backend") or {}).get("resolved", "?")
    bbk = (b_env.get("backend") or {}).get("resolved", "?")
    L += [f"- engine: this record's units ran on backend `{bk}` with `{banner(e)}`, binary "
          f"sha256 `{(e.get('engine_build') or {}).get('binary_sha256')}`; the bounded record "
          f"ran on backend `{bbk}` with `{banner(b_env)}`, binary sha256 "
          f"`{(b_env.get('engine_build') or {}).get('binary_sha256')}`", ""]
L += ["## Run", "- " + "; ".join(rc.exit_codes(out))]
for req, msg in missing:
    L.append(f"- {req}: NO REPORT: {msg}")
for req in by_req:
    rep = next(u["rep"] for u in units if u["req"] == req)
    rem = rep["environment"].get("remote") or {}
    L.append(f"- {req}: status **{rep['status']}** ({rep['passed']}/{rep['corner_count']} units pass, "
             f"{rep.get('failed', 0)} fail, {rep['errored']} error), `.tran "
             f"{next(u['args'] for u in units if u['req'] == req)}`, backend job `{rem.get('job_id')}`")
L.append(f"- bounded record's job `{b_rem.get('job_id')}` (runner "
         f"{b_rem.get('runner_klt_version', '?')}); this record's runner "
         f"{(units[0]['rep']['environment'].get('remote') or {}).get('runner_klt_version', '?') if units else '?'}")
L.append("")
L += rc.bad_corner_lines(by_req, sort_rows=True)

L += ["## What is bounded", "",
      f"`{BOUND}` records `{OUTP}` = **{mv(b_outp)} mV** and `{OUTN}` = **{mv(b_outn)} mV** at "
      f"`{CORNER}` over 6-10 ns (`.tran 2p 1e-08`, ngspice defaults), against R3's "
      f"{CEIL:g} V ceiling: a margin of **{margin_mv:.2f} mV** (1.5 mV as filed). The question "
      "is whether a transient peak read from one ngspice run is repeatable to well under that "
      "margin. The units below change one thing at a time around that point: the two-token "
      "`.tran` card against the four-token form (`tmax2p`), the maximum internal step "
      "(`tmax0p5`, `tmax0p1`), and the tolerance ladder (`reltol` / `abstol` / `vntol`, "
      "rung 0 being the ngspice default set written out explicitly).", "",
      "## Settings and peaks, R3 window 6-10 ns (mV)", "",
      "| request | unit | `.tran` | solver options | outp | outn | margin to 1.32 V | status |",
      "|---|---|---|---|---|---|---|---|",
      f"| (bounded record) | fleet run | `2p 1e-08` | defaults | {mv(b_outp)} | {mv(b_outn)} | "
      f"{margin_mv:.2f} | {bcorner.get('status')} |"]
for u in units:
    k, opts = u["corner"], u["corner"].get("options")
    otxt = "defaults (no `.options` card)" if not opts else " ".join(
        f"{n}=%g" % opts[n] for n in ("reltol", "abstol", "vntol") if n in opts)
    vp, vn = rc.val(k, OUTP), rc.val(k, OUTN)
    m = None if vp is None or vn is None else (CEIL - max(vp, vn)) * 1000
    L.append(f"| {u['tag']} | {u['unit']} | `{u['args']}` | {otxt} | {mv(vp)} | {mv(vn)} | "
             f"{'n/a' if m is None else '%.2f' % m} | {k.get('status')} |")
L.append("")

# --- the spread ---
sp_p = spread_mv([rc.val(u["corner"], OUTP) for u in ok])
sp_n = spread_mv([rc.val(u["corner"], OUTN) for u in ok])
head = max((v for v in (sp_p, sp_n) if v is not None), default=None)
allv = [(rc.val(u["corner"], n), u, n) for u in ok for n in (OUTP, OUTN)]
worst_v, worst_u, worst_n = max(allv, key=lambda t: t[0]) if allv else (None, None, None)
incomplete = bool(missing) or len(ok) != len(units)
L += ["## Spread over the settings (R3 window 6-10 ns)", ""]
if head is None:
    L.append("- fewer than two units produced a value; no spread can be stated.")
else:
    L += [f"- `{OUTP}`: {mv(min(rc.val(u['corner'], OUTP) for u in ok))} to "
          f"{mv(max(rc.val(u['corner'], OUTP) for u in ok))} mV, spread **{sp_p:.2f} mV**",
          f"- `{OUTN}`: {mv(min(rc.val(u['corner'], OUTN) for u in ok))} to "
          f"{mv(max(rc.val(u['corner'], OUTN) for u in ok))} mV, spread **{sp_n:.2f} mV**",
          f"- **Spread of `vc_max_mux_out*` across the settings: {head:.2f} mV**, "
          f"{head / margin_mv:.3f} of the {margin_mv:.2f} mV margin.",
          f"- Highest peak in any setting: {mv(worst_v)} mV (`{worst_n}`, `{worst_u['tag']}` "
          f"{worst_u['unit']}), {mv(CEIL - worst_v)} mV under the ceiling."]
base = next((u for u in ok if u["tag"] == "base"), None)
if base is not None:
    d = max(abs(rc.val(base["corner"], n) - b) for n, b in ((OUTP, b_outp), (OUTN, b_outn)))
    L.append(f"- Reproduction: the `base` unit of this record differs from the bounded record's "
             f"corner by at most **{d * 1000:.2f} mV**.")


def knob(tag_names, unit_names):
    """Larger per-node spread (mV) over the units of `tag_names` whose unit is in `unit_names`."""
    grp = [u for u in ok if u["tag"] in tag_names and u["unit"] in unit_names]
    return max((v for v in (spread_mv([rc.val(u["corner"], n) for u in grp]) for n in (OUTP, OUTN))
                if v is not None), default=None)


for name, s in (("Tolerance alone (`rt`, rungs 0-2)", knob(("rt",), ("rung 0", "rung 1", "rung 2"))),
                ("Step alone at the default tolerance (`base`, `tmax2p`, `tmax0p5`, `tmax0p1` rung 0)",
                 knob(("base", "tmax2p", "tmax0p5", "tmax0p1"), ("single", "rung 0")))):
    if s is not None:
        L.append(f"- {name}: spread {s:.2f} mV.")
L.append("")
bad = [f"{m[0]} (NO REPORT)" for m in missing] + [
    f"{u['tag']} {u['unit']} ({u['corner'].get('status')})" for u in units if u not in ok]
if incomplete:
    concl = ("INCOMPLETE: " + ", ".join(bad) + " produced no value; the numbers above cover "
             "the remaining units only and do not close the question.")
elif head is None:
    concl = "INCOMPLETE: no spread could be stated."
elif head * WELL_UNDER <= margin_mv and worst_v < CEIL:
    concl = (f"repeatable well under the margin. The spread ({head:.2f} mV) is no more than "
             f"1/{WELL_UNDER} of the {margin_mv:.2f} mV margin and every setting stays under "
             "1.32 V: the 1.5 mV margin is real to within this bound. Per issue #272 that "
             "closes the issue with this record; the residual R3 collector-ceiling exposure "
             "to the clock swing (DR-015, `Status: proposed`, unratified under #2 / #44) "
             "is tracked in #249.")
else:
    concl = (f"NOT repeatable well under the margin. The spread ({head:.2f} mV) is comparable "
             f"to the {margin_mv:.2f} mV margin, or a setting reaches the ceiling. Per issue "
             "#272 the number is appended to the issue, which stays open, and the guard-band "
             "question goes to #249.")
L += ["### Conclusion", "", f"- **{concl}**", ""]

# --- per-window maxima ---
L += ["## Per-window maxima (mV)", "",
      "The same two collector nodes over consecutive 2 ns windows and the whole run. "
      "`p2` + `p3` is the R3 window above; `s1`, `s2` and `p1` come before it; `all` includes "
      "the bench's `.ic` start-up. Each value is the largest stored timepoint of its window "
      "(`.meas max` does not interpolate), as ngspice printed it.", "",
      "| request | unit | "
      + " | ".join(f"{t} ({a}-{b} ns) {n[-4:]}" for t, a, b in WINDOWS for n in (OUTP, OUTN)) + " |",
      "|---|---|" + "---|" * (2 * len(WINDOWS))]
for u in units:
    k = u["corner"]
    L.append(f"| {u['tag']} | {u['unit']} | "
             + " | ".join(mv(rc.val(k, f"{n}_{t}")) for t, _, _ in WINDOWS for n in (OUTP, OUTN)) + " |")
L.append("")


def pairs(tag_a, tag_b):
    return [abs(rc.val(u["corner"], f"{n}_{tag_a}") - rc.val(u["corner"], f"{n}_{tag_b}"))
            for u in ok for n in (OUTP, OUTN)
            if rc.val(u["corner"], f"{n}_{tag_a}") is not None
            and rc.val(u["corner"], f"{n}_{tag_b}") is not None]


set_p3, early = pairs("p2", "p3"), pairs("p1", "p3")
r3_p3 = [rc.val(u["corner"], n) - rc.val(u["corner"], f"{n}_p3") for u in ok for n in (OUTP, OUTN)
         if rc.val(u["corner"], f"{n}_p3") is not None]
if set_p3 and early and r3_p3:
    L += [f"- Settled: over every setting, the 6-8 ns and 8-10 ns maxima differ by at most "
          f"**{max(set_p3) * 1000:.2f} mV**, while the 4-6 ns maximum still sits up to "
          f"{max(early) * 1000:.2f} mV above the 8-10 ns one. The bounded record's 6 ns settle "
          f"point therefore leaves the peak within {max(set_p3) * 1000:.2f} mV of its settled "
          f"value, and its 6-10 ns value exceeds the later window (`p3`, from 8 ns) by at most "
          f"{max(r3_p3) * 1000:.2f} mV in any setting.", ""]
aw = [(rc.val(u["corner"], f"{n}_all"), u, n) for u in ok for n in (OUTP, OUTN)
      if rc.val(u["corner"], f"{n}_all") is not None]
if aw:
    av, au, an = max(aw, key=lambda t: t[0])
    per_win = [(rc.val(au["corner"], f"{an}_{t}"), t) for t, _, _ in WINDOWS if t != "all"
               and rc.val(au["corner"], f"{an}_{t}") is not None]
    wv, win = max(per_win, key=lambda t: t[0]) if per_win else (None, None)
    where = (f"window `{win}`" if wv is not None and av - wv < 5e-6
             else "a window not measured separately")
    L += ["## Outside the R3 window: the `.ic` start-up", "",
          f"- Over the whole 10 ns run the highest stored value is {mv(av)} mV (`{an}`, "
          f"`{au['tag']}` {au['unit']}, {where}), "
          + (f"**{(av - CEIL) * 1000:.2f} mV above the 1.32 V ceiling**" if av >= CEIL
             else f"{(CEIL - av) * 1000:.2f} mV under the ceiling")
          + ". It is the bench's start-up from its `.ic` values (vbn forced to 0.9 V, the "
          "squarer mid-nodes to 0.55 V), before the 6 ns settle point, and it is not the "
          "steady-state peak the bounded record grades; its dependence on those `.ic` values "
          "is not characterised here. Kept and reported, not dropped. Whether R3 reads as a "
          "steady-state ceiling or also covers a simulated power-on is the spec owner's "
          "question (#249), not graded here.", ""]

L += ["## Caveats", "",
      "- Simulated, not measured. One corner (`ss_wcs/1.320V/-40C`), the worst of the bounded "
      "grid; the other 44 points are not re-run and keep the bounded record's values.",
      "- The bound is numerical only: timestep and tolerance around one deck. Models, corner "
      "pairing, the 0.4 V per-side clock assumption (DR-015, `Status: proposed`, issue #98) "
      "and the ideal data inputs are those of the bounded record and are not varied here.",
      "- `.meas max` returns the largest stored timepoint of its window, so a printed peak can "
      "sit below the true peak by the sampling error of the step; the `tmax` rungs bound that "
      "error directly, the tolerance rungs the local truncation error that sets the step.",
      "- Values are ngspice's own print (5 decimals in V = 0.01 mV) with no rounding added; a "
      "difference of 0.01 mV is one print unit.",
      "- Every unit ran on the batch fleet so the bound is read against the bounded record on "
      "the same engine build; a local run of the same request is not evidence here.", ""]

(out / "record.md").write_text("\n".join(L))
print(f"make_record_vcbound.py: wrote {out / 'record.md'}")
