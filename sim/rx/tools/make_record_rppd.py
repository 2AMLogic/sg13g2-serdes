"""Render record.md for a sim/rx/records/<id>-rppd-corners/ directory (issue #240).

The fleet record requires the submitted requests and klt job receipts.
An explicit --local diagnostic requires a checksum of each request and report.
The geometry and window parameters come from the verified decks. All values
are simulated sizing evidence.
"""
import argparse
import json
import math
import pathlib
import re
import sys
from statistics import mean, stdev

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("directory", type=pathlib.Path)
parser.add_argument("--local", action="store_true", help="render a local diagnostic only")
args = parser.parse_args()
out = args.directory
record = out / "record.md"
refusal = f"make_record_rppd.py: refusing to overwrite {record}. Records are append-only."
if record.exists():
    sys.exit(refusal)
rx = out.parent.parent
repo = rx.parent.parent
sys.path.insert(0, str(repo / "sim" / "tools"))
import record_common as rc  # noqa: E402
sys.path.insert(0, str(rx / "tools"))
from rppd_checks import (complete_population, control_detected, loaded_r3_digest,
                         matches_circuit, matches_submission, single_leg_check, single_leg_expectation)
pdk, tool = rc.load_pins(repo)
codes = rc.exit_codes(out)

MAIN, WIN = "pad_ac_rppd", "pad_ac_rppd_p11win"
main_r, main_err = rc.report_or_error(out, MAIN)
win_r, win_err = rc.report_or_error(out, WIN)
reports = {MAIN: main_r, WIN: win_r}

val = rc.val


def current_circuit(env, name):
    deck_path = f"sim/rx/{name}.sp"
    ctle_path = "design/rx/netlists/ctle.spice"
    deck_sha = rc.sha(repo / deck_path)
    return (env.get("netlist_sha256") == deck_sha and
            matches_circuit(env, {deck_path: deck_sha, ctle_path: rc.sha(repo / ctle_path)}))


def verified_run(report, name):
    """Check the submitted document before using its corner labels or measurements."""
    filename = f"{name}.request.json"
    try:
        expected = json.loads((rx / filename).read_bytes())
        expected["netlist"] = "../../" + expected["netlist"]
        submitted = json.loads((out / filename).read_bytes())
        env = report["environment"]
        if args.local:
            checksums = (out / "inputs-and-reports.sha256").read_text().splitlines()
            files = (filename, f"{name}.report.json")
            bound = (env["backend"]["resolved"] == "local" and submitted == expected
                     and all(f"{rc.sha(out / file)}  {file}" in checksums for file in files))
        else:
            receipt = json.loads((out / name / "batch-receipt.json").read_bytes())
            bound = matches_submission(report, submitted, expected, receipt)
        return (bound and report["status"] in ("pass", "fail") and current_circuit(env, name)
                and complete_population(report, submitted)
                and bool(loaded_r3_digest(env)))
    except (OSError, ValueError, KeyError, TypeError):
        return False


def submission_link(name):
    request = f"{name}.request.json"
    evidence = "[Local checksums](inputs-and-reports.sha256)" if args.local else (
        f"[Job receipt]({name}/batch-receipt.json)")
    return f"[Submitted request]({request}) · {evidence}"


def z(c, n):
    i = val(c, n)
    return None if not i else 1.0 / i


def f(x, spec="{:.2f}", none="n/a"):
    return none if x is None else spec.format(x)


# The window edges, read out of the deck that ran them: the axis value p11x
# selects the strip width and the sheet limit; the deck derives the body
# (rsh_rppd = sheet*2.006/width) and the contact (rzspec = 35e-6*2/width) from it.
win_deck = (rx / f"{WIN}.sp").read_text()
_w = re.search(r"\.param p11w = (\S+)-(\S+)\*p11x", win_deck)
_s = re.search(r"\.param p11sheet = (\S+)\+(\S+)\*p11x", win_deck)
if not (_w and _s):
    raise SystemExit(f"make_record_rppd.py: no p11w/p11sheet params in {WIN}.sp")
