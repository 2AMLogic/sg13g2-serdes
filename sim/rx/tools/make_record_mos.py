"""Render record.md for a sim/rx/records/<id>-mos/ directory from its klt sim report.

Covers the lvl_cml2cmos request (issue #241, evidence gate G3): the level
converter driven by the latch it loads in design/rx/rx_top.spice. Reads only that
directory, sim/rx/lvl_cml2cmos.request.json, sim/pdk.json, layout/toolchain.json
and the exported netlists (for hashes); writes record.md beside the report.
Corners that fail, error or never reach a level are kept and listed.
Sizing evidence only.
"""
import json
import pathlib
import re
import sys

out = pathlib.Path(sys.argv[1])
rx = pathlib.Path(__file__).resolve().parents[1]
repo = rx.parent.parent
sys.path.insert(0, str(repo / "sim" / "tools"))
import record_common as rc  # noqa: E402

pdk, tool = rc.load_pins(repo)
val, sha = rc.val, rc.sha
NAME = "lvl_cml2cmos"
PS = 1e12
deck = (rx / f"{NAME}.sp").read_text()
req = json.loads((rx / f"{NAME}.request.json").read_text())
spec = {m["name"]: m for m in req["measurements"]}
LIM = spec["lvl_tck_lh90_s"]["limits"]["max"] * PS


def thres(node):
    """Fraction of vdd that threshold node `node` compares d0 against (deck B source)."""
    line = re.search(r"^B%s \S+ 0 V=v\(d0\)-([0-9.]+)\*v\(vdd\)$" % node, deck, re.M)
    return float(line.group(1))


HI, LO = thres("n90"), thres("n10")
LOAD = re.search(r"^Cd0 d0 0 (\S+)$", deck, re.M).group(1)


def pct(x):
    return f"{100 * x:.0f} %"


LOAD_F = LOAD.rstrip("f") + " fF"
rep, msg = rc.report_or_error(out, NAME)
# A saved report can predate comment-only edits to the generated deck.
recorded_hash = (rep or {}).get("provenance", {}).get("input", {}).get("content_hash")
deck_sha = recorded_hash.removeprefix("sha256:") if recorded_hash else sha(rx / f"{NAME}.sp")

L = [f"# RX MOS-cell sizing record {out.name}", "",
     rc.SIZING_BANNER + " Simulated with schematic netlists, ideal clock and data sources,",
     "and an assumed lumped output load. No `spec/` row is graded here. The limits in the request are",
     "first-look bounds that grade this record only. DR-008 item 3 leaves the requirement open.", "",
     "## Pins and inputs",
     f"- PDK: {pdk['source']} {pdk['release_tag']} (sim/pdk.json), tarball sha256 `{pdk['tarball_sha256']}`",
     f"- klt: `{tool['klt_last_verified_commit']}` (layout/toolchain.json)",
     f"- `sim/rx/{NAME}.sp` deck sha256 `{deck_sha}`. Request in this checkout: `{NAME}.request.json` sha256 "
     f"`{sha(rx / (NAME + '.request.json'))}`",
     "- netlists, via `.include`: " + ", ".join(
         f"`design/rx/netlists/{c}.spice` sha256 "
         f"`{sha(repo / 'design' / 'rx' / 'netlists' / (c + '.spice'))}`"
         for c in ("latch_cml", "clk_buf_quad", "lvl_cml2cmos")),
     "- Circuit: the `latch_regen` deck (clock buffer + `latch_cml`) with one `lvl_cml2cmos` on `qp`/`qn`, "
     "as `Xlvl_d0` sits on `Xlat_d0` in `design/rx/netlists/rx_top.spice`. At lock, `d180` samples "
     "the alternate eye centre. The Alexander edge samplers `e90/e270` close near zero differential "
     "on a transition. Under equal loading the settled `d0` input gives an optimistic upper bound "
     "on decision swing and settling margin at the crossings. Only `d0` was simulated.",
     "- Input stimulus: ideal 5 GHz quadrature clock, ±150 mV per phase about 0.8333 vdd, 50 % duty. "
     "The data legs swing ±10 mV in opposition (±20 mV differential). The 5 Gb/s half-rate input "
     "alternates every 200 ps during hold, leaving settled data throughout the next sample aperture. "
     "The receiver sees a 100 ps line UI and, for alternating data, about 50 ps from crossing to "
     "eye-centre decision. The table gives the half-rate differential swing and single-ended `qp` midpoint.",
     f"- Load: {LOAD_F} on `d0` to ground, an assumption (the CMOS deserializer behind the converter does "
     "not exist yet); the same lumped load as the TX clock-converter bench.",
     "- Corner set: 5 MOS process corners (tt/ff/ss/fs/sf) x 1.08/1.2/1.32 V x -40/27/125 C = 45 corners. "
     "Each MOS corner is ganged with an HBT / CAP / RES section as in `sim/tx/make_tb.py` "
     "(tt_typ, ff_bcs, ss_wcs, fs_typ, sf_typ), a 45-point subset of the 135-point mixed-stage PVT-full grid. Mismatch and "
     "Monte Carlo are not run.",
     "- Models: MOS is PSP103 through `osdi_preload` (psp103, psp103_nqs, r3_cmc, mosvar); the HBT is "
     "`npn13G2` from the PDK's HBT section; schematic resistors are ideal `res` elements of "
     "`design/rx` (the CAP / RES sections are ganged for the TX pairing and act on nothing here).",
     "- Parasitics source: none. Schematic netlists, lumped load, no extracted or estimated interconnect.",
     "- Applicable requirement: none is defined for this cell (DR-008 item 3; R2 leaves the level "
     f"conversion open, issue #241). First-look bounds used instead: the output reaches {pct(HI)} of "
     f"vdd high and {pct(LO)} of vdd low, within {LIM:.0f} ps of the hold edge that regenerates the bit "
     "(half the 5 GHz clock period, the `latch_regen` limit: the time to the next sample phase).",
     ""]

