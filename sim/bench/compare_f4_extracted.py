#!/usr/bin/env python3
"""Compare the extracted ctle cell's F4 AC response with the schematic record (issue #484).

    python3 -I sim/bench/compare_f4_extracted.py sim/rx/records/<id>-ctle-extracted [--schematic <record>]

Reads the record's extraction.json, raw extraction, simulator input and klt report; verifies them
against sim/bench/gen_f4.py's fixtures (the archived deck is the dense bench with one include line
swapped, the archived request is the dense request plus the sections extract_ctle.py adds) and
re-derives the subcircuit from the raw extraction and the schematic. Then, beside the schematic
record's dense report (sim/rx/records/20261227-021607-0f02c15-ctle by default), it:
  * grades both with the R10 rules of make_record_f4.r10_row and flags any corner whose outcome changed;
  * publishes, per corner and code, the gain and phase differences at every frequency of the sweep, at
    0.1 and 5 GHz, in peaking (5 GHz - 0.1 GHz), and their extrema over the sweep;
  * composes both responses with the archived TX pulses through CH-A (make_record_f4.grade_corners) and
    reports, per corner, the best pair, its residual ISI, the best CTLE-code-0 ISI and the main cursor;
  * judges materiality against the criteria below and lists every failed or missing run.
Writes comparison.json and record.md beside the report; both are append-only (an existing output must
agree). All figures are simulated, never measured; R10 is a PROPOSED row (issue #2, not ratified).
"""
import argparse
import json
import math
import os
import pathlib
import re
import sys
import tempfile

import numpy as np

bench = pathlib.Path(__file__).resolve().parent
repo = bench.parent.parent
sys.path.insert(0, str(bench))
import extract_ctle as xc  # noqa: E402
import gen_f4  # noqa: E402
import make_record_f4 as f4  # noqa: E402

MEMBER, DENSE = xc.REQUEST, "f4_ctle_ac_dense"
SCHEMATIC_RECORD = repo / "sim/rx/records/20261227-021607-0f02c15-ctle"
TX_SOURCE = bench / "records/20261226-221150-5f06a9b-f4-ffe-ctle"
BASELINE = bench / "records/20261226-122000-43fbdc0-f4-ffe-ctle-composed"
COMPARISON, RECORD, RECEIPT = "comparison.json", "record.md", MEMBER + ".batch-receipt.json"
GAIN_DB = 1.0      # make_record_f4.R10_LOW_TOL_DB: the gain change R10's "0 dB" rule tolerates
PHASE_DEG = 5.0    # 8.7% of the complex response at any frequency, under the 12.2% that 1.0 dB is
I01, I5 = gen_f4.CTLE_FREQS_HZ.index(1e8), gen_f4.CTLE_FREQS_HZ.index(5e9)
FREQ_GHZ = [f / 1e9 for f in gen_f4.CTLE_FREQS_HZ]
SIDES = ("schematic", "extracted")
# NumPy's vector kernels can differ in the last bits across CPUs. This bound
# is well below the six decimal places used to select the least-ISI pair.
REPLAY_TOL = 1e-12


def criteria():
    """The materiality rules and why they were chosen, fixed before the sweep was run."""
    return dict(
        r10_outcome="Any change in a corner's R10 reasons or completeness is material (issue #484)",
        gain_db=GAIN_DB,
        gain_rule="material if the extracted-minus-schematic gain exceeds this in magnitude at any code and "
                  "any of the 23 sweep frequencies",
        gain_basis="R10's own tolerance (make_record_f4.R10_LOW_TOL_DB), applied over the whole sweep rather than at "
                   "its two frequencies; 1.0 dB is 12.2% of the complex response",
        phase_deg=PHASE_DEG,
        phase_rule="material if the extracted-minus-schematic phase exceeds this in magnitude at any code and "
                   "any of the 23 sweep frequencies",
        phase_basis="5° is 8.7% of the complex response at any frequency (2 sin 2.5°), below the 12.2% the gain "
                    "tolerance allows; at Nyquist it is 2.8 ps, under the 3.125 ps sample step of the F4 single-bit record",
        composed="the CH-A composition is published for both responses whatever the verdict, so the link-level effect "
                 "of a change the criteria call immaterial is on record")


