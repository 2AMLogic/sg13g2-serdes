"""Render record.md for a sim/tx/records/<id>-mux-r3-fix/ directory (issue #249).

The production mux R3 correction (the `Cvlm` bypass on the load return `vlm`)
against the pre-correction cell, at the seven interior samples of
records/20261204-092628-09ffe70-mux-r3-swing and the three recorded solver
settings (base / medium / fine), both sets run on the batch fleet by
`run_sizing.sh r3fix` as one --batch-set. Reads corrected/ and baseline/ (the
member reports, requests and decks), baseline-netlists/, batch-set.json and the
#339 record's peaks.csv; writes record.md beside them. A missing collector
measurement (a member report, or any of the six collector readings it must carry)
leaves the record INCOMPLETE and names the case and the measurement; a corrected
reading above the ceiling leaves the regression open. The R3 ceiling is inclusive
(issue #249: at or below 1.320 V passes). Either is said so. Simulated, not measured; no spec/ row is graded.
"""
import csv
import json
import pathlib
import sys

out = pathlib.Path(sys.argv[1])
tx = out.parent.parent
repo = tx.parent.parent
sys.path.insert(0, str(repo / "sim" / "tools"))
sys.path.insert(0, str(tx))
import record_common as rc  # noqa: E402
import mux_r3_swing as gen  # noqa: E402

SOURCE = "20261204-092628-09ffe70-mux-r3-swing"   # the record whose samples these are
CEIL = 1.32                                       # R3 collector ceiling, V
OUTP, OUTN = "vc_max_mux_outp", "vc_max_mux_outn"
SETTINGS = list(gen.SETTINGS)                     # base, medium, fine
# the readings a member must carry before any arithmetic or grading: both collectors over
# the full window and over each half-window
REQUIRED = [n + tag for tag in ("", "_p2", "_p3") for n in (OUTP, OUTN)]
pdk, tool = rc.load_pins(repo)
sha = rc.sha


def mv(v):
    """Volts from a report -> mV text at the report's own 0.01 mV print resolution."""
    return "n/a" if v is None else "%.2f" % (v * 1000)


def signed_mv(v):
    return "n/a" if v is None else "%+.2f" % ((CEIL - v) * 1000)


def spread(vs):
    vs = [v for v in vs if v is not None]
    return None if len(vs) < 2 else (max(vs) - min(vs)) * 1000


def read(set_name, process, temp_c, swing, setting):
    """(report, corner) of one member, or (None, None) with the error already on disk."""
    stem = f"{process}_{temp_c}C_{swing}mV_{setting}"
    rep, msg = rc.report_or_error(out / set_name, stem)
    if rep is None:
        return None, None, msg
    return rep, (rep.get("corners") or [None])[0], None


def gaps_of(cell, k, msg):
    """What a member lacks: a report, a corner, a pass/fail status, or any REQUIRED reading."""
    if k is None:
        return [msg or "no corner in the report"]
    out_ = [] if k.get("status") in ("pass", "fail") else [f"corner status {k.get('status')!r}"]
    return out_ + [f"measurement {n} missing" for n in REQUIRED if rc.val(k, n) is None]


env_line = ""
try:
    env = json.loads((out / "batch-set.json").read_text())
    run_lines = [f"- one `--batch-set` of {env['request_count']} one-unit requests, status **{env['status']}**, "
                 f"{env['submitted']} submitted, {env['refused']} refused, max in flight {env['max_in_flight']}"]
    members = env["requests"]
    vers = set()
    for m in members:
        # split_batch_set.py has already copied each member report beside its request
        req = pathlib.Path(m["request"])          # submitted by sim/tx-relative path
        req = req if req.is_absolute() else tx / req
        rep = req.parent / (req.name[: -len(".request.json")] + ".report.json")
        if m.get("report") and rep.exists():
            rem = json.loads(rep.read_text())["environment"].get("remote") or {}
            vers.add((rem.get("client_klt_version", "?"), rem.get("runner_klt_version", "?")))
    vers = sorted(vers)
    jobs = [j for m in members for j in m.get("job_ids", [])]
    run_lines.append("- batch client / fleet runner klt: "
                     + ("; ".join(f"`{c}` / `{r}`" for c, r in vers) or "n/a")
                     + f"; {len(jobs)} fleet jobs (`batch-set.json` carries every id)")
    builds = set()
    for m in members:
        req = pathlib.Path(m["request"])
        req = req if req.is_absolute() else tx / req
        rep = req.parent / (req.name[: -len(".request.json")] + ".report.json")
        if m.get("report") and rep.exists():
            e = json.loads(rep.read_text())["environment"].get("engine_build") or {}
            banner = next((ln.strip("* ") for ln in (e.get("version_banner") or "").splitlines()
                           if "ngspice-" in ln), "?")
            builds.add((banner, e.get("binary_sha256")))
    for banner, binary in sorted(builds):
        run_lines.append(f"- engine: `{banner}`, binary sha256 `{binary}` (every member)")
    refused = [m for m in members if m["status"] == "error" or not m.get("report")]
    for m in refused:
        err = m.get("error") or {}
        run_lines.append(f"- `{m['request']}`: NO REPORT: {err.get('code') or ''} {err.get('message') or ''}".rstrip())
    codes = "; ".join(rc.exit_codes(out))