P11_W = {0: float(_w.group(1)), 1: float(_w.group(1)) - float(_w.group(2))}
P11_SHEET = {0: float(_s.group(1)), 1: float(_s.group(1)) + float(_s.group(2))}
P11_RSH = {x: P11_SHEET[x] * 2.006 / P11_W[x] for x in (0, 1)}
RSH_LO, RSH_HI = P11_RSH[0], P11_RSH[1]
RSH_TYP = 260.0  # cornerRES.lib res_typ, quoted in the source note


def edge(corner):
    """Window edge index (0 low-sheet/wide, 1 high-sheet/narrow) of a corner."""
    x = (corner.get("params") or {}).get("p11x")
    if x is None:
        x = re.search(r"p11x=([\d.]+)", corner["corner_id"]).group(1)
    return int(float(x))


def sheet_resistance(corner):
    return P11_RSH[edge(corner)]

# The rppd geometry, read out of the bench deck that ran.
deck = (rx / f"{MAIN}.sp").read_text()
geo = re.search(r"XRtp \S+ \S+ 0 rppd w=(\S+) l=(\S+) m=(\d+)", deck)
if not geo:
    raise SystemExit(f"make_record_rppd.py: no rppd termination instance found in {MAIN}.sp")
W_U, L_U, M = geo.groups()
W_UM = float(W_U.rstrip("u"))
# The r3_cmc terminal resistance (model rc = rz = rzspec/w, RCRPPD 35 ohm·um
# on p.11) appears at BOTH ends of each strip (two contacts), and the m strips
# are in parallel, so the contact term per side is 2*rz/m. The IHP wrapper adds
# 6 nm to w before the model's own xw = 6 nm: effective width w + 0.012 um.
RZ = 35.0 / W_UM   # per contact
MI = int(M)
RZ_SIDE = 2 * RZ / MI
K = float(L_U.rstrip("u")) / (MI * (W_UM + 0.012))   # ohm per (ohm/sq)
R_SIDE_TYP = RZ_SIDE + RSH_TYP * K

L = [f"# RX termination rppd corner record {out.name}", "",
     ("**Local diagnostic.** The fleet campaign and its loaded model digest remain open."
      if args.local else "**Batch fleet.** Results require a matching request and job receipt."),
     "",
     "**Simulated sizing evidence.** The tables report the loaded pad impedance magnitude",
     "at 0.1 and 5 GHz. Each window edge combines a p.11 sheet limit with the opposite width limit, applied to body and contact terms, at a",
     "fixed strip length. Page 11 gives no length-delta limits and the model uses `xl = 0`.",
     "[R9 source note](../../../../spec/sources/rppd-tolerance-window.md).", "",
     "## Sheet-resistance inputs", "",
     "| source | rsh_rppd (ohm/sq) | vs 260 |",
     "|---|---|---|",
     "| PDK process spec Rev. 1.2 p.11 s.2.8 (RSRPPD min/target/max) | 235 / 260 / 285 | -9.62 % / +9.62 % |",
     f"| cornerRES.lib sections res_bcs/res_typ/res_wcs | 234.0 / 260.0 / 286.0 | {100 * (234.0 / 260.0 - 1):+.2f} % / {100 * (286.0 / 260.0 - 1):+.2f} % |",
     "| [DR-016](https://github.com/2AMLogic/sg13g2-serdes/blob/2a8069f7315b6eba1ae57a87d31c2f9f3eca85df/spec/decisions/DR-016-ratification-scope.md#L67-L71) (formerly DR-014 in PR #47) | -- | about -10.5 % / +11.8 % for the sheet term over -40..125 C |", "",
     "The sheet-temperature calculation uses the p.11 limits and nominal coefficients,",
     "the quadratic law on p.24 (A.af) and the compact model's 27 °C reference.", "",
     "## Repository pins", "",
     f"- Intended PDK {pdk['source']} {pdk['release_tag']}, tarball SHA-256 `{pdk['tarball_sha256']}` (sim/pdk.json)",
     f"- Reference klt commit `{tool['klt_last_verified_commit']}` (layout/toolchain.json)",
     "- Bench bodies and requests come from `sim/rx/tools/gen_requests.py`.",
     "  The decks inline the termination and include the CTLE from `design/rx/netlists/`.",
     "  Each archived request resolves its deck relative to this directory."]