def verify_extracted(out, info, rep):
    """The archived inputs are what the runner simulated and what the fixtures generate."""
    env = rep["environment"]
    f4.verify_hash_scope(MEMBER, rep)
    deck, subckt = info["simulator_input"]["deck"], info["simulator_input"]["subckt"]
    if env.get("netlist_sha256") != deck["sha256"]:
        raise ValueError(f"{MEMBER}: netlist_sha256 {env.get('netlist_sha256')!r} is not the archived deck")
    match env.get("netlist_closure"):
        case [{"sha256": a}, {"sha256": b}] if (a, b) == (deck["sha256"], subckt["sha256"]):
            pass
        case _:
            raise ValueError(f"{MEMBER}: netlist_closure must match the archived deck and subcircuit")
    for name, entry in ((xc.RAW, info["raw_extraction"]), (xc.SUBCKT, subckt), (xc.DECK, deck),
                        (MEMBER + ".request.json", info["simulator_input"]["request"])):
        if xc.sha(out / name) != entry["sha256"]:
            raise ValueError(f"{name}: sha256 differs from {xc.INFO}")
    text, census = xc.bind(*xc.parse_raw((out / xc.RAW).read_text()), xc.schematic(xc.SCHEMATIC.read_text()))
    if text != (out / xc.SUBCKT).read_text() or census != info["census"]:
        raise ValueError("the archived subcircuit or census does not follow from the raw extraction and the schematic")
    if xc.extract_deck() != (out / xc.DECK).read_text():
        raise ValueError(f"{xc.DECK} is not {xc.DENSE_DECK.name} with its include line swapped")
    if json.loads((out / (MEMBER + ".request.json")).read_bytes()) != xc.extract_request():
        raise ValueError(f"{MEMBER}.request.json is not the dense request plus the added sections")
    libs = {lib["name"]: lib["sha256"] for lib in env["corner_section_libs"]}
    added = info["model_sections_added"]
    for name, digest in added.items():
        if name.endswith(".lib") and libs.get(name) != digest:
            raise ValueError(f"{MEMBER}: runner section library {name} is not the pinned {digest}")
    loaded = [o["sha256"] for o in env.get("osdi_preload_runner_resolved") or []]
    if loaded != [added["osdi_sha256"]]:
        raise ValueError(f"{MEMBER}: runner preloaded {loaded}, expected r3_cmc.osdi {added['osdi_sha256']}")
    receipt = json.loads((out / RECEIPT).read_bytes())
    remote = env.get("remote") or {}
    if (receipt["job_id"] != remote.get("job_id") or receipt["netlist_sha256"] != deck["sha256"]
            or receipt["netlist_closure"] != [{"sha256": subckt["sha256"]}] or receipt["state"] != "done"):
        raise ValueError(f"{RECEIPT}: does not describe the reported job, deck and subcircuit")


def load_schematic(schematic):
    """The schematic record's dense report and the TX pulses, verified as its replay_f4.py verifies them."""
    reports, points, pins = {}, {}, {}
    for member in f4.MEMBERS:
        request_points, snapshot, digest = f4.verify_request(member, TX_SOURCE)
        if member == DENSE:
            request = bench / (member + ".request.json")
            if f4.rc.sha(request) != digest:
                raise ValueError("Local dense AC request differs from the verified request")
            raw = schematic / (member + ".report.json")
        else:
            request, raw = TX_SOURCE / snapshot, TX_SOURCE / "members" / member / "report.json"
        pins[str(request.relative_to(repo))], pins[str(raw.relative_to(repo))] = digest, f4.rc.sha(raw)
        reports[member], points[member] = json.loads(raw.read_bytes()), request_points
        f4.verify_deck(member, reports[member])
    return reports, points, pins


def response_diff(sch, ext):
    """Gain (dB) and phase (deg) differences, extracted minus schematic, at the 23 sweep frequencies."""
    return 20.0 * np.log10(np.abs(ext) / np.abs(sch)), np.degrees(np.angle(ext * np.conj(sch)))


def code_diff(sch, ext):
    """One corner and code: the sweep differences and the figures R10 reads."""
    if sch["H"] is None or ext["H"] is None:
        return None
    gain, phase = response_diff(sch["H"], ext["H"])
    g, p = np.abs(gain), np.abs(phase)
    vdb = max(abs(20.0 * math.log10(abs(h["H"][i])) - h[key]) for h in (sch, ext) for i, key in ((I01, "g01"), (I5, "g5")))
    return dict(gain_db=gain.tolist(), phase_deg=phase.tolist(),
                g0p1g_db=ext["g01"] - sch["g01"], g5g_db=ext["g5"] - sch["g5"], peaking_db=ext["peak"] - sch["peak"],
                max_abs_gain_db=float(g.max()), max_abs_gain_at_ghz=FREQ_GHZ[int(g.argmax())],
                max_abs_phase_deg=float(p.max()), max_abs_phase_at_ghz=FREQ_GHZ[int(p.argmax())],
                vdb_agreement_db=float(vdb))


