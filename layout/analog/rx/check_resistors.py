#!/usr/bin/env python3
"""Read back the RX resistors with the foundry extractor and the ngspice model."""

import csv
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import klayout.db as kdb

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_rx_cells import (
    CELLS,
    NETLIST,
    PDK,
    RESISTOR_REL_TOL,
    parse_subckts,
    physical_resistor,
)
from layout_common import SG13G2_METALS, um
from top.gen_analog_top import LOCAL_LABEL, LVS_TEXT


def leaf_stream(layout, name, stream, work):
    """Expose the assembly's local net names only in the leaf being extracted."""
    leaf = layout.cell(name)
    if leaf is None:
        raise ValueError(f"{stream}: missing resistor-bearing cell {name}")
    if leaf.is_top():
        return stream

    # Substrate-tie cells below the leaf also carry supply labels.
    hierarchy = [leaf] + [layout.cell(i) for i in leaf.called_cells()]
    for layer, _ in SG13G2_METALS:
        local = layout.find_layer(layer, LOCAL_LABEL)
        if local is None:
            continue
        text = layout.layer(layer, LVS_TEXT)
        for cell in hierarchy:
            for shape in list(cell.shapes(local).each(kdb.Shapes.STexts)):
                shape.layer = text
    path = work / f"{name}.gds"
    leaf.write(str(path))
    return path


def extract(stream, cell, tech, work):
    run = work / cell
    subprocess.run(
        [
            sys.executable,
            tech / "klayout/tech/lvs/run_lvs.py",
            "--layout",
            stream,
            "--topcell",
            cell,
            "--run_dir",
            run,
            "--net_only",
            "--no_simplify",
        ],
        check=True,
        stdout=sys.stderr,
    )
    cards = {}
    for line in (run / f"{stream.stem}_extracted.cir").read_text().splitlines():
        if line.startswith("R"):
            _, a, b, sub, model, *params = line.split()
            key = tuple(sorted((a, b)))  # the foundry may swap symmetric ends
            if key in cards:
                raise ValueError(f"{cell}: ambiguous extracted resistor on {key}")
            cards[key] = (sub, model, dict(p.split("=") for p in params))
    return cards


def measure(rows, tech, work):
    """Measure V/I at low bias for each extracted device in one operating point."""
    (work / "pdk").symlink_to(tech / "ngspice", target_is_directory=True)
    lines = ["RX core nominal resistances", ".lib pdk/models/cornerRES.lib res_typ", ".temp 27"]
    for i, (_, _, _, _, _, _, model, length, width) in enumerate(rows):
        lines.extend([f"V{i} n{i} 0 1m", f"X{i} n{i} 0 0 {model} l={length}u w={width}u"])
    lines.extend([".control", "pre_osdi pdk/osdi/r3_cmc.osdi", "op", "set wr_singlescale", "set numdgt=12"])
    for i in range(len(rows)):
        lines.append(f"let r{i} = -v(n{i})/i(v{i})")
    lines.extend(["wrdata ohms.txt " + " ".join(f"r{i}" for i in range(len(rows))), "quit", ".endc", ".end"])
    (work / "check.sp").write_text("\n".join(lines) + "\n")
    subprocess.run(["ngspice", "-n", "-b", "check.sp"], cwd=work, check=True, stdout=sys.stderr)
    return map(float, (work / "ohms.txt").read_text().split()[1:])  # omit scale


def check(stream):
    netlist = parse_subckts(NETLIST)
    tech = Path(os.environ["PDK_ROOT"]).resolve() / PDK / "libs.tech"
    layout = kdb.Layout()
    layout.read(str(stream))
    rows = []
    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch)
        for cell in CELLS:
            resistors = [t for t in netlist[cell]["devs"] if t[0].startswith("R")]
            if not resistors:
                continue
            cards = extract(leaf_stream(layout, cell, stream, work), cell, tech, work)
            for t in resistors:
                ref = physical_resistor(t)
                key = tuple(sorted(t[1:3]))
                sub, model, p = cards.pop(key)
                length, width = um(p["l"]), um(p["w"])
                size_matches = all(math.isclose(um(p[k]), um(ref["kv"][k]), abs_tol=1e-9) for k in ("l", "w"))
                if (
                    (sub, model) != ("vss", ref["model"])
                    or not size_matches
                    or float(p["m"]) != 1
                    or float(p["b"]) != 0
                ):
                    raise ValueError(f"{cell}.{t[0]}: extracted {sub} {model} {p}, expected {ref}")
                rows.append((cell, t[0], float(t[3]), *t[1:3], sub, model, length, width))
            if cards:
                raise ValueError(f"{cell}: extra resistors on {list(cards)}")
        out = csv.writer(sys.stdout, lineterminator="\n")
        out.writerow(
            (
                "cell",
                "instance",
                "target_ohm",
                "a",
                "b",
                "substrate",
                "model",
                "length_um",
                "width_um",
                "measured_ohm",
                "error_pct",
            )
        )
        for row, resistance in zip(rows, measure(rows, tech, work), strict=True):
            error = resistance / row[2] - 1
            if not abs(error) <= RESISTOR_REL_TOL:
                raise ValueError(f"{row[0]}.{row[1]}: measured {resistance} ohm, error {error:.3%}")
            out.writerow((*row, f"{resistance:.6f}", f"{100 * error:+.6f}"))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(f"usage: {sys.argv[0]} <routed stream.gds>")
    check(Path(sys.argv[1]).resolve())