except (OSError, ValueError, KeyError, IndexError) as exc:
    run_lines = [f"- batch-set envelope unreadable ({exc}); see exit-codes.txt", "; ".join(rc.exit_codes(out))]
    refused = []

L = [f"# mux2to1_cml R3 correction record {out.name}", "",
     rc.SIZING_BANNER + " **Simulated, not measured.** This record verifies the production "
     f"correction of the mux collector overshoot (issue #249, the `Cvlm` bypass on the load return) "
     f"against the pre-correction cell at the seven interior samples of `records/{SOURCE}/` "
     "(issue #339), each at the three recorded solver settings, both cells run on the batch fleet "
     "in one set. No `spec/` row is graded and nothing in `spec/` or `design/` changes here.", "",
     *rc.pins_header(pdk, tool),
     "- submitting client: klt 0.10.0 (`klt_signoff_install` in layout/toolchain.json, run through a "
     "throwaway `uvx` environment as `run_sizing.sh` KLT_SIM_CLIENT). The fleet runner moved to 0.10.0 "
     "and refuses the `klt_install` 0.9.0 client with `batch_runner_version_mismatch`; the pin bump is "
     "a separate change.",
     f"- corrected deck: `design/tx/netlists/mux2to1_cml.spice` sha256 "
     f"`{sha(repo / 'design' / 'tx' / 'netlists' / 'mux2to1_cml.spice')}` inlined by `mux_r3_swing.py` "
     "from the working tree into `corrected/<case>.sp`",
     f"- baseline deck: `baseline-netlists/mux2to1_cml.spice` sha256 "
     f"`{sha(out / 'baseline-netlists' / 'mux2to1_cml.spice')}` (the cell at the pre-correction "
     "commit; `bias` and `predriver` beside it are unchanged), inlined into `baseline/<case>.sp`",
     f"- the sample list and settings come from `sim/tx/mux_r3_swing.py` (`SAMPLES`, `SETTINGS`); "
     f"every request is `mux_r3_swing.py`'s own: the baseline decks and requests are byte-identical "
     f"to the `{SOURCE}` archive at these samples (checked before the run)",
     "- bench: ideal complementary 5 GHz clock about 0.6 V with 20 ps edges, A held 1 / B held 0 "
     "(vdd-referenced CML, 300 mV), the production predriver load with 20 fF per predriver output, "
     "1.320 V, -40 C; the R3 observable is the largest voltage to ground at each mux collector over "
     "6-10 ns (`vc_max_mux_outp`, `vc_max_mux_outn`), also over 6-8 ns (`_p2`) and 8-10 ns (`_p3`)", ""]
L += ["## Run"] + run_lines + [""]

# --- the #339 record's own baseline values, for the reproduction check ---
source_rows = {}
try:
    with (tx / "records" / SOURCE / "peaks.csv").open() as fh:
        for row in csv.DictReader(fh):
            source_rows[(row["process"], int(row["temperature_C"]), int(row["drive_mVpp_per_input"]),
                         row["setting"])] = row
except OSError:
    source_rows = {}

samples = [(p, t, s) for p, t, swings in gen.SAMPLES for s in swings]
units, missing, repro = [], [], []
for p, t, s in samples:
    for setting in SETTINGS:
        b = read("baseline", p, t, s, setting)
        c = read("corrected", p, t, s, setting)
        for cell, m in (("baseline", b), ("corrected", c)):
            g = gaps_of(cell, m[1], m[2])
            if g:
                missing.append(f"{cell}/{p}_{t}C_{s}mV_{setting}: " + ", ".join(g))
        src = source_rows.get((p, t, s, setting))
        if src and not gaps_of("baseline", b[1], b[2]):
            repro.append(max(abs(rc.val(b[1], OUTP) - float(src["outp_V"])),
                             abs(rc.val(b[1], OUTN) - float(src["outn_V"]))) * 1000)
        units.append(dict(p=p, t=t, s=s, setting=setting, b=b, c=c, src=src))