def composed_row(comb):
    """The F4 figures issue #484 asks for, per corner."""
    return dict(best=comb["best"], isi=comb["isi"], isi_ctle_code0=comb["isi_ffe_only"], cursor_v=comb["cursor_v"],
                ctle_helps=f4.ctle_helps(comb), pairs=comb["pairs"])


def extrema(diffs):
    """Where over (corner, code, frequency) the gain and phase differences are largest."""
    out = {}
    for key in ("max_abs_gain_db", "max_abs_phase_deg"):
        cid, code, d = max(diffs, key=lambda t: t[2][key])
        out[key] = dict(value=d[key], corner=cid, code=int(code), at_ghz=d[key.rsplit("_", 1)[0] + "_at_ghz"])
    return out


def replay_matches(actual, archived):
    """Require identical structure, input pins and decisions, allowing float roundoff."""
    if type(actual) is not type(archived):
        return False
    if isinstance(actual, dict):
        return actual.keys() == archived.keys() and all(replay_matches(v, archived[k]) for k, v in actual.items())
    if isinstance(actual, list):
        return len(actual) == len(archived) and all(replay_matches(a, b) for a, b in zip(actual, archived))
    if isinstance(actual, float):
        return math.isclose(actual, archived, rel_tol=0, abs_tol=REPLAY_TOL)
    return actual == archived


def build(out, schematic=SCHEMATIC_RECORD):
    out = pathlib.Path(out).resolve()
    info = json.loads((out / xc.INFO).read_bytes())
    report = json.loads((out / (MEMBER + ".report.json")).read_bytes())
    verify_extracted(out, info, report)
    reports, points, pins = load_schematic(schematic)
    reports[MEMBER], points[MEMBER] = report, set(f4.GRID)
    for name in (MEMBER + ".report.json", RECEIPT, xc.INFO, xc.RAW, xc.LOG, xc.SUBCKT, xc.DECK, MEMBER + ".request.json"):
        pins[str((out / name).relative_to(repo))] = f4.rc.sha(out / name)

    tx, ct_sch, excluded_sch = f4.corner_data({m: reports[m] for m in f4.MEMBERS}, {m: points[m] for m in f4.MEMBERS})
    _, ct_ext, excluded_ext = f4.corner_data({MEMBER: report}, {MEMBER: points[MEMBER]})
    r10_sch, r5, comb_sch = f4.grade_corners(tx, ct_sch)
    r10_ext, _, comb_ext = f4.grade_corners(tx, ct_ext)
    sch_pins = {k: v for k, v in pins.items() if not k.startswith(out.relative_to(repo).as_posix() + "/")}
    published = dict(record=schematic.name, input_sha256=sch_pins, r10=r10_sch, r5=r5, combined=comb_sch,
                     comparison=f4.comparison(ct_sch, comb_sch, f4.load_baseline(BASELINE)))
    archived = json.loads((schematic / "f4-grade.json").read_bytes())
    if not replay_matches(published, archived):
        raise ValueError("the schematic record's f4-grade.json does not replay from the same TX pulses and report")

    corners, changes = {}, []
    missing = dict(schematic=list(excluded_sch), extracted=list(excluded_ext))
    for k in f4.GRID:
        cid = f4.cid_of(k)
        sch, ext = ct_sch.get(k), ct_ext.get(k)
        row = dict(r10=dict(schematic=r10_sch.get(cid), extracted=r10_ext.get(cid)), codes={})
        if all(row["r10"].values()):
            row["r10"]["outcome_changed"] = any(row["r10"]["schematic"][key] != row["r10"]["extracted"][key]
                                                for key in ("reasons", "complete"))
            changes += [cid] if row["r10"]["outcome_changed"] else []
        for code in range(8):
            row["codes"][str(code)] = None if sch is None or ext is None else code_diff(sch[code], ext[code])
        for side, ct, comb in (("schematic", sch, comb_sch), ("extracted", ext, comb_ext)):
            if ct is None:
                missing[side].append(f"{cid}: no completed analysis")
            else:
                missing[side] += [f"{cid}: code {c} has no complex response" for c in range(8) if ct[c]["H"] is None]
        row["composed"] = {side: composed_row(comb[cid]) if cid in comb else None
                           for side, comb in (("schematic", comb_sch), ("extracted", comb_ext))}
        corners[cid] = row

    diffs = [(cid, code, d) for cid, row in corners.items() for code, d in row["codes"].items() if d]
    ext, codes, peaking = extrema(diffs), {}, [d["peaking_db"] for _, _, d in diffs]
    for key, tag in (("gain_0p1g_db", "g0p1g_db"), ("gain_5g_db", "g5g_db")):
        values = [d[tag] for _, _, d in diffs]
        codes[key] = dict(min=min(values), max=max(values))
    material = judge(changes, ext)
    remote = report["environment"].get("remote") or {}
    summary = dict(
        corners={side: len(ct) for side, ct in (("schematic", ct_sch), ("extracted", ct_ext))}, codes=8, frequencies=len(FREQ_GHZ),
        r10_pass={side: sum(not r["reasons"] and r["complete"] for r in rows.values())
                  for side, rows in (("schematic", r10_sch), ("extracted", r10_ext))},
        r10_outcome_changes=changes, **ext, **codes, peaking_db=dict(min=min(peaking), max=max(peaking)),
        vdb_agreement_max_db=max(d["vdb_agreement_db"] for _, _, d in diffs),
        by_temperature=by_temperature(corners, info),
        ctle_helps_changes=[cid for cid, row in corners.items()
                            if (row["composed"]["schematic"] or {}).get("ctle_helps") != (row["composed"]["extracted"] or {}).get("ctle_helps")])
    grade = dict(record=out.name, schematic_record=schematic.name, input_sha256=dict(sorted(pins.items())), criteria=criteria(),
                 summary=summary, failed_or_missing=missing, material=material, corners=corners, extraction=info,
                 run=dict(job=remote.get("job_id"), status=report["status"], runner_klt_version=remote.get("runner_klt_version"),
                          klt=report["provenance"]["klt_version"], ngspice=report["environment"]["engine_version"],
                          passed=report["passed"], failed=report["failed"], errored=report["errored"],
                          diagnostics=report["diagnostic_counts"]))
    return grade


