"""Write the fixed-drive, high-supply mux collector transients of issues #338 and #249.

One case (issue #338, the record sim/tx/records/20261204-092628-09ffe70-mux-r3-swing):

    python3 -I sim/tx/mux_r3_swing.py OUT PROCESS TEMP_C SWING_MV SETTING

The issue #249 regression set, every drive of SAMPLES at every setting (21 requests):

    python3 -I sim/tx/mux_r3_swing.py OUT [--netlists DIR]

`--netlists DIR` inlines bias, predriver and mux2to1_cml from DIR instead of
design/tx/netlists/, so the pre-correction netlists of a commit can be replayed
against the corrected cell with the same generator (`git show <commit>:...` into a
scratch directory). `run_sizing.sh r3fix` runs both sets on the batch fleet.
"""

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_tb as tb

# Use the step limits and paired tolerance rungs from the 0.400 Vpp study.
SETTINGS = {"base": ("base", None), "medium": ("tmax0p5", 1), "fine": ("tmax0p1", 2)}
# Issue #249 acceptance criteria: the interior maxima of the #339 record at 1.320 V, -40 C.
SAMPLES = [("ss_wcs", -40, (290, 295, 300, 305)), ("sf_typ", -40, (170, 175, 180))]


# Explicit sensitivity case for #426. Keep this separate from the layout/LVS
# reference and the historical ideal-plate replay. See DR-005 for the estimate.
PLATE = "XCvlm vlm vss cap_cmim w=58u l=58u m=1"
LOOP = """XCvlm vcap vss cap_cmim w=58u l=58u m=1
Rloop vlm nloop 155
Lloop nloop vcap 0.4n"""


def with_loop(deck):
    if deck.splitlines().count(PLATE) != 1:
        raise ValueError("expected exactly one production Cvlm on vlm and vss")
    return deck.replace(PLATE, LOOP)


def diagnostic(deck, request):
    """Add zero-volt current probes to the archived 290 mV diagnostic bench."""
    if request["analysis"]["args"] != "2p 1e-08":
        raise ValueError("diagnostic requires the base solver")
    process = request["corners"]["process"][0]
    if process["name"] != "ss_wcs" or request["corners"]["temperature_c"] != [-40]:
        raise ValueError("diagnostic requires ss_wcs at -40 C")
    probes = [
        ("sm", "XRSm", "vdd", "rsin"), ("lp", "XRLp", "vlm", "lpin"),
        ("ln", "XRLn", "vlm", "lnin"), ("ta", "XMTa", "ea", "tain"),
        ("tb", "XMTb", "eb", "tbin"),
    ]
    if "XCvlm vlm " in deck:
        probes.append(("cap", "XCvlm", "vlm", "capin"))
    elif "Rloop vlm " in deck:
        probes.append(("cap", "Rloop", "vlm", "capin"))
    deck = deck.replace("Vdd vdd 0 dc 1.2", "Vdd vdd 0 dc 1.32")
    for name, device, node, internal in probes:
        prefix = f"{device} {node} "
        if deck.count(prefix) != 1:
            raise ValueError(f"expected one {prefix}")
        deck = deck.replace(prefix, f"V{name} {node} {internal} 0\n{device} {internal} ")
    signals = ["v(xmux.vlm)", "v(mp)", "v(mn)"]
    signals.extend(f"i(v.xmux.v{name})" for name, *_ in probes)
    signals.extend(["v(xmux.sqa)", "v(xmux.sqb)"])
    models = Path(os.environ["PDK_ROOT"]) / request["models"]["pdk"]
    libs = [f".lib {models / sec['lib']} {sec['section']}" for sec in process["sections"]]
    osdi = ["pre_osdi " + os.path.expandvars(path) for path in request["options"]["osdi_preload"]]
    vectors = " ".join(signals)
    return "\n".join([deck, *libs, ".temp -40", ".control", *osdi, "set wr_singlescale",
                      "set wr_vecnames", "set numdgt=12", "save " + vectors, "tran 2p 10n 6n",
                      "wrdata trace.csv " + vectors, "quit", ".endc", ".end", ""])


def write_case(out, process, temp_c, swing_mv, setting, *, loop=False):
    part, rung = SETTINGS[setting]
    request = tb.vc_request(part)
    processes = tb.mos_request("mux2to1_cml")["corners"]["process"]
    request["corners"]["process"] = [next(p for p in processes if p["name"] == process)]
    request["corners"]["temperature_c"] = [temp_c]
    if rung is not None:
        for key, ladder in request["corners"]["options"].items():
            request["corners"]["options"][key] = [ladder[rung]]

    # Retain the original R3 grade and both halves of its 6–10 ns window.
    names = {
        f"vc_max_mux_out{node}{window}"
        for node in "pn"
        for window in ("", "_p2", "_p3")
    }
    request["measurements"] = [m for m in request["measurements"] if m["name"] in names]
    name = f"{process}_{temp_c}C_{swing_mv}mV_{setting}"
    request["netlist"] = name + ".sp"
    out.mkdir(parents=True, exist_ok=True)
    deck = tb.mux_deck(swing_mv / 1000)
    tb.write_pair(out, name, with_loop(deck) if loop else deck, request)


def write_set(out):
    """Every SAMPLES drive at every setting; returns the request stems in a fixed order."""
    stems = []
    for process, temp_c, swings in SAMPLES:
        for swing_mv in swings:
            for setting in SETTINGS:
                write_case(out, process, temp_c, swing_mv, setting)
                stems.append(f"{process}_{temp_c}C_{swing_mv}mV_{setting}")
    return stems


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=Path)
    parser.add_argument("process", nargs="?", choices=[p[0] for p in tb.PAIRING])
    parser.add_argument("temp_c", nargs="?", type=int, choices=tb.TEMPERATURE_C)
    parser.add_argument("swing_mv", nargs="?", type=int, help="clock mVpp per input")
    parser.add_argument("setting", nargs="?", choices=SETTINGS)
    parser.add_argument("--netlists", type=Path,
                        help="inline the cells from this directory (default design/tx/netlists)")
    parser.add_argument("--loop", action="store_true",
                        help="insert the DR-005 series R/L sensitivity case on a single corrected deck")
    parser.add_argument("--diagnostic", action="store_true",
                        help="also write a local ngspice probe deck for ss_wcs -40 290 base")
    args = parser.parse_args()
    if args.diagnostic and (args.process, args.temp_c, args.swing_mv, args.setting) != ("ss_wcs", -40, 290, "base"):
        parser.error("--diagnostic requires ss_wcs -40 290 base")
    if args.loop and not args.process:
        parser.error("--loop requires a single case")
    if args.netlists is not None:
        tb.NET = str(args.netlists)
    if args.process is None:
        write_set(args.out)
    elif None in (args.temp_c, args.swing_mv, args.setting):
        parser.error("give PROCESS TEMP_C SWING_MV SETTING together, or none of them")
    else:
        if not 100 <= args.swing_mv <= 400:
            parser.error("this study covers 100 through 400 mVpp per input")
        write_case(args.out, args.process, args.temp_c, args.swing_mv, args.setting, loop=args.loop)
        if args.diagnostic:
            stem = args.out / "ss_wcs_-40C_290mV_base"
            deck = stem.with_suffix(".sp").read_text()
            request = json.loads(stem.with_suffix(".request.json").read_text())
            (args.out / "trace.cir").write_text(diagnostic(deck, request))