codes = [l for l in rc.exit_codes(out) if l.startswith(NAME)]
backend = (rep or {}).get("environment", {}).get("backend", {}).get("resolved", "batch")
flags = "--backend batch --format json --wait-for-capacity 900" if backend == "batch" else f"--backend {backend}"
L += ["## Run",
      f"- command: `cd sim/rx && klt sim {flags} --report-out "
      f"records/{out.name}/{NAME}.report.json {NAME}.request.json`",
      f"- {codes[0] if codes else 'no exit code recorded'}"]
if (out / "sizing.md").is_file():
    L.append("- [Operating points, design changes and baseline comparison](sizing.md)")
if rep is None:
    L += [f"- NO REPORT: {msg}", ""]
    (out / "record.md").write_text("\n".join(L).rstrip("\n") + "\n")
    print(f"make_record_mos.py: wrote {out / 'record.md'} (no report)")
    sys.exit(0)

env = rep["environment"]
rem = env.get("remote") or {}
L += [f"- status **{rep['status']}** ({rep['passed']}/{rep['corner_count']} corners pass, {rep['failed']} "
      f"fail, {rep['errored']} error, {rep.get('not_reached', 0)} measurements `not_reached`); engine "
      f"{env.get('engine_host')}, ngspice {env.get('engine_version')}"
      + (f", backend job `{rem['job_id']}`" if rem.get("job_id") else ""), ""]

corners = sorted(rep["corners"], key=lambda k: k["corner_id"])


def ps(c, a, b=None):
    """(t_a - t_b) in ps over two absolute crossings, or None if either was not reached."""
    x, y = val(c, a), (0.0 if b is None else val(c, b))
    return None if x is None or y is None else (x - y) * PS


def f(x, fmt="{:.1f}"):
    return "n/a" if x is None else fmt.format(x)


rows = []
no_high, low_high, never10, slow_lh, slow_hl, clean = [], [], [], [], [], []
graded = set()
for c in corners:
    cid = c["corner_id"]
    vdd = c["supply_v"]["vdd"]
    if c.get("status") == "error":
        rows.append((c, vdd, None, None, "error (see diagnostics below)"))
        continue

    hi, lo = val(c, "lvl_out_hi_v"), val(c, "lvl_out_lo_v")
    t_lh, t_hl = val(c, "lvl_tck_lh90_s"), val(c, "lvl_tck_hl10_s")
    unreached = {m["name"] for m in c.get("measurements", []) if m.get("status") == "not_reached"}
    why = []
    if hi is None or lo is None:
        why.append("output level unavailable")
    if hi is not None and hi < 0.5 * vdd:
        no_high.append(cid)
        why.append(f"no high level: out hi {hi:.3f} V < vdd/2")
        if t_hl is not None:
            why.append(f"raw {pct(LO)} crossing {t_hl * PS:.1f} ps without a valid high level")
        t_lh = t_hl = None
        graded.add(cid)  # The measured maximum alone rules out a full swing.
    else:
        if hi is not None and hi < HI * vdd and "lvl_tck_lh90_s" in unreached:
            low_high.append(cid)
            why.append(f"LH edge stops at {hi:.3f} V, under {pct(HI)} of vdd")
        elif t_lh is None:
            why.append("LH timing unavailable")
        elif t_lh * PS > LIM:
            slow_lh.append(cid)
            why.append(f"hold edge to {pct(HI)} LH {t_lh * PS:.1f} ps > {LIM:.0f} ps")

        if hi is None:
            t_hl = None  # No evidence of a high level before this crossing.
        if hi is not None and lo is not None and lo > LO * vdd and "lvl_tck_hl10_s" in unreached:
            never10.append(cid)
            why.append(f"HL edge stops at {lo:.3f} V, over {pct(LO)} of vdd")
        elif t_hl is None:
            why.append("HL timing unavailable")
        elif t_hl * PS > LIM:
            slow_hl.append(cid)
            why.append(f"hold edge to {pct(LO)} HL {t_hl * PS:.1f} ps > {LIM:.0f} ps")

        if (hi is not None and lo is not None
                and (t_lh is not None or cid in low_high)
                and (t_hl is not None or cid in never10)):
            graded.add(cid)
        if not why:
            clean.append(cid)
    why = "; ".join(why) or "ok"
    rows.append((c, vdd, t_lh, t_hl, why))