def judge(changes, ext):
    """Apply the criteria: an R10 outcome change, a gain or a phase difference beyond its limit."""
    breached = [("Gain", "max_abs_gain_db", "dB", GAIN_DB), ("Phase", "max_abs_phase_deg", "°", PHASE_DEG)]
    material = dict(r10_outcome=changes, gain=ext["max_abs_gain_db"]["value"] > GAIN_DB,
                    phase=ext["max_abs_phase_deg"]["value"] > PHASE_DEG)
    reasons = [f"R10 outcome changed at {len(changes)} corner(s)"] if changes else []
    reasons += [f"{name} difference {ext[key]['value']:.3f} {unit} exceeds {limit} at {ext[key]['corner']} code {ext[key]['code']}"
                for name, key, unit, limit in breached if material[name.lower()]]
    material.update(verdict="material" if reasons else "not material", reasons=reasons)
    return material


def by_temperature(corners, info):
    """Per temperature: the rsil coefficient's effect on its own resistance, and the simulated code-0 LF gain shift."""
    tc = info["model_sections_added"]["resistor_models"]["temperature_coefficients"]["rsil"]
    out = {}
    for temp in gen_f4.TEMPERATURE_C:
        values = [row["codes"]["0"]["g0p1g_db"] for cid, row in corners.items() if f4.GRID_ID[cid][2] == temp and row["codes"]["0"]]
        sweep = [d for cid, row in corners.items() if f4.GRID_ID[cid][2] == temp for d in row["codes"].values() if d]
        dt = temp - 27.0
        out[str(temp)] = dict(rsil_resistance_shift_db=20.0 * math.log10(1.0 + tc["tc1_per_c"] * dt + tc["tc2_per_c2"] * dt * dt),
                              measured_c0_gain_0p1g_db=[min(values), max(values)] if values else None,
                              max_abs_gain_db=max(d["max_abs_gain_db"] for d in sweep),
                              max_abs_phase_deg=max(d["max_abs_phase_deg"] for d in sweep))
    return out


def fmt(x, spec="{:+.3f}", none="n/a"):
    return none if x is None else spec.format(x)


def pair(row):
    return "FFE %d / CTLE %d" % tuple(row["best"]) if row and row["best"] else "none"