if args.local:
    L += ["", "To reproduce from this directory after sourcing `scripts/env.sh` at the repository root,",
          "run `OMP_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE klt sim --backend local --portable-paths",
          "--format json <name>.request.json` for each archived request. Exit 3 records a limit miss.",
          "Verify the archived inputs and reports with `sha256sum -c inputs-and-reports.sha256`."]
else:
    L += ["", "To submit a new fleet run from the repository root, use",
          "`source scripts/env.sh && sim/rx/run_rppd_corners.sh`."]
if (out / "pdk-inputs.sha256").is_file():
    L += ["", "The [run inventory](pdk-inputs.sha256) records SHA-256 hashes for the PDK archive,",
          "SPICE model libraries and compiled OSDI modules. Verify from the repository root",
          f"with `sha256sum -c sim/rx/records/{out.name}/pdk-inputs.sha256` against the run installation."]
L += ["", "## Runs", "",
      "With 1 V differential drive, the 90–110 Ω sizing window at 0.1 GHz corresponds to",
      "1/110 ≤ |I_diff| ≤ 1/90 A. The 5 GHz point characterizes the loaded pad."]
for name in (MAIN, WIN):
    line = [l for l in codes if l.startswith(name + " exit=")]
    r = reports[name]
    L += ["", f"### {name}", "", f"- {line[0] if line else 'no exit code recorded'}"]
    if r is None:
        L.append("- NO REPORT: " + (main_err if name == MAIN else win_err)[:300])
        continue
    env = r["environment"]
    if not verified_run(r, name):
        L.append(f"- [Run report]({name}.report.json). Grid unverified against the submitted "
                 "request, execution evidence, current deck, CTLE and requested corners. Impedance table withheld.")
        reports[name] = None
        continue
    L.append(f"- {submission_link(name)}. Verified CTLE SHA-256 `{rc.sha(repo / 'design/rx/netlists/ctle.spice')}`.")
    rem = env.get("remote") or {}
    backend = (env.get("backend") or {}).get("resolved")
    job = f", job `{rem['job_id']}`" if rem.get("job_id") else ""
    provenance = r.get("provenance") or {}
    version = (provenance.get("pdk") or {}).get("version") or "unreported"
    L += [f"- Status **{r['status']}** ({r['passed']}/{r['corner_count']} corners pass, {r['errored']} errors).",
          f"- [Run report]({name}.report.json) · {env.get('engine_host')} ngspice {env.get('engine_version')}{job}, "
          f"klt {provenance.get('klt_version', 'unreported')}, PDK version field {version}."]
    current = next((m for m in r["measurements"] if m["name"] == "pad_idiff_0p1g_a"), {})
    limits = current.get("limits")
    if limits:
        L.append(f"- Reported 0.1 GHz current limits: {limits['min']:.9f}–{limits['max']:.9f} A. "
                 f"Measurement verdict: **{current['status']}**.")
    else:
        L.append("- This report recorded the 0.1 GHz current without limits. "
                 "Its run status describes execution only.")
    for item in env.get("corner_section_libs") or []:
        if item["name"] == "cornerRES.lib":
            L.append(f"- Source cornerRES.lib SHA-256 `{item['sha256']}`.")
    if backend == "batch":
        worker = rem.get("worker_environment") or {}
        for item in worker.get("model_inputs") or []:
            if item["name"] == "resistors_mod.lib":
                L.append(f"- Worker resistors_mod.lib SHA-256 `{item['sha256']}`.")
    r3 = loaded_r3_digest(env)
    L.append(f"- r3_cmc.osdi SHA-256 `{r3}`." if r3 else "- The report omits the loaded r3_cmc.osdi digest.")