if missing:
    # an incomplete set is not graded and no table is built from it: name what is missing
    L += ["### Conclusion", "",
          "- **INCOMPLETE: %d case(s) lack a report or a required measurement: %s**" % (
              len(missing), "; ".join(missing)), ""]
    (out / "record.md").write_text("\n".join(L))
    print(f"make_record_r3fix.py: wrote {out / 'record.md'} (INCOMPLETE: {len(missing)} case(s))", file=sys.stderr)
    sys.exit(1)


def vals(k):
    return None if k is None else (rc.val(k, OUTP), rc.val(k, OUTN))


def ok(k):
    vp, vn = vals(k)
    return k is not None and k.get("status") in ("pass", "fail") and None not in (vp, vn)


def pair_text(k):
    vp, vn = vals(k)
    return f"{mv(vp)} / {mv(vn)}"


def sp(ks, name):
    """Spread text over the settings, or n/a when fewer than two units carry the card."""
    v = spread([rc.val(k, name) for k in ks])
    return "n/a" if v is None else "%.2f" % v


def half(kc, kb, tag):
    """The corrected cell's outp / outn over one half-window, the baseline's in brackets."""
    return ("/".join(mv(rc.val(kc, n + tag)) for n in (OUTP, OUTN)) + " ["
            + "/".join(mv(rc.val(kb, n + tag)) for n in (OUTP, OUTN)) + "]")




L += ["## Both collectors at the recorded samples (mV, 6-10 ns)", "",
      "Each cell is outp / outn; margin is 1.32 V minus the higher collector of the pair "
      "(signed). The baseline column is the pre-correction cell re-run in the same set.", "",
      "| sample | setting | baseline outp / outn | corrected outp / outn | corrected margin (mV) | baseline status | corrected status |",
      "|---|---|---|---|---:|---|---|"]
for u in units:
    L.append(f"| {u['p']} {u['t']} C {u['s']} mVpp | {u['setting']} | {pair_text(u['b'][1])} | "
             f"{pair_text(u['c'][1])} | "
             f"{signed_mv(max(vals(u['c'][1])) if ok(u['c'][1]) else None)} | "
             f"{u['b'][1].get('status') if u['b'][1] else 'n/a'} | "
             f"{u['c'][1].get('status') if u['c'][1] else 'n/a'} |")
L.append("")

# --- per sample: solver spread, half-windows, worst over the settings ---
L += ["## Per sample: spread over the settings and half-window readings (mV)", "",
      "Spread is the largest minus smallest reading per collector across base, medium and fine. "
      "The half-windows are the corrected cell's 6-8 ns and 8-10 ns maxima (outp / outn); the "
      "baseline's follow in brackets. Headroom is 1.32 V minus the highest corrected reading "
      "on either collector at any setting.", "",
      "| sample | baseline spread p / n | corrected spread p / n | corrected 6-8 ns | corrected 8-10 ns | worst corrected | headroom (mV) |",
      "|---|---|---|---|---|---:|---:|"]
open_samples, worst_all = [], []
for p, t, s in samples:
    us = [u for u in units if (u["p"], u["t"], u["s"]) == (p, t, s)]
    bs = [u["b"][1] for u in us if ok(u["b"][1])]
    cs = [u["c"][1] for u in us if ok(u["c"][1])]
    if any(not ok(u["c"][1]) for u in us):
        open_samples.append(f"{p} {t} C {s} mVpp: a corrected collector measurement is missing "
                            f"or incomplete ({len(cs)}/{len(SETTINGS)} settings complete)")
        continue
    bsp, bsn = sp(bs, OUTP), sp(bs, OUTN)
    csp, csn = sp(cs, OUTP), sp(cs, OUTN)
    allc = [(rc.val(u["c"][1], n), u, n) for u in us for n in (OUTP, OUTN)]
    wv, wu, wn = max(allc, key=lambda x: x[0])
    worst_all.append((wv, wu, wn))
    fine_b = next((u["b"][1] for u in us if u["setting"] == "fine" and ok(u["b"][1])), None)
    fine_c = next(u["c"][1] for u in us if u["setting"] == "fine")
    L.append(f"| {p} {t} C {s} mVpp | {bsp} / {bsn} | {csp} / {csn} | "
             f"{half(fine_c, fine_b, '_p2')} | {half(fine_c, fine_b, '_p3')} | "
             f"{mv(wv)} (`{wn[-4:]}`, {wu['setting']}) | {signed_mv(wv)} |")