def render(grade):
    s, m, info, run = grade["summary"], grade["material"], grade["extraction"], grade["run"]
    census, ext, src, sim = info["census"], info["extractor"], info["source_gds"], info["simulator_input"]
    raw = info["raw_extraction"]
    added, g, p = info["model_sections_added"], s["max_abs_gain_db"], s["max_abs_phase_deg"]
    missing = "; ".join(f"{side}: {', '.join(why)}" for side, why in grade["failed_or_missing"].items() if why)
    w = ["# Extracted CTLE AC response against the schematic", "",
         "**Simulated, never measured; not a signoff.** R10 is a PROPOSED row of `spec/target-spec.md` (issue #2, not "
         "ratified), graded here with the F4 rules of `sim/bench/make_record_f4.py`. This record puts the drawn devices and "
         "extracted connectivity of the routed `ctle` leaf into the F4 CTLE AC bench and compares the result with the "
         f"schematic record [`{grade['schematic_record']}`](../{grade['schematic_record']}/record.md), which it leaves "
         "unchanged.", ""]
    nom = s["by_temperature"]["27"]
    changed = [grade["corners"][cid]["r10"]["extracted"] for cid in s["r10_outcome_changes"]]
    if changed and all(r["reasons"] and all(x.startswith("c0 ") for x in r["reasons"]) for r in changed):
        outcome = (f"{len(changed)} corners change their R10 outcome, each on the code-0 peaking limit only "
                   f"({min(r['peaking'][0] for r in changed):.2f} to {max(r['peaking'][0] for r in changed):.2f} dB)")
    else:
        outcome = f"{len(changed)} corners change their R10 outcome ({'; '.join(sorted({x for r in changed for x in r['reasons']}))})"
    w += [f"**The change is {m['verdict']}.** At 27 °C the two responses agree within {nom['max_abs_gain_db']:.2f} dB and "
          f"{nom['max_abs_phase_deg']:.1f}° at every code and frequency. At −40 °C and 125 °C the peaking moves by "
          f"{s['peaking_db']['min']:+.2f} to {s['peaking_db']['max']:+.2f} dB, {outcome}, and the CTLE-contributes verdict of "
          f"the composed response changes at {len(s['ctle_helps_changes'])} corners. Section [Materiality](#materiality) "
          "states the criteria.", ""]
    w += ["## Source, extractor and simulator input", "",
          f"- Leaf: `{src['path']}`, SHA-256 `{src['sha256']}` (the `0f02c15` layout of PR #486).",
          f"- Extractor: IHP-Open-PDK {ext['release']} `run_lvs.py {' '.join(ext['args'])}`, {ext['klayout_version']}; "
          f"`run_lvs.py` SHA-256 `{ext['run_lvs_sha256']}`, deck `sg13g2.lvs` "
          f"`{ext['lvs_deck_sha256']}`. Raw extraction [{raw['path']}]({raw['path']})"
          f" `{raw['sha256']}`, whose `.SUBCKT ctle` has an empty port list; runner log "
          f"[{raw['log']}]({raw['log']})." + (" " + raw["log_note"] if "log_note" in raw else ""),
          f"- Interconnect parasitics: {ext['interconnect_parasitics']}. The drawn `rsil` and `rppd` "
          "subcircuits carry their own end resistance and substrate capacitance (`rz`, `ca`, `cp` of `r3_cmc`), which the "
          "schematic's ideal resistors do not; the HBT and MIM cards are the schematic's models.",
          f"- Simulator adapter [{sim['subckt']['path']}]({sim['subckt']['path']}) `{sim['subckt']['sha256']}`: "
          f"`{info['card_map']}`.",
          f"- Deck [{sim['deck']['path']}]({sim['deck']['path']}) `{sim['deck']['sha256']}`: `{sim['deck']['base']}` with "
          f"`{sim['deck']['change']}`; excitation, bias, controls, load and frequency samples are the dense bench's.",
          f"- Request [{sim['request']['path']}]({sim['request']['path']}) `{sim['request']['sha256']}`: "
          f"`{sim['request']['base']}` with {sim['request']['change']}.",
          f"- Model sections added for the extracted devices: `cornerRES.lib` `res_typ`/`res_bcs`/`res_wcs` ganged to "
          f"`hbt_typ`/`hbt_bcs`/`hbt_wcs` as `spec/target-spec.md` proposes (SHA-256 `{added['cornerRES.lib']}`), and the "
          f"`r3_cmc.osdi` preload the resistor models need (`{added['osdi_sha256']}`). The HBT, CAP and DIO sections are "
          "the dense request's.",
          f"- Run: `klt sim --backend batch --wait-for-capacity 600`, klt {run['klt']} job `{run['job']}` on runner klt "
          f"{run['runner_klt_version']}, ngspice {run['ngspice']}. Status **{run['status']}**: {run['passed']} of "
          f"{s['corners']['extracted']} corners pass, {run['failed']} fail, {run['errored']} error; "
          f"{run['diagnostics']['by_severity'].get('info', 0)} info diagnostics ({', '.join(run['diagnostics']['by_code'])}). "
          f"Report: [{MEMBER}.report.json]({MEMBER}.report.json).", ""]

    w += ["## Device accounting", "",
          f"The adapter accounts for every card: {len(census['ports'])} ports bound to the schematic's port order "
          f"({', '.join(f'`{q}`' for q in census['ports'])}), {census['nets']['extracted']} nets "
          f"({census['nets']['internal']} internal), {census['hbts']['groups']} HBT terminal groups with "
          f"{census['hbts']['fingers']} unit fingers against the 22 schematic HBTs and their `Nx`, "
          f"{census['resistors']['count']} resistors and {census['mims']['count']} MIMs. The foundry reports one `Nx=1` "
          "card per drawn finger, so a schematic `Nx=n` instance appears as `n` parallel unit devices.", "",
          "| HBT | C / B / E / substrate | schematic Nx | extracted fingers | cards |", "|---|---|---:|---:|---|"]
    for r in census["hbts"]["instances"]:
        w.append(f"| {r['schematic']} | {r['c']} / {r['b']} / {r['e']} / {r['sub']} | {r['nx']} | {r['fingers']} | "
                 f"{', '.join(r['cards'][:2])}{'…' if len(r['cards']) > 2 else ''} |")
    w += ["", "| Resistor | nets | schematic (Ω) | model | w × l | extracted |", "|---|---|---:|---|---|---|"]
    for r in census["resistors"]["instances"]:
        w.append(f"| {r['schematic']} | {r['nets'][0]} – {r['nets'][1]} | {r['ohm']:g} | {r['model']} | "
                 f"{r['params']['w']} × {r['params']['l']} | {r['extracted']} |")
    w += ["", "| MIM | nets | model | w × l | extracted |", "|---|---|---|---|---|"]
    for r in census["mims"]["instances"]:
        w.append(f"| {r['schematic']} | {r['nets'][0]} – {r['nets'][1]} | {r['model']} | "
                 f"{r['params']['w']} × {r['params']['l']} | {r['extracted']} |")
    w += ["", f"Every resistor substrate is `{xc.SUBSTRATE}`. [extraction.json](extraction.json) carries the census and "
          "every hash.", ""]

    w += ["## R10 grades", ""]
    w += [f"- {f4.verdict('R10 on the schematic', r10_rows(grade, 'schematic'))}",
          f"- {f4.verdict('R10 on the extracted cell', r10_rows(grade, 'extracted'))}", "",
          f"Outcome changes: {len(s['r10_outcome_changes'])} corner(s)"
          f"{': ' + ', '.join(s['r10_outcome_changes']) if s['r10_outcome_changes'] else ''}. Each cell below is the "
          "extracted peaking minus the schematic peaking at that code (dB), from the 0.1 and 5 GHz `vdb` measurements "
          "the rule reads.", "",
          "| corner | c0 | c1 | c2 | c3 | c4 | c5 | c6 | c7 | schematic grade | extracted grade |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|"]
    for cid, row in grade["corners"].items():
        peaks = [fmt(row["codes"][str(c)]["peaking_db"] if row["codes"][str(c)] else None) for c in range(8)]
        grades = ["; ".join(row["r10"][side]["reasons"]) or "ok" if row["r10"][side] else "not graded" for side in SIDES]
        w.append(f"| {cid} | {' | '.join(peaks)} | {grades[0]} | {grades[1]} |")
    w += ["", f"Failed or missing runs: {missing or 'none'}.", ""]

    w += ["## Gain and phase differences", "",
          f"Extracted minus schematic over {s['codes']} codes at {s['corners']['extracted']} corners on the "
          f"{s['frequencies']} dense frequencies from 10 MHz to 15 GHz. The 0.1 and 5 GHz gains and the peaking are "
          "`vdb` differences; the extrema range over all codes and frequencies of the complex response. "
          f"`20 log10|H|` agrees with `vdb` at the two R10 frequencies to within {s['vdb_agreement_max_db']:.1e} dB.", "",
          "| corner | c0 Δ0.1 GHz | c0 Δ5 GHz | c0 Δpeaking | c7 Δ0.1 GHz | c7 Δ5 GHz | c7 Δpeaking | max |Δgain| dB (code, GHz) | max |Δphase| ° (code, GHz) |",
          "|---|---:|---:|---:|---:|---:|---:|---|---|"]
    for cid, row in grade["corners"].items():
        c = {k: d for k, d in row["codes"].items() if d}
        if not c:
            w.append(f"| {cid} | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |")
            continue
        g_ = max(c, key=lambda code: c[code]["max_abs_gain_db"])
        p_ = max(c, key=lambda code: c[code]["max_abs_phase_deg"])
        c0, c7 = c.get("0"), c.get("7")
        w.append(f"| {cid} | {fmt(c0 and c0['g0p1g_db'])} | {fmt(c0 and c0['g5g_db'])} | {fmt(c0 and c0['peaking_db'])} | "
                 f"{fmt(c7 and c7['g0p1g_db'])} | {fmt(c7 and c7['g5g_db'])} | {fmt(c7 and c7['peaking_db'])} | "
                 f"{c[g_]['max_abs_gain_db']:.3f} (c{g_}, {c[g_]['max_abs_gain_at_ghz']:g}) | "
                 f"{c[p_]['max_abs_phase_deg']:.3f} (c{p_}, {c[p_]['max_abs_phase_at_ghz']:g}) |")
    w += ["", f"Largest gain difference {g['value']:.3f} dB at {g['corner']} code {g['code']}, {g['at_ghz']:g} GHz; largest "
          f"phase difference {p['value']:.3f}° at {p['corner']} code {p['code']}, {p['at_ghz']:g} GHz. Over all corners and "
          f"codes the 0.1 GHz gain moves {s['gain_0p1g_db']['min']:+.3f} to {s['gain_0p1g_db']['max']:+.3f} dB, the 5 GHz "
          f"gain {s['gain_5g_db']['min']:+.3f} to {s['gain_5g_db']['max']:+.3f} dB and the peaking "
          f"{s['peaking_db']['min']:+.3f} to {s['peaking_db']['max']:+.3f} dB. Per-code, per-frequency arrays are in "
          "[comparison.json](comparison.json).", ""]
    rsil = info["model_sections_added"]["resistor_models"]["temperature_coefficients"]
    cold, nom, hot = (s["by_temperature"][t] for t in ("-40", "27", "125"))
    w += ["The differences follow temperature, not process or supply. The `rsil` model carries a first-order "
          f"temperature coefficient of {rsil['rsil']['tc1_per_c'] * 1e6:.0f} ppm/°C that the schematic's ideal resistors "
          "do not; on its own resistance that is "
          f"{cold['rsil_resistance_shift_db']:+.2f} dB at −40 °C and {hot['rsil_resistance_shift_db']:+.2f} dB at 125 °C. "
          "The simulated code-0 gain at 0.1 GHz moves "
          f"{cold['measured_c0_gain_0p1g_db'][0]:+.2f} to {cold['measured_c0_gain_0p1g_db'][1]:+.2f} dB over the nine "
          f"corners at −40 °C and {hot['measured_c0_gain_0p1g_db'][0]:+.2f} to {hot['measured_c0_gain_0p1g_db'][1]:+.2f} dB "
          f"at 125 °C, against {nom['measured_c0_gain_0p1g_db'][0]:+.2f} to {nom['measured_c0_gain_0p1g_db'][1]:+.2f} dB at "
          "27 °C, where the coefficient does not act and the two responses differ only by the drawn devices' own effects. "
          "The 60 Ω loads, the 62.86 Ω flat-pair returns and the 110 Ω code-2 returns are `rsil`; the 300 Ω input-pair "
          f"returns, the 450 Ω bias returns and the 440 Ω and 220 Ω returns are `rppd` "
          f"({rsil['rppd']['tc1_per_c'] * 1e6:.0f} ppm/°C). A colder `rsil` lowers the flat gain through the loads and "
          "raises the boost through the flat pair's return, so the peaking rises while the gain falls; a warmer one "
          "does the reverse.", ""]

    c = grade["criteria"]
    w += ["## Materiality", "", "The criteria were fixed before the sweep was run:", "",
          f"- {c['r10_outcome']}.", f"- Gain: {c['gain_rule']} ({c['gain_db']} dB). {c['gain_basis']}.",
          f"- Phase: {c['phase_rule']} ({c['phase_deg']}°). {c['phase_basis']}.", f"- {c['composed']}.", "",
          f"**Verdict: {m['verdict']}.** "
          + ("; ".join(m["reasons"]) + "." if m["reasons"] else
             f"No R10 outcome changed, the largest gain difference is {g['value']:.3f} dB and the largest phase difference "
             f"is {p['value']:.3f}°, both inside the criteria."), ""]

    w += ["## Composed CH-A response", "",
          "Both CTLE responses composed with the same archived TX pulses "
          f"([`{TX_SOURCE.name}`](../../../bench/records/{TX_SOURCE.name}/record.md)) through CH-A by the F4 grader. The "
          "recomputed schematic grade matches `f4-grade.json` with exact input hashes and decisions. "
          f"Replay allows an absolute difference of {REPLAY_TOL:g} in floating-point values for CPU rounding. "
          "ISI is the sum of absolute "
          "off-cursor amplitudes over the main cursor; CTLE-0 ISI is the least ISI of any pair with CTLE code 0.", "",
          "| corner | best pair (sch / ext) | residual ISI (sch / ext) | CTLE-0 ISI (sch / ext) | main cursor mV (sch / ext) |",
          "|---|---|---:|---:|---:|"]
    for cid, row in grade["corners"].items():
        a, b = row["composed"]["schematic"], row["composed"]["extracted"]
        if a is None or b is None or a["isi"] is None or b["isi"] is None:
            w.append(f"| {cid} | n/a | n/a | n/a | n/a |")
            continue
        w.append(f"| {cid} | {pair(a)} / {pair(b)} | {a['isi']:.4f} / {b['isi']:.4f} | "
                 f"{a['isi_ctle_code0']:.4f} / {b['isi_ctle_code0']:.4f} | "
                 f"{1e3 * a['cursor_v']:.3f} / {1e3 * b['cursor_v']:.3f} |")
    changes = s["ctle_helps_changes"]
    w += ["", "The CTLE-contributes verdict (the least-ISI pair uses a nonzero code and beats every CTLE-code-0 pair) is "
          f"{'unchanged at all corners' if not changes else 'different at ' + ', '.join(changes)}. Every corner with a "
          "composed response carries 32 pairs on both sides.", ""]

    w += ["## Reproduction", "",
          "At a revision carrying `sim/bench/extract_ctle.py`, source `scripts/env.sh` after provisioning the pinned PDK "
          "and OSDI models, then from the repository root:", "", "```bash",
          "out=$(mktemp -d)",
          f".venv/bin/python -I sim/bench/extract_ctle.py --gds {src['path']} --out \"$out\"",
          f"(cd \"$out\" && klt sim --backend batch --wait-for-capacity 600 --format json \\",
          f"    --report-out \"$out/{MEMBER}.report.json\" {MEMBER}.request.json 2> \"$out/{MEMBER}.stderr.txt\")",
          f"mv \"$out/.klt/sim/batch-receipt.json\" \"$out/{RECEIPT}\" && rmdir \"$out/.klt/sim\" \"$out/.klt\"",
          "python3 -I sim/bench/compare_f4_extracted.py \"$out\"", "```", "",
          f"`{pathlib.Path(__file__).name}` verifies an existing record instead of rewriting it, and "
          "[replay.py](replay.py) in this directory runs it on this record. The extraction step needs `PDK_ROOT`; the "
          "comparison replays from the archived files without it.", ""]
    return "\n".join(w)


