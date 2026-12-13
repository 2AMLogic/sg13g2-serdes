"""Render record.md for a sim/rx/records/<id>-r9-sdd11/ directory from its klt sim report.

Covers the r9_sdd11 request (issue #243, evidence gate G4, spec row R9): the RX
termination + routed pad + code-0 CTLE from a 100 ohm differential port, the
27-point HBT grid crossed with three resistor rows. Reads only that directory,
sim/pdk.json, layout/toolchain.json, the bench constants of
sim/rx/tools/gen_requests.py and the pad_ac report of the earlier R9 impedance
record (the cross-check); writes record.md beside the report. A failed
submission is rendered as one. Every figure is simulated, none is measured.
"""
import json
import pathlib
import sys

out = pathlib.Path(sys.argv[1])
rx = pathlib.Path(__file__).resolve().parents[1]
repo = rx.parent.parent
sys.path.insert(0, str(repo / "sim" / "tools"))
sys.path.insert(0, str(rx / "tools"))
import record_common as rc  # noqa: E402
import gen_requests as gen  # noqa: E402

NAME = "r9_sdd11"
MAX5, MAX75 = "r9_sdd11_max_to_5g_db", "r9_sdd11_max_to_7p5g_db"
ZDIFF = (("1 MHz", "r9_zdiff_1m_ohm"), ("0.1 GHz", "r9_zdiff_0p1g_ohm"), ("5 GHz", "r9_zdiff_5g_ohm"))
# |Zdiff| with escaped pipes: a bare pipe ends a Markdown table cell.
ZCELL = "\\|Zdiff\\| {} (ohm)"
# Measurement tag -> frequency label, for the SDD11 table.
FREQ_LABEL = {"1m": "1 MHz", "0p1g": "0.1 GHz", "1g": "1 GHz", "2p5g": "2.5 GHz", "5g": "5 GHz",
              "7p5g": "7.5 GHz"}
FREQS = tuple(gen.R9_FREQS)
# spec/target-spec.md row R9 (PROPOSED): target, fallback and stretch.
R9_FALLBACK_DB = -8.0
R9_ZMIN, R9_ZMAX = 90.0, 110.0
R9_FALLBACK_ZMIN, R9_FALLBACK_ZMAX = 85.0, 115.0
TYP = "hbt_typ/1.200V/27C"
# The earlier two-point |Zdiff| record of the same network, for the cross-check.
PAD_AC = rx / "records" / "20261211-053744-d08c0c7-r9-extracted-pad" / "pad_ac.report.json"

pdk, tool = rc.load_pins(repo)
val, sha = rc.val, rc.sha
req_path = rx / f"{NAME}.request.json"
req = json.loads(req_path.read_text())
graded_limit = next(m for m in req["measurements"] if m["name"] == MAX5)["limits"]["max"]
rows = req["corners"]["params"][gen.R9_RSCALE]
row_label = {r: "nominal" if r == 1 else "%+d %%" % round(100 * r - 100) for r in rows}
pad_caps = " and ".join(f"Cpad_{leg} {cap} fF" for leg, cap in gen.RX_PAD_CAP_F)


def f(x, fmt="{:.2f}"):
    return "n/a" if x is None else fmt.format(x)


def span(vals, fmt="{:.2f}"):
    """`a .. b` over the values that exist, one value when they coincide, else `n/a`."""
    vals = [v for v in vals if v is not None]
    if not vals:
        return "n/a"
    lo, hi = fmt.format(min(vals)), fmt.format(max(vals))
    return lo if lo == hi else f"{lo} .. {hi}"


def scale(c):
    return (c.get("params") or {}).get(gen.R9_RSCALE)


rep, msg = rc.report_or_error(out, NAME)
codes = [l for l in rc.exit_codes(out) if l.startswith(NAME)]
L = [f"# RX return loss SDD11 record {out.name}", "",
     "**Simulated, not measured.** SDD11 of the RX termination, the routed pad and the code-0 "
     "CTLE input from a 100 ohm differential port, and the differential impedance of the same "
     "network. `spec/target-spec.md` is PROPOSED; R9 is read from it unchanged. Sizing "
     "evidence for evidence gate G4 (issue #243), not a spec result.", "",
     "## Pins and inputs",
     f"- PDK: {pdk['source']} {pdk['release_tag']} (sim/pdk.json), tarball sha256 `{pdk['tarball_sha256']}`",
     f"- Repo pin: klt `{tool['klt_install']}` (layout/toolchain.json)."]