main_r, win_r = reports[MAIN], reports[WIN]
L += ["", "## Bench",
      "",
      f"The two ideal 50 ohm legs of `design/rx/netlists/rx_term_pad.spice` are replaced by PDK",
      f"`rppd` instances (r3_cmc OSDI via `osdi_preload`, as on the TX MOS benches): w={W_U},",
      f"l={L_U}, m={M} parallel strips. The model's resistance is R_side = (2*rz + rsh*l/(w+0.012 um))/m,",
      f"with the terminal resistance rz = 35 ohm·um / w = {RZ:.1f} ohm per contact (RCRPPD p.11, model",
      f"`rzspec`), two contacts per strip, m strips in parallel,",
      f"which gives {R_SIDE_TYP:.3f} ohm per side at rsh = 260 (first order),",
      f"{2 * R_SIDE_TYP:.3f} ohm differential at rsh = 260. At the model's target contact",
      f"resistance, the channel term is {100 * RSH_TYP * K / R_SIDE_TYP:.1f} % of the finished resistor, so a +-10 % rsh",
      "move shifts it by about that fraction of 10 %. rc's own process spread is unquantified",
      "(RCRPPD is Target-only on p.11), so this is not an as-built span claim. w = 2 um is the p.11 precision recommendation; the layout minimums (0.50 um",
      "width and SalBlock length) are met. This resistor family retains the schematic pad network:",
      "PLACEHOLDER 50 fF pad capacitance, ideal 4 ohm series elements, ideal",
      "CTLE-internal resistors, code-0 CTLE hanging on the pad. |Zdiff| = 1/|I_diff| for a",
      "1 V differential AC drive. R9's DC limit still needs pad-level DC results over the specified corners.", "",
      "The `rppd` legs are a candidate termination. The assembled pad draws `Rtp/Rtn` and `Rsp/Rsn` in `rsil`.",
      *([f"l={L_U} is a simulation-only length, off the 0.005 um drawing grid."]
        if abs(float(L_U.rstrip("u")) / 0.005 - round(float(L_U.rstrip("u")) / 0.005)) > 1e-6 else []), "",
      "### Grid over the RES library corners (27 points)", "",
      "RES corner as the named process axis, ganged with the same-index HBT/CAP/DIO sections",
      "(hbt_typ/bcs/wcs + cap_typ/bcs/wcs + dio_tt/ff/ss) x 1.08/1.2/1.32 V x -40/27/125 C.",
      "First-look comparison with R9's draft target: 100 ohm differential +-10 %, i.e.",
      "|Zdiff| in 90-110 ohm at the 0.1 GHz point.", "",
      "| corner | \\|Zdiff\\| 0.1 GHz (ohm) | \\|Zdiff\\| 5 GHz (ohm) | R9 draft window (0.1 GHz) |",
      "|---|---|---|---|"]
if main_r:
    zd = []
    for c in main_r["corners"]:
        z0, z5 = z(c, "pad_idiff_0p1g_a"), z(c, "pad_idiff_5g_a")
        if z0 is not None:
            zd.append((z0, c["corner_id"]))
        ok = z0 is not None and 90.0 <= z0 <= 110.0
        L.append(f"| {c['corner_id']} | {f(z0, '{:.1f}')} | {f(z5, '{:.1f}')} | {'in' if ok else 'OUT'} |")
    if zd:
        lo, hi = min(zd), max(zd)
        z5s = [z(c, "pad_idiff_5g_a") for c in main_r["corners"]]
        z5s = [v for v in z5s if v is not None]
        L += ["",
              f"- Corners inside the R9 draft window at 0.1 GHz: {len([1 for v, _ in zd if 90.0 <= v <= 110.0])} of {len(zd)}.",
              f"- Span at 0.1 GHz: {lo[0]:.1f} ohm ({100 * (lo[0] / (2 * R_SIDE_TYP) - 1):+.1f} %) at {lo[1]} to {hi[0]:.1f} ohm ({100 * (hi[0] / (2 * R_SIDE_TYP) - 1):+.1f} %) at {hi[1]}.",
              f"- Span at 5 GHz: {f(min(z5s), '{:.1f}')} to {f(max(z5s), '{:.1f}')} ohm." if z5s else "- Span at 5 GHz: no data."]