def r10_rows(grade, side):
    """make_record_f4's row shape for one side, for its verdict() renderer."""
    return {cid: row["r10"][side] for cid, row in grade["corners"].items() if row["r10"][side]}


def verify_existing(path, content):
    """A surviving output must equal the recomputed one, or (record.md) carry only a dated Erratum after it."""
    existing, expected = path.read_bytes(), content.encode("utf-8")
    suffix = existing[len(expected):] if existing.startswith(expected) else b""
    if existing == expected or path.name == RECORD and re.match(rb"\s*(?:#+ *)?Erratum *\(?\d{4}-\d{2}-\d{2}\b", suffix):
        return
    if path.name == COMPARISON and replay_matches(json.loads(content), json.loads(existing)):
        return
    raise ValueError(f"{path.name} disagrees with the current inputs. Records are append-only.")


def publish(out, outputs):
    """Verify every surviving output, then create the missing ones exclusively."""
    for name, content in outputs.items():
        if os.path.lexists(out / name):
            verify_existing(out / name, content)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        stage = pathlib.Path(tmp)
        for name, content in outputs.items():
            (stage / name).write_bytes(content.encode("utf-8"))
            try:
                os.link(stage / name, out / name)
            except FileExistsError:
                verify_existing(out / name, content)


def main(out, schematic=SCHEMATIC_RECORD):
    out = pathlib.Path(out).resolve()
    if all(os.path.lexists(out / name) for name in (COMPARISON, RECORD)):
        raise FileExistsError(f"{out}: both outputs already exist. Records are append-only.")
    grade = build(out, schematic)
    publish(out, {COMPARISON: f4.grade_json(grade), RECORD: render(grade)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("record", type=pathlib.Path, help="the extraction record directory")
    parser.add_argument("--schematic", type=pathlib.Path, default=SCHEMATIC_RECORD, help="the schematic CTLE record")
    args = parser.parse_args()
    main(args.record, args.schematic.resolve())
