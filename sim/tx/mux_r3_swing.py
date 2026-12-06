"""Write one fixed-drive, high-supply mux collector transient for issue #338."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_tb as tb

# Use the step limits and paired tolerance rungs from the 0.400 Vpp study.
SETTINGS = {"base": ("base", None), "medium": ("tmax0p5", 1), "fine": ("tmax0p1", 2)}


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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("process", choices=[p[0] for p in tb.PAIRING])
    parser.add_argument("temp_c", type=int, choices=tb.TEMPERATURE_C)
    parser.add_argument("swing_mv", type=int, help="clock mVpp per input")
    parser.add_argument("setting", choices=SETTINGS)
    args = parser.parse_args()
    if not 100 <= args.swing_mv <= 400:
        parser.error("this study covers 100 through 400 mVpp per input")
    write_case(args.out, args.process, args.temp_c, args.swing_mv, args.setting)