L += ["", "### p.11 channel edges over temperature", "",
      "Same circuit, typical ganged sections and nominal supply. Each edge pairs a p.11",
      f"sheet limit with the opposite width limit (strip width {P11_W[0]:g} um at the low-sheet edge,",
      f"{P11_W[1]:g} um at the high-sheet edge) and applies that width to BOTH series terms:",
      f"the body is `rsh_rppd` = {RSH_LO:.3f} / {RSH_HI:.3f} ohm/sq (width delta folded, as in the",
      "source note) and the contact term is the instance `rzspec` scaled so that",
      "rz = 35 ohm·um / (edge width) (RCRPPD is per um of width). The shipped card fixes the",
      "model's xw at 0.006 um across the library corners. Contact spread beyond that width",
      "scaling and correlation of the sheet and width limits are unknown.", "",
      "| corner | rsh_rppd (ohm/sq) | rz per contact (ohm) | \\|Zdiff\\| 0.1 GHz (ohm) | \\|Zdiff\\| 5 GHz (ohm) |",
      "|---|---|---|---|---|"]
if win_r:
    typ_by_id = {c["corner_id"]: z(c, "pad_idiff_0p1g_a")
                 for c in (main_r or {}).get("corners", [])}
    hot_low_z = None
    for c in win_r["corners"]:
        rsh = sheet_resistance(c)
        z0, z5 = z(c, "pad_idiff_0p1g_a"), z(c, "pad_idiff_5g_a")
        rzc = 35.0 / P11_W[edge(c)]
        L.append(f"| {c['corner_id']} | {rsh:.3f} | {rzc:.3f} | {f(z0, '{:.3f}')} | {f(z5, '{:.1f}')} |")
        if edge(c) == 0 and c["temperature_c"] == 125:
            hot_low_z = z0
    if hot_low_z is not None:
        dt = 125 - 27
        tc3 = -950e-6
        contact_hot = 2 * RZ_SIDE * (2.0 / P11_W[0]) * (1 + dt * tc3)
        contact_27 = 2 * RZ_SIDE * 2.0 / P11_W[0]
        L += ["", f"The hot, low-sheet edge simulates at {hot_low_z:.3f} Ω at 0.1 GHz "
              f"({hot_low_z - 90:+.3f} Ω relative to the 90 Ω floor). At 125 °C the two legs "
              f"contribute {contact_hot:.2f} Ω of contact resistance at the target coefficients.",
              f"To first order, +1% in RCRPPD moves the pair by +{contact_hot/100:.3f} Ω. "
              f"+1% in |TC3NRPPD| moves it by {contact_27 * dt * tc3 / 100:.3f} Ω. "
              "Page 11 gives only targets for both. The total uncertainty and governing "
              "temperature across production therefore have no bound from this model."]
        L.append("The source note sizes 4 and 10 µm alternatives with nominal contact fractions of "
                 "17.5 % and 7 %. Those geometries still need simulation and contact characterization.")
    # Consistency guard: the override must have moved |Zdiff| by roughly the
    # model-resistance ratio (rz terminal term included). If it did not, the
    # numbers are typ-like, not window edges -- say so loudly instead of
    # recording them as the window.
    if typ_by_id:
        L.append("")
        for c in win_r["corners"]:
            rsh = sheet_resistance(c)
            z0 = z(c, "pad_idiff_0p1g_a")
            temp = c["temperature_c"]
            reference = f"res_typ/1.200V/{temp:g}C"
            typ = typ_by_id.get(reference)
            if z0 is None or typ is None:
                continue
            got = z0 / typ
            # Page 11 nominal TCs applied to the channel and the contacts separately.
            dt = temp - 27
            channel = K * (1 + dt * (170e-6 + dt * 0.4e-6))
            contact = RZ_SIDE * (1 - dt * 950e-6)
            contact_edge = contact * 2.0 / P11_W[edge(c)]
            want = (contact_edge + rsh * channel) / (contact + RSH_TYP * channel)
            verdict = "ok" if abs(got / want - 1.0) <= 0.02 else ("**WARNING: override may not have applied**" if abs(got - 1.0) <= 0.02 else "unexpected (see the ratio)")
            L.append(f"- rsh={rsh:g}: simulated 0.1 GHz |Zdiff| ratio to {reference} {got:.6f}, "
                     f"first-order resistance ratio {want:.6f} (two contacts per strip), "
                     f"relative difference {100 * (got / want - 1):+.4f} % — {verdict}.")