L += [f"## lvl_cml2cmos (latch-driven, 5 Gb/s 1010 per wire, {LOAD_F} load)", "",
      "`tpd` is from the latch differential output `q = v(qp) - v(qn)` crossing zero (which happens "
      "during the latch's sample phase) to `d0` crossing vdd/2. `hold->` is from the clock edge that "
      "closes the sample phase (`ck` falling, the edge the `latch_regen` record measures from) to `d0` "
      f"reaching {pct(HI)} (LH) or {pct(LO)} (HL) of vdd; those two carry the {LIM:.0f} ps first-look limit. "
      f"`tr`/`tf` are the {pct(LO)}-{pct(HI)} output edges and `high`/`low` the time `d0` spends above and "
      "below vdd/2 for one bit (200 ps each at the input). `q swing` is the peak-to-peak differential "
      "latch output. `qp midpoint` averages the maximum and minimum of `v(qp)` over 2–3 ns. "
      "The pair's common mode requires simultaneous samples of `qp` and `qn`. `Idd` is the "
      "converter's own supply current (through `Vddc`), averaged over 2-3 ns. An n/a timing has no valid edge delay.", "",
      "| corner | q swing (V) | qp midpoint (V) | out hi (V) | out lo (V) | tpd LH (ps) | tpd HL (ps) | "
      f"hold->{pct(HI)} LH (ps) | hold->{pct(LO)} HL (ps) | tr / tf (ps) | high / low (ps) | Idd (mA) | verdict |",
      "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for c, vdd, t_lh, t_hl, why in rows:
    qs = None if val(c, "lvl_q_max_v") is None or val(c, "lvl_q_min_v") is None else \
        val(c, "lvl_q_max_v") - val(c, "lvl_q_min_v")
    qp_hi, qp_lo = val(c, "lvl_qp_hi_v"), val(c, "lvl_qp_lo_v")
    qp_midpoint = None if qp_hi is None or qp_lo is None else (qp_hi + qp_lo) / 2
    L.append(f"| {c['corner_id']} | {f(qs, '{:.2f}')} | {f(qp_midpoint, '{:.3f}')} | "
             f"{f(val(c, 'lvl_out_hi_v'), '{:.3f}')} | {f(val(c, 'lvl_out_lo_v'), '{:.3f}')} | "
             f"{f(ps(c, 'lvl_t_out_rise_s', 'lvl_t_q_rise_s'))} | {f(ps(c, 'lvl_t_out_fall_s', 'lvl_t_q_fall_s'))} | "
             f"{f(None if t_lh is None else t_lh * PS)} | {f(None if t_hl is None else t_hl * PS)} | "
             f"{f(ps(c, 'lvl_t_out_hi90_s', 'lvl_t_out_rise10_s'))} / "
             f"{f(ps(c, 'lvl_t_out_lo10_s', 'lvl_t_out_fall90_s'))} | "
             f"{f(ps(c, 'lvl_t_out_fall_s', 'lvl_t_out_rise_s'))} / "
             f"{f(ps(c, 'lvl_t_out_rise2_s', 'lvl_t_out_fall_s'))} | "
             f"{f(None if val(c, 'lvl_idd_avg') is None else val(c, 'lvl_idd_avg') * 1e3, '{:.3f}')} | {why} |")
L.append("")


def span(items):
    return f"{min(items)[0]:.1f} ps ({min(items)[1]}) to {max(items)[0]:.1f} ps ({max(items)[1]})" if items else "none"


reached_lh = [(t * PS, c["corner_id"]) for c, _, t, _, _ in rows if t is not None]
reached_hl = [(t * PS, c["corner_id"]) for c, _, _, t, _ in rows if t is not None]
by_v = {}
for c, vdd, _, _, _ in rows:
    if c["corner_id"] in graded:
        by_v.setdefault(vdd, []).append(c["corner_id"] in clean)
L += ["## Reading the grid", "",
      "- Corners where `d0` never rose above vdd/2 in the window (the converter did not switch high): "
      f"**{len(no_high)}**" + (" -- " + ", ".join(no_high) if no_high else "") + ".",
      f"- Corners where `d0` crossed vdd/2 but the LH edge stopped under {pct(HI)} of vdd: "
      f"**{len(low_high)}**" + (" -- " + ", ".join(low_high) if low_high else "") + ".",
      f"- Corners whose HL edge never came down to {pct(LO)} of vdd: "
      f"**{len(never10)}**" + (" -- " + ", ".join(never10) if never10 else "") + ".",
      f"- Corners over the {LIM:.0f} ps first-look limit, hold edge to {pct(HI)} LH: "
      f"**{len(slow_lh)}**" + (" -- " + ", ".join(slow_lh) if slow_lh else "") + ".",
      f"- Corners over the {LIM:.0f} ps first-look limit, hold edge to {pct(LO)} HL: "
      f"**{len(slow_hl)}**" + (" -- " + ", ".join(slow_hl) if slow_hl else "") + ".",
      f"- Corners inside both first-look limits with full levels: **{len(clean)} of {len(graded)} graded corners**"
      + (" -- " + ", ".join(clean) if clean else "") + ".",
      f"- Hold edge to {pct(HI)} LH, over the {len(reached_lh)} corners that reached it: {span(reached_lh)}.",
      f"- Hold edge to {pct(LO)} HL, over the {len(reached_hl)} corners with a valid high level and falling delay: {span(reached_hl)}."]
for vdd in sorted(by_v):
    count = sum(v == vdd for _, v, _, _, _ in rows)
    L.append(f"- At {vdd:.2f} V: {sum(by_v[vdd])} of {count} corners inside both first-look limits "
             f"({len(by_v[vdd])} graded).")
L.append("")

why_of = {c["corner_id"]: why for c, _, _, _, why in rows}
bad = [c for c in corners if c.get("status") not in ("pass", "ok")]
L += ["## Failing or erroring corners (kept, not dropped)", ""]
for c in bad:
    if c.get("status") == "error":
        L.append(f"- {c['corner_id']}: error")
        for d in c.get("diagnostics") or []:
            L.append(f"  - {d.get('code') or ''} {d.get('message') or ''}".rstrip())
    else:
        L.append(f"- {c['corner_id']}: {c.get('status')} -- {why_of[c['corner_id']]}")
L.append(f"- {len(bad)} of {len(corners)} corners are graded other than `pass`; the per-corner cause is "
         "the `verdict` column above. Corners graded `pass`: "
         + (", ".join(c["corner_id"] for c in corners if c.get("status") in ("pass", "ok")) or "none") + ".")
L.append("")

L += ["## What this record does not establish", "",
      "- Post-layout timing. The [archived RX layout checks](../../../../layout/analog/rx/records/"
      "2026-11-23-9f3e17c/record.md) apply to the reference circuit in that record. The timing bench uses schematic "
      "netlists without extracted parasitics, a wire or supply network model, or supply isolation.",
      f"- The bench assumes a {LOAD_F} output load. The deserializer that "
      "follows `d0`, `d180`, `e90`, `e270` is not implemented, so its input capacitance, its setup time "
      "and the valid window it needs are unknown.",
      "- A pass against a requirement. The converter has none; the limits here are first-look bounds, and "
      "a corner inside them is not evidence that the converter meets R2 or any other row.",
      "- The latch's own limits. Where the latch does not regenerate enough swing (`latch_regen`, record "
      "20261114-050716-eb34d10: six 1.080 V corners under 0.25 V peak |q|) the converter sees that "
      "swing; `q swing` shows it per corner so the cause stays visible.",
      "- Mismatch, Monte Carlo, sampler offset, noise, jitter or data patterns other than 1010 per wire.",
      ""]
(out / "record.md").write_text("\n".join(L).rstrip("\n") + "\n")
print(f"make_record_mos.py: wrote {out / 'record.md'}")