env = (rep or {}).get("environment") or {}
rem = env.get("remote") or {}
fleet = rem.get("fleet") or ([rem] if rem else [])
runner = sorted({e.get("runner_klt_version") for e in fleet if e.get("runner_klt_version")})
client = (rep or {}).get("provenance", {}).get("klt_version")
if rep is not None:
    L.append(f"- klt client `{client}` (report provenance); fleet runner `{'/'.join(runner)}`; "
             f"ngspice {env.get('engine_version') or 'version not recorded'} on the worker."
             + (" The client is not the repo pin: the fleet runner reports a newer klt and refused "
                "the pinned client, so this run submitted from a throwaway install of that version."
                if client and client != tool["klt_install"].split("==")[-1] else ""))
L += [f"- `sim/rx/{NAME}.sp` as run, sha256 {rc.deck_sha(rep, rx / (NAME + '.sp'))}. Request in "
      f"this checkout: `{NAME}.request.json` sha256 `{sha(req_path)}`.",
    "- `.include design/rx/netlists/ctle.spice` sha256 `" + next(
        (e["sha256"] for e in env.get("netlist_closure") or [] if e["path"].endswith("ctle.spice")),
        sha(repo / "design" / "rx" / "netlists" / "ctle.spice") + " (working tree)") + "`; "
    "`rx_term_pad` inlined from `design/rx/netlists/rx_term_pad.spice` sha256 "
    f"`{sha(repo / 'design' / 'rx' / 'netlists' / 'rx_term_pad.spice')}` (working tree).",
    f"- Pad model: {pad_caps} to ground, each pad net's `parasitics.nets[].capacitance_ff` "
    "(quasi-static metal to substrate) of "
    f"`{gen.RX_PAD_EXTRACT}`. The routed cell has no bondpad. The extraction also lists "
    "coupling to VDD and VSS, which the two shunts omit; the clamp diodes are the schematic "
    "PDK models (`diodevdd_2kv`, `diodevss_2kv`).",
    "- Resistors: the four `rx_term_pad` resistors are ideal, 50 ohm and 4 ohm, all scaled by "
    f"`{gen.R9_RSCALE}`: " + ", ".join(f"{row_label[r]} = {r:g}" for r in rows) + ". One row is one "
    "sheet-resistance corner of all four.",
    "- Network per copy: `rx_term_pad` (termination, pad shunts, clamps, 4 ohm series resistors) "
    "into the code-0 CTLE with its 80 fF placeholder loads, on vcm = 0.7917 vdd, as `pad_ac.sp`.",
    "- Port copy: 2 x 50 ohm to ground behind 1 mF coupling capacitors, sources +-0.5 V AC, so "
    "SDD11 = 2 (v(padp) - v(padn)) - 1 on node `s`. Z copy: a 1 A differential AC current, so "
    "the pad differential voltage is |Zdiff| in ohms. AC, 1 MHz to 10 GHz in 1 MHz steps.",
    "- Corner set: 3 HBT/CAP/DIO process legs x 1.08/1.2/1.32 V x -40/27/125 C x "
    f"{len(rows)} resistor rows = {rep['corner_count'] if rep else '?'} corners. Mismatch and "
    "Monte Carlo are not run.",
    f"- Limit declared in the request: `{MAX5}` <= {graded_limit:g} dB, the R9 target. The "
    "fallback and the stretch are read from the same report in the table below.", "",
    "## Run",
    f"- command: `cd sim/rx && klt sim --backend batch --format json --wait-for-capacity 900 "
    f"--report-out records/{out.name}/{NAME}.report.json {NAME}.request.json`",
    f"- {codes[0] if codes else 'no exit code recorded'} (3 = the R9 limit failed at a corner; "
    "4 = every corner errored)"]
