#!/usr/bin/env python3
"""R9 before/after comparison of the pad benches across a CTLE change (issue #485).

    python3 -I sim/rx/tools/compare_r9.py <old pad_ac> <new pad_ac> <old r9_sdd11> <new r9_sdd11> --output PATH

Each argument is a `klt sim` report. The two decks (`sim/rx/pad_ac.sp`, `sim/rx/r9_sdd11.sp`) must
carry the same SHA-256 in the old and the new report and cover the same corners, so every difference
is the included CTLE's. Writes a markdown table: |Zdiff| at 0.1 and 5 GHz per corner (pad_ac, the
reciprocal of the reported differential current under a 1 V drive) and the worst SDD11 through 5 GHz
per corner and resistor row (r9_sdd11), with the count of cases inside the R9 target of -10 dB.
Refuses to overwrite an existing output. Simulated, never measured.
"""
import argparse
import json
import math
import pathlib
import sys

TARGET_DB = -10.0


def load(path):
    report = json.loads(pathlib.Path(path).read_text())
    if not isinstance(report, dict) or not isinstance(report.get("corners"), list):
        sys.exit(f"compare_r9: {path} is not a klt sim corner report")
    return report


def deck(report, label):
    closure = (report.get("environment") or {}).get("netlist_closure") or []
    decks = sorted((e.get("path"), e.get("sha256")) for e in closure if isinstance(e, dict) and e.get("path", "").startswith("sim/rx/"))
    if len(decks) != 1:
        sys.exit(f"compare_r9: {label} names {len(decks)} sim/rx decks in its closure, expected one")
    return decks[0]


def corners(report, names):
    out = {}
    for c in report["corners"]:
        values = {m["name"]: m.get("value") for m in c.get("measurements", [])}
        if any(values.get(n) is None for n in names):
            sys.exit(f"compare_r9: {c.get('corner_id')} lacks a value for {names}")
        out[c["corner_id"]] = values
    return out


def compare(old_report, new_report, names, label):
    old_deck, new_deck = deck(old_report, "old"), deck(new_report, "new")
    if old_deck != new_deck:
        sys.exit(f"compare_r9: {label}: the deck changed ({old_deck} -> {new_deck}); the difference would not be the CTLE's")
    old, new = corners(old_report, names), corners(new_report, names)
    if set(old) != set(new):
        sys.exit(f"compare_r9: {label}: corner sets differ ({len(old)} vs {len(new)} corners)")
    return {cid: {n: (old[cid][n], new[cid][n]) for n in names} for cid in sorted(old)}, new_deck


def impedance(current):
    return math.inf if current == 0 else 1.0 / abs(current)