# ---- statistical terms: local mismatch on the window edges, global sheet sigma
MM, STAT = "pad_ac_rppd_mm", "pad_ac_rppd_stat"
L += ["", "## Statistical terms", "",
      "Monte Carlo over the pinned card's own statistical sections, graded against the same",
      "90-110 Ω window at 0.1 GHz (|Zdiff| = 1/|I_diff|). `res_typ_mismatch` varies rsh, w and l per",
      "instance (smm_rsh = 1.5, smm_w = smm_l = 0.01 um in the pinned card); `res_typ_stat` varies",
      "the global sheet resistance (3.3 % sigma on rsh_rppd). The two are run separately: the window",
      "edges override `rsh_rppd`, which would replace the global draw. Samples are seeded by klt",
      "(request `monte_carlo.seed`). Nothing here is measured."]
control_name = "pad_ac_rppd_control"
control, error = rc.report_or_error(out, control_name)
control_r3 = None
control_ok = False
populations_verified = True
L += ["", "### Deterministic negative control for both populations", "",
      "With typical sections at 125 °C and 1.2 V, the negative leg loses one parallel strip. "
      "The 0.1 GHz differential impedance must exceed 110 Ω while the positive-only reading "
      "stays in the 90–110 Ω window. The control is excluded from sample counts."]
if control:
    env = control["environment"]
    control_r3 = loaded_r3_digest(env)
    control_ok = (control_name + " exit=3" in codes and control_detected(control)
                  and verified_run(control, control_name)
                  and bool(control_r3))
    job = (env.get("remote") or {}).get("job_id")
    L += ["", f"[Control report]({control_name}.report.json). "
          f"Seeded fault **{'detected' if control_ok else 'unverified'}**. "
          f"Loaded r3_cmc.osdi SHA-256: `{control_r3 or 'unreported'}`."]
    if control_ok:
        L.append(submission_link(control_name) + ".")
        if job:
            L.append(f"Job `{job}`.")
        corner = control["corners"][0]
        L.append(f"At 0.1 GHz the differential probe reads {f(z(corner, 'pad_idiff_0p1g_a'))} Ω "
                 f"and the positive-only probe reads {f(z(corner, 'positive_pad_current_a'))} Ω.")
else:
    L += ["", "Control unverified: " + error[:300]]