if rep is None:
    L += [f"- NO REPORT: {msg}", ""]
    (out / "record.md").write_text("\n".join(L) + "\n")
    print(f"make_record_r9.py: wrote {out / 'record.md'} (no report)")
    sys.exit(0)

L += [f"- status **{rep['status']}** ({rep['passed']}/{rep['corner_count']} corners pass, "
      f"{rep['failed']} fail, {rep['errored']} error)"
      + (f"; backend jobs {', '.join(e['job_id'] for e in fleet if e.get('job_id'))}"
         if fleet else "") + ".", ""]

corners = sorted(rep["corners"], key=lambda k: k["corner_id"])
ran = [c for c in corners if val(c, MAX5) is not None]
if not ran:
    L += ["## No corner ran", "",
          "The report carries no measurement value. The cause klt reported, once per batch job:",
          ""]
    seen = set()
    for c in corners:
        for d in c.get("diagnostics") or []:
            if d.get("message") and d["message"] not in seen:
                seen.add(d["message"])
                L.append(f"- {c['corner_id']}: `{d.get('code')}` {d['message']}")
    L += ["", "Nothing is graded. The bench is unchanged; the rerun is the next record "
          "directory.", ""]
    (out / "record.md").write_text("\n".join(L) + "\n")
    print(f"make_record_r9.py: wrote {out / 'record.md'} (no corner ran)")
    sys.exit(0)


def worst(name, pick):
    """(value, corner) of the corner of `ran` whose `name` value is the pick (min or max)."""
    have = [(val(c, name), c) for c in ran if val(c, name) is not None]
    return pick(have, key=lambda t: t[0]) if have else (None, None)


def at(c):
    return f"{c['corner_id'].split('/params:')[0]}, {row_label[scale(c)]} resistor"


def by_row(name, pick):
    return {r: pick([val(c, name) for c in ran if scale(c) == r], default=None) for r in rows}


tgt, tgt_c = worst(MAX5, max)
str_, str_c = worst(MAX75, max)
over_target = [c for c in ran if val(c, MAX5) > graded_limit]
over_fallback = [c for c in ran if val(c, MAX5) > R9_FALLBACK_DB]
over_stretch = [c for c in ran if val(c, MAX75) is not None and val(c, MAX75) > graded_limit]
ungraded = [c for c in corners if c not in ran]


def verdict(over, limit_label):
    if not over:
        return f"met in simulation at {len(ran)} of {len(ran)} corners"
    return f"NOT met: {len(over)} of {len(ran)} corners over {limit_label}"


nominal = [c for c in ran if scale(c) == 1]
z1 = {r: [val(c, ZDIFF[0][1]) for c in ran if scale(c) == r] for r in rows}
L += ["## Result against R9", "",
      "`max to 5 GHz` is the largest SDD11 from 1 MHz to 5 GHz at a corner; `max to 7.5 GHz` "
      "the same to 7.5 GHz. \"Worst\" is the largest over the corners that ran.", "",
      "| R9 clause | Limit | Worst | Where | Verdict |", "|---|---|---|---|---|",
      f"| Termination return loss, target | SDD11 <= {graded_limit:g} dB to 5 GHz | {f(tgt)} dB | "
      f"{at(tgt_c) if tgt_c else 'n/a'} | {verdict(over_target, f'{graded_limit:g} dB')} |",
      f"| Termination return loss, fallback | SDD11 <= {R9_FALLBACK_DB:g} dB to 5 GHz | {f(tgt)} dB | "
      f"{at(tgt_c) if tgt_c else 'n/a'} | {verdict(over_fallback, f'{R9_FALLBACK_DB:g} dB')} |",
      f"| Termination return loss, stretch | SDD11 <= {graded_limit:g} dB to 7.5 GHz | {f(str_)} dB | "
      f"{at(str_c) if str_c else 'n/a'} | {verdict(over_stretch, f'{graded_limit:g} dB')} |",
      f"| Termination resistance, target | 100 ohm +-10 % at DC | "
      + ", ".join(f"{row_label[r]} {span(z1[r], '{:.3f}')}" for r in rows)
      + " ohm at 1 MHz | all corners | nominal row inside; the +-10 % rows are its edges (below) |",
      f"| Termination resistance, fallback | 100 ohm +-15 % at DC | same | all corners | "
      + ("inside at every corner" if all(R9_FALLBACK_ZMIN <= v <= R9_FALLBACK_ZMAX
                                         for r in rows for v in z1[r] if v is not None)
         else "NOT met") + " |",
      "",
      f"Corners that ran: {len(ran)} of {len(corners)}. "
      + (f"{len(ungraded)} carry no value and are not graded: "
         + ", ".join(c["corner_id"] for c in ungraded) + "." if ungraded else
         "Every corner carries a value.")
      + f" The request declares the target limit only, so its exit code follows that row. "
      f"Margin to the target at the worst corner: {f(graded_limit - tgt) if tgt is not None else 'n/a'} dB.",
      "",
      "The resistance clause is read, not graded. The resistors are ideal and the rows are "
      "defined as 0.9, 1.0 and 1.1 of 50 ohm, so the -10 % and +10 % rows sit on the target's "
      "edges by construction (the hundredths of an ohm away from 90 and 110 are the CTLE input "
      "conductance and the pad shunts). Whether a physical termination stays inside the window "
      "is a tolerance question (evidence gate G1, issue #240); the PDK sheet-resistance corners "
      "are not in this bench.", ""]