def render(pad, sdd, decks):
    pad_old, pad_new = (sorted(impedance(p["pad_idiff_5g_a"][k]) for p in pad.values()) for k in (0, 1))
    z5 = [impedance(p["pad_idiff_5g_a"][1]) for p in pad.values()]
    worst5 = min(pad, key=lambda c: impedance(pad[c]["pad_idiff_5g_a"][1]))
    best5 = max(pad, key=lambda c: impedance(pad[c]["pad_idiff_5g_a"][1]))
    met = {k: sum(1 for s in sdd.values() if s["r9_sdd11_max_to_5g_db"][k] <= TARGET_DB) for k in (0, 1)}
    worst = {k: max(sdd.items(), key=lambda kv: kv[1]["r9_sdd11_max_to_5g_db"][k]) for k in (0, 1)}   # least return loss
    L = ["# R9 pad benches across the CTLE re-size: pre-#475 records against the revised circuit", "",
         "**Simulated, never measured.** Same decks, same corners, same PDK; only the included "
         "`design/rx/netlists/ctle.spice` differs between the two columns. |Zdiff| is the reciprocal of the "
         "reported differential current under the 1 V AC drive (`pad_ac`); SDD11 is from the 100 ohm "
         f"differential port with the four ideal pad resistors scaled by the row (`r9_sdd11`). The R9 target of "
         f"{TARGET_DB:g} dB through 5 GHz is the PROPOSED row, not ratified.", "",
         f"- Decks: `{decks['pad_ac'][0]}` sha256 `{decks['pad_ac'][1]}`; `{decks['r9_sdd11'][0]}` sha256 `{decks['r9_sdd11'][1]}`.",
         f"- CTLE include sha256: {decks['ctle_old']} (pre-#475 records) -> {decks['ctle_new']} (revised).",
         f"- `pad_ac`, |Zdiff| at 5 GHz over {len(pad)} corners: "
         f"{pad_old[0]:.3f}-{pad_old[-1]:.3f} ohm -> {pad_new[0]:.3f}-{pad_new[-1]:.3f} ohm; "
         f"the revised minimum is {worst5} and the revised maximum {best5}.",
         f"- `r9_sdd11`, cases inside the -10 dB target through 5 GHz: {met[0]}/{len(sdd)} -> {met[1]}/{len(sdd)}; "
         f"worst {worst[0][1]['r9_sdd11_max_to_5g_db'][0]:.3f} dB ({worst[0][0]}) -> "
         f"{worst[1][1]['r9_sdd11_max_to_5g_db'][1]:.3f} dB ({worst[1][0]}).",
         "", "## pad_ac: |Zdiff| in ohm, pre-#475 -> revised", "",
         "| corner | 0.1 GHz | 5 GHz |", "|---|---|---|"]
    L += [f"| {cid} | {impedance(p['pad_idiff_0p1g_a'][0]):.3f} -> {impedance(p['pad_idiff_0p1g_a'][1]):.3f} | "
          f"{impedance(p['pad_idiff_5g_a'][0]):.3f} -> {impedance(p['pad_idiff_5g_a'][1]):.3f} |" for cid, p in pad.items()]
    L += ["", "## r9_sdd11: worst SDD11 through 5 GHz in dB, pre-#475 -> revised", "",
          "| corner and resistor row | max SDD11 to 5 GHz | SDD11 at 5 GHz |", "|---|---|---|"]
    L += [f"| {cid} | {s['r9_sdd11_max_to_5g_db'][0]:.3f} -> {s['r9_sdd11_max_to_5g_db'][1]:.3f} | "
          f"{s['r9_sdd11_5g_db'][0]:.3f} -> {s['r9_sdd11_5g_db'][1]:.3f} |" for cid, s in sdd.items()]
    L.append(f"| **all cases inside -10 dB** | **{met[0]}/{len(sdd)} -> {met[1]}/{len(sdd)}** | |")
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("old_pad_ac")
    ap.add_argument("new_pad_ac")
    ap.add_argument("old_r9_sdd11")
    ap.add_argument("new_r9_sdd11")
    ap.add_argument("--output", type=pathlib.Path, required=True)
    args = ap.parse_args(argv)
    pad_names = ("pad_idiff_0p1g_a", "pad_idiff_5g_a")
    sdd_names = ("r9_sdd11_max_to_5g_db", "r9_sdd11_5g_db")
    reports = {k: load(p) for k, p in (("old_pad", args.old_pad_ac), ("new_pad", args.new_pad_ac),
                                      ("old_sdd", args.old_r9_sdd11), ("new_sdd", args.new_r9_sdd11))}
    pad, pad_deck = compare(reports["old_pad"], reports["new_pad"], pad_names, "pad_ac")
    sdd, sdd_deck = compare(reports["old_sdd"], reports["new_sdd"], sdd_names, "r9_sdd11")

    def ctle(report):
        closure = report.get("environment", {}).get("netlist_closure", [])
        return next((e.get("sha256") for e in closure if e.get("path") == "design/rx/netlists/ctle.spice"), "unknown")

    text = render(pad, sdd, {"pad_ac": pad_deck, "r9_sdd11": sdd_deck,
                             "ctle_old": ctle(reports["old_pad"]), "ctle_new": ctle(reports["new_pad"])})
    try:
        with args.output.open("x") as out:
            out.write(text)
    except FileExistsError:
        sys.exit(f"compare_r9: {args.output} already exists; records are append-only")
    return 0


if __name__ == "__main__":
    sys.exit(main())
