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
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_tb as tb

# Use the step limits and paired tolerance rungs from the 0.400 Vpp study.
SETTINGS = {"base": ("base", None), "medium": ("tmax0p5", 1), "fine": ("tmax0p1", 2)}
# Issue #249 acceptance criteria: the interior maxima of the #339 record at 1.320 V, -40 C.
SAMPLES = [("ss_wcs", -40, (290, 295, 300, 305)), ("sf_typ", -40, (170, 175, 180))]


def write_case(out, process, temp_c, swing_mv, setting):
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
    tb.write_pair(out, name, tb.mux_deck(swing_mv / 1000), request)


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
    args = parser.parse_args()
    if args.netlists is not None:
        tb.NET = str(args.netlists)
    if args.process is None:
        write_set(args.out)
    elif None in (args.temp_c, args.swing_mv, args.setting):
        parser.error("give PROCESS TEMP_C SWING_MV SETTING together, or none of them")
    else:
        if not 100 <= args.swing_mv <= 400:
            parser.error("this study covers 100 through 400 mVpp per input")
        write_case(args.out, args.process, args.temp_c, args.swing_mv, args.setting)