L += ["## By resistor row", "",
      "Min .. max over the PVT corners of each row, then the typical corner "
      f"(`{TYP}`).", "",
      "| Resistor row | SDD11 max to 5 GHz (dB) | SDD11 max to 7.5 GHz (dB) | "
      + " | ".join(ZCELL.format(t) for t, _ in ZDIFF) + " | typical: max to 5 GHz (dB) |",
      "|---|---|---|" + "---|" * (len(ZDIFF) + 1)]
for r in rows:
    cs = [c for c in ran if scale(c) == r]
    typ = next((c for c in cs if c["corner_id"].split("/params:")[0] == TYP), None)
    L.append(f"| {row_label[r]} | " + " | ".join(span([val(c, n) for c in cs]) for n in (MAX5, MAX75))
             + " | " + " | ".join(span([val(c, n) for c in cs], "{:.3f}") for _, n in ZDIFF)
             + f" | {f(val(typ, MAX5)) if typ else 'n/a'} |")
L += ["", "## SDD11 by frequency", "",
      "Min .. max over the PVT corners of each row, in dB.", "",
      "| Resistor row | " + " | ".join(FREQ_LABEL[t] for t, _ in FREQS) + " |",
      "|---|" + "---|" * len(FREQS)]
for r in rows:
    cs = [c for c in ran if scale(c) == r]
    L.append(f"| {row_label[r]} | " + " | ".join(span([val(c, f"r9_sdd11_{t}_db") for c in cs])
                                              for t, _ in FREQS) + " |")
L.append("")

old = json.loads(PAD_AC.read_text())["corners"]
old_by = {c["corner_id"]: c for c in old}
L += ["## Why a new deck", "",
      "`pad_ac.sp` is not extended; it is left as recorded. It drives the pad with an ideal "
      "1 V differential source and reports the current at two frequencies, so it has no port "
      "and no reflection coefficient, and giving it one would change a deck that earlier "
      "records pin by hash (`20261123-102613-14d2158`, "
      "`20261211-053744-d08c0c7-r9-extracted-pad`). `r9_sdd11.sp` carries the same network "
      "twice and reads SDD11 and |Zdiff| as node voltages, which a plain `.meas` card can "
      "report and grade. The cross-check below is the tie between the two.", "",
      "## Cross-check with the pad_ac record", "",
      f"`{PAD_AC.parent.name}/record.md` measured the differential impedance magnitude of the "
      "same network as the reciprocal of the reported current under a 1 V differential drive. "
      "Here the nominal resistor row reads it as a voltage under a 1 A drive. Largest absolute "
      "difference over the 27 corners the two records share:", ""]