L.append("")
if repro:
    L += [f"- Reproduction: the baseline re-run differs from the `{SOURCE}` record's own values at "
          f"these samples by at most **{max(repro):.2f} mV** over {len(repro)} paired readings "
          "(that record ran locally on ngspice 47 / klt 0.9.0; this one on the fleet).", ""]

worst_v, worst_u, worst_n = max(worst_all, key=lambda x: x[0]) if worst_all else (None, None, None)
if open_samples:
    concl = "OPEN: " + "; ".join(open_samples)
elif worst_v > CEIL:
    concl = (f"OPEN: the highest corrected reading is {mv(worst_v)} mV (`{worst_n[-4:]}`, "
             f"{worst_u['p']} {worst_u['t']} C {worst_u['s']} mVpp, {worst_u['setting']}), above the ceiling")
else:
    concl = (f"Both corrected collectors stay at or below 1.32 V at every recorded sample and setting. The "
             f"highest reading is {mv(worst_v)} mV (`{worst_n[-4:]}`, {worst_u['p']} {worst_u['t']} C "
             f"{worst_u['s']} mVpp, {worst_u['setting']} setting), {signed_mv(worst_v)} mV against the "
             f"ceiling, against {signed_mv(max(vals(worst_u['b'][1])))} mV on the baseline at the same sample "
             "and setting.")
L += ["### Conclusion", "", f"- **{concl}**", ""]

L += ["## What was corrected and what it costs", "",
      "At the clock crossover both tail switches are half off, the load current through `RSm` "
      "collapses for about 30 ps, and the load return `vlm` rode from its 1.306 V settled level to "
      "within 2 mV of the rail while the predriver emitter, following the rising common mode, "
      "coupled about 40 uA back through `Cje` into the high collector. `Cvlm` (5 pF, 58 x 58 um "
      "MIM) holds `vlm` at its time-average across that deficit. It changes no DC current and no "
      "load value: the output swing, the tail current and the predriver input common mode are "
      "unchanged (the `-mos` bench of the same change compares switching and swing per corner). "
      "It lowers the settled high collector by the difference between `RSm` times the mean load "
      "current and `RSm` times the settled one, about 6 mV at 0.300 Vpp per input, which is the "
      "bypass's whole cost at this corner.", "",
      "## Caveats", "",
      "- Simulated, not measured. Two process pairings at one supply and temperature, at seven "
      "drives: the samples the issue names. The rest of the 0.100-0.400 Vpp drive range and the "
      "other PVT identities are #338's to verify; a drive below 0.200 Vpp has little tail current "
      "and so little `RSm` drop, and its collector rests near the rail whatever this change does.",
      "- The bypass is an ideal capacitor with the PDK's 55 mOhm plate resistance and no "
      "interconnect: the layout's route from `vlm` to the plate adds resistance and inductance "
      "that this deck does not carry.",
      "- The clock drive is an ideal source centred on 0.6 V, an assumption (DR-015, `Status: "
      "proposed`), not a spec value; clock delivery and the mux drive requirement stay with #338.",
      "- Values are ngspice's own print (0.01 mV); the spread over the settings is the solver "
      "sensitivity at each sample, not a bound between samples.", "",
      "## Replay", "",
      "From the repository root after `scripts/setup-env.sh`; the fleet runner checks the "
      "submitting client's klt version, so name the `klt_signoff_install` pin when `klt_install` "
      "is behind it:", "", "```sh",
      "source scripts/env.sh",
      f"KLT_CLIENT=\"uvx --quiet --from {tool['klt_signoff_install']} klt\"   # the klt_signoff_install client the fleet runner requires, not the klt on PATH",
      "scratch=$(mktemp -d)",
      "python3 -I sim/tx/mux_r3_swing.py \"$scratch\" ss_wcs -40 300 fine",
      "$KLT_CLIENT sim --backend batch --wait-for-capacity 600 --report-out \"$scratch/replay.json\" \\",
      "  \"$scratch/ss_wcs_-40C_300mV_fine.request.json\"",
      "python3 -I sim/tx/mux_r3_swing.py \"$scratch/old\" ss_wcs -40 300 fine --netlists sim/tx/records/"
      + out.name + "/baseline-netlists",
      "$KLT_CLIENT sim --backend batch --wait-for-capacity 600 --report-out \"$scratch/old-replay.json\" \\",
      "  \"$scratch/old/ss_wcs_-40C_300mV_fine.request.json\"",
      "```", "",
      "The corrected replay is expected to exit 0 and the baseline replay 3 (R3 fail). Each row "
      "of the tables names its request by process, temperature, drive and setting.", ""]

(out / "record.md").write_text("\n".join(L))
print(f"make_record_r3fix.py: wrote {out / 'record.md'}")