for name, title in ((MM, "Local mismatch on the p.11 window edges (125 C)"),
                    (STAT, "Global sheet-resistance sigma on the nominal deck (125 C)")):
    r, err = rc.report_or_error(out, name)
    line = [x for x in codes if x.startswith(name + " exit=")]
    L += ["", f"### {title}", "", f"- {line[0] if line else 'no exit code recorded'}"]
    if r is None:
        populations_verified = False
        L.append("- NO REPORT: " + err[:300])
        continue
    env = r["environment"]
    mcr = env.get("monte_carlo") or {}
    rem = env.get("remote") or {}
    job = f", job `{rem['job_id']}`" if rem.get("job_id") else ""
    L += [f"- [Run report]({name}.report.json) · ngspice {env.get('engine_version')}{job}, "
          f"klt {(r.get('provenance') or {}).get('klt_version', 'unreported')}.",
          f"- Reported deck SHA-256 `{env.get('netlist_sha256')}`, "
          f"loaded r3_cmc.osdi SHA-256 `{loaded_r3_digest(env) or 'unreported'}`."]
    if not control_ok or loaded_r3_digest(env) != control_r3 or not verified_run(r, name):
        populations_verified = False
        L.append("Population unverified. Reporting a distribution requires all requested draws, the "
                 "verified negative control, the submitted request and execution evidence, "
                 "the current deck and CTLE, and the same loaded model.")
        continue
    L.append(f"- {submission_link(name)}. Verified CTLE SHA-256 `{rc.sha(repo / 'design/rx/netlists/ctle.spice')}`.")
    groups = {}
    for c in r["corners"]:
        group = edge(c) if name == MM else "nominal"
        groups.setdefault(group, []).append(c)
    if name == MM:
        L += ["", "Single-leg card check at 100 MHz. XRtp sees 0.5 V AC. The intervals use "
              "four sampling standard errors around the first-order mean and variance "
              "for independent gauss(1,1,1) draws (see the R9 source note).", "",
              "| p11x | mean, expected / observed (Ω) | variance, expected / observed (Ω²) | check |",
              "|---|---|---|---|"]
        leg_ok = True
        for x, corners in sorted(groups.items()):
            avg, var = single_leg_expectation(P11_RSH[x], P11_W[x], W_UM, float(L_U.rstrip("u")),
                                              MI, corners[0]["temperature_c"])
            check = single_leg_check([val(c, "positive_rppd_current_a") for c in corners], avg, var)
            passed = check is not None and check[2]
            leg_ok &= passed
            L.append(f"| {x} | {avg:.3f} / {f(check[0] if check else None, '{:.3f}')} | "
                     f"{var:.4f} / {f(check[1] if check else None, '{:.4f}')} | "
                     f"{'pass' if passed else 'unverified'} |")
        if not leg_ok:
            populations_verified = False
            L.append("Single-leg mismatch check unverified. Differential distribution withheld.")
            continue
    if any((i := val(c, "pad_idiff_0p1g_a")) is None or not math.isfinite(i) or i <= 0
           for c in r["corners"]):
        populations_verified = False
        L.append("Differential current missing or invalid. Distribution withheld.")
        continue
    L.append(f"- `monte_carlo` n={mcr['n']} seed={mcr['seed']} vary={mcr['vary']}. "
             f"{r['passed']}/{r['corner_count']} samples pass the 90–110 Ω grade.")
    L += ["", "| group | n | mean (Ω) | sigma (Ω) | min (Ω) | max (Ω) | below 90 | above 110 |",
          "|---|---|---|---|---|---|---|---|"]
    misses = []
    for key, corners in sorted(groups.items()):
        v = [z(c, "pad_idiff_0p1g_a") for c in corners]
        label = f"p11x={key}" if name == MM else key
        L.append(f"| {label} | {len(v)} | {mean(v):.3f} | {stdev(v):.3f} | {min(v):.3f} | {max(v):.3f} | "
                 f"{sum(1 for x in v if x < 90.0)} | {sum(1 for x in v if x > 110.0)} |")
        for corner, value in zip(corners, v):
            if not 90 <= value <= 110:
                misses.append(f"| {label} | {corner['monte_carlo']['sample_index']} | {value:.5f} |")
    if misses:
        L += ["", "Draws outside 90–110 Ω at 100 MHz (zero-based sample index).", "",
              "| group | draw | differential impedance (Ω) |", "|---|---|---|", *misses]
L += ["", "Both requests specify the typical process sections at 125 °C and nominal "
      "supply. Neither is crossed with BCS/WCS. The local and global draws are separate "
      "campaigns. Production yield and evidence-tier item 6 remain open."]

L += ["", "## Not simulated",
      "",
      "- SDD11 / return loss to 5 GHz (R9's AC half, gate G4): not simulated; the pad",
      "  capacitance is still the 50 fF placeholder, and grading needs the extracted pad (#24/#28).",
      "- Everything else in design/rx still uses ideal resistors: the CTLE-internal resistors,",
      "  the latch and clock-buffer loads, and the 4 ohm series elements in this very bench.",
      "- The implemented `rsil` pad (both the 50 ohm legs and the 4 ohm series resistors) at",
      "  resistor corners: these results describe the candidate `rppd` termination only.",
      "- Contact (RCRPPD) process spread and the sheet/width correlation: p.11 gives targets only.",
      "- Mismatch and global variation at the library BCS/WCS corners and across supply and",
      "  temperature other than the cases named above (the Monte Carlo runs are 125 C, nominal supply).",
      "- A trim ladder or impedance servo. The source note links the GF180 pull-up precedent",
      "  for evaluating these options if the untrimmed termination misses R9 (#143).",
      "- A measured (silicon) termination resistance: does not exist; nothing here is measured."]
try:
    with record.open("x", encoding="utf-8") as stream:
        stream.write("\n".join(L) + "\n")
except FileExistsError:
    sys.exit(refusal)
print(f"make_record_rppd.py: wrote {record}")
if not all(reports.values()):
    sys.exit("make_record_rppd.py: deterministic grids unverified")
if not control_ok:
    sys.exit("make_record_rppd.py: deterministic negative control unverified")
if not populations_verified:
    sys.exit("make_record_rppd.py: population provenance unverified")
