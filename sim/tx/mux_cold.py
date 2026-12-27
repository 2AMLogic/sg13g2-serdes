"""Generate the single-corner swing transient or a fixed-drive A/B bench for #336.

python3 -I sim/tx/mux_cold.py <output-directory> {sweep,control,w6,w4,w2} [--pvt]
Each swing plateau lasts 10 ns. Grade both polarities in each of its last 20 cycles.
The full-PVT comparison uses the fixed 0.4 Vpp drive and the batch backend.
`control` is the production cell; `w<N>` sets both XMN2 widths to N um whatever the
production value is. The archived records under sim/tx/records/ ran when production
was 8 um (generator commit 4dd9cdc); reproduce them from their saved decks.
"""

import argparse
import re
import sys
from itertools import pairwise
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_tb as tb

SWINGS_MV = range(400, 801, 10)
TARGET = 0.033  # 10% amplitude margin over each existing +/-30 mV crossing


def stepped_clock():
    # Change amplitude across 1 ps at each plateau boundary, with 6 ns to settle.
    points = [f"0 {SWINGS_MV[0] / 1000:g}"]
    for i, (old, new) in enumerate(pairwise(SWINGS_MV), 1):
        points += [f"{10 * i}n {old / 1000:g}", f"{10000 * i + 1}p {new / 1000:g}"]
    return [
        "Vcarrier carrier 0 pulse(-0.5 0.5 0 20p 20p 80p 200p)",
        f"Vampl ampl 0 pwl({' '.join(points)})",
        "Bckp ckp 0 V='0.6+v(ampl)*v(carrier)'",
        "Bckn ckn 0 V='0.6-v(ampl)*v(carrier)'",
    ]


def replace_one(deck, original, replacement):
    if deck.count(original) != 1:
        raise ValueError(f"Recheck the probe against the mux netlist: {original}")
    return deck.replace(original, replacement)


def inputs(tag, full_pvt, swing_mv=400):
    if swing_mv <= 0:
        raise ValueError("Clock swing must be positive")
    if swing_mv != 400 and (tag != "control" or full_pvt):
        raise ValueError(
            "Use a fixed swing override only with the single-corner control"
        )
    sweep = tag == "sweep"
    if full_pvt and tag not in ("control", "w6"):
        raise ValueError("The PVT comparison is control vs w6 at 0.4 Vpp per side")
    deck = tb.mux_deck(
        swing_mv / 1000, clock_sources=stepped_clock() if sweep else None
    )
    for side in "ab":
        # A zero-volt ammeter measures the tail source current into its degeneration resistor.
        source = f"XRs{side} s{side} vss vss"
        deck = replace_one(
            deck,
            source,
            f"Vtail{side} s{side} src{side} 0\nXRs{side} src{side} vss vss",
        )
        if tag.startswith("w"):
            deck, n = re.subn(rf"(XMN2{side} sq{side} mid{side} vss vss sg13_lv_nmos w=)\S+ ",
                              rf"\g<1>{tag[1:]}u ", deck)
            if n != 1:
                raise ValueError(f"Recheck the probe against the mux netlist: XMN2{side}")

    stem = tag if swing_mv == 400 else f"{tag}_{swing_mv}"
    req = tb.mos_request("mux2to1_cml", stem + ".sp")
    if full_pvt:
        req["backend"] = "batch"
    else:
        cold = next(p for p in req["corners"]["process"] if p["name"] == "ss_wcs")
        req["corners"] = {
            "process": [cold],
            "supply_v": {"vdd": [1.08]},
            "temperature_c": [-40],
        }

    if sweep:
        # Each plateau is part of one continuous transient at one PVT corner.
        # Crossings from the default fixed-swing timing cards do not grade this stimulus.
        req["measurements"] = []
        req["analysis"]["args"] = f"2p {10 * len(SWINGS_MV)}n"
        req["options"]["timeout_s"] = 1200
    else:
        for m in req["measurements"]:
            if m["name"].startswith("vce_max_mux_"):
                m["limits"] = {"max": 1.4}

    for i, mv in enumerate(SWINGS_MV if sweep else [swing_mv]):
        start = i * 10000 + 6000  # ps
        for cycle in range(20):
            t = start + cycle * 200
            window = f"from={t}p to={t + 200}p"
            for fn, limits in (("max", {"min": TARGET}), ("min", {"max": -TARGET})):
                name = f"sw{mv}_{fn}_{cycle:02}"
                m = tb.mos_mm(name, f".meas tran {name} {fn} v(vd) {window}")
                m["limits"] = limits
                req["measurements"].append(m)
        for side, collector in (("a", "mn"), ("b", "mp")):
            for signal, expr, unit, fn in (
                ("gate_lo", f"v(xmux.sq{side})", "V", "min"),
                ("gate_hi", f"v(xmux.sq{side})", "V", "max"),
                ("tail_avg", f"i(v.xmux.vtail{side})", "A", "avg"),
                ("tail_hi", f"i(v.xmux.vtail{side})", "A", "max"),
                ("vce_lo", f"par('v({collector})-v(xmux.e{side})')", "V", "min"),
            ):
                name = f"sw{mv}_{side}_{signal}"
                card = f".meas tran {name} {fn} {expr} from={start}p to={start + 4000}p"
                req["measurements"].append(tb.mos_mm(name, card, unit))
    return stem, deck, req


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("tag", choices=["sweep", "control", "w6", "w4", "w2"])
    parser.add_argument("--pvt", action="store_true")
    parser.add_argument(
        "--swing-mv",
        type=int,
        default=400,
        help="fixed per-side mVpp for a bracket check",
    )
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    tb.write_pair(args.out, *inputs(args.tag, args.pvt, args.swing_mv))