diffs = {}
for t, n in (("0.1 GHz", ("pad_idiff_0p1g_a", ZDIFF[1][1])), ("5 GHz", ("pad_idiff_5g_a", ZDIFF[2][1]))):
    have = [(abs(val(c, n[1]) - 1 / val(old_by[k], n[0])), k)
            for k, c in ((c["corner_id"].split("/params:")[0], c) for c in nominal)
            if k in old_by and val(c, n[1]) and val(old_by[k], n[0])]
    d, k = max(have) if have else (None, None)
    diffs[t] = (d, k, len(have))
    L.append(f"- {t}: largest {f(d, '{:.4f}')} ohm at `{k}` over {len(have)} corners.")
L += ["", f"The pad_ac record's typical values are {f(1 / val(old_by[TYP], 'pad_idiff_0p1g_a'), '{:.3f}')} ohm at "
      f"0.1 GHz and {f(1 / val(old_by[TYP], 'pad_idiff_5g_a'), '{:.3f}')} ohm at 5 GHz."
      if TYP in old_by else "The pad_ac report has no typical corner.", ""]

L += ["## Per corner", "",
      "| corner | SDD11 max to 5 GHz (dB) | SDD11 max to 7.5 GHz (dB) | "
      + " | ".join(ZCELL.format(t) for t, _ in ZDIFF) + " | status |",
      "|---|---|---|" + "---|" * (len(ZDIFF) + 1)]
for c in corners:
    L.append(f"| {c['corner_id']} | {f(val(c, MAX5))} | {f(val(c, MAX75))} | "
             + " | ".join(f(val(c, n), "{:.3f}") for _, n in ZDIFF) + f" | {c.get('status')} |")
L.append("")
bad = [c for c in corners if c.get("status") not in ("pass", "ok")]
L += ["## Failing or erroring corners (kept, not dropped)", ""]
for c in bad:
    d = (c.get("diagnostics") or [{}])[0]
    L.append(f"- {c['corner_id']}: {c.get('status')} {d.get('code') or ''} "
             f"{(d.get('message') or '')[:300]}".rstrip())
L += [f"- {len(bad)} of {len(corners)} corners are graded other than `pass`.", ""]
info = [(c["corner_id"], d) for c in corners for d in c.get("diagnostics") or [] if d.get("severity") == "info"]
if info:
    L += [f"{len({cid for cid, _ in info})} corners carry an info diagnostic, "
          + ", ".join(f"`{k}`" for k in sorted({d.get("code") for _, d in info}))
          + " (" + "; ".join(sorted({(d.get("message") or "").strip() for _, d in info}))
          + "), at every resistor row of: "
          + ", ".join(sorted({cid.split("/params:")[0] for cid, _ in info}))
          + ("" if len({cid.split("/params:")[0] for cid, _ in info}) * len(rows) == len(info)
             else " (some rows only)") + ". They still carry a value and are graded.", ""]

L += ["## What this record does not establish", "",
      "- A measurement. Every figure is a simulation of schematic devices and a quasi-static "
      "extraction.",
      "- The pad as bonded. The model is the routed `rx_term_pad` cell without a bondpad: no "
      "bondpad metal, bondwire or package, and the pad-to-rail coupling of the same extraction "
      "(11.9 fF and 13.2 fF per leg) is not in the two shunts. The TX pad with its bondpad carries "
      "70.66 fF of metal per leg (DR-012), which is not this cell.",
      "- Any 5 GHz or distributed effect of the pad metal: the shunts are frequency-independent.",
      "- The CTLE input at any peaking code other than 0, or with extracted parasitics.",
      "- A physical termination. The resistors are ideal; the +-10 % rows are the R9 window, "
      "not the PDK's sheet-resistance corners (`cornerRES.lib` `res_bcs` and `res_wcs` are "
      "-14 % and +14 % on `rsh_rsil`), and mismatch between the two legs is not modelled.",
      "- SDD11 below 1 MHz, and SDC11 / SCD21: only the differential reflection is measured.",
      "- A grade for R9 beyond this model: R9 stays a proposal until the spec is ratified.", ""]
(out / "record.md").write_text("\n".join(L) + "\n")
print(f"make_record_r9.py: wrote {out / 'record.md'}")
