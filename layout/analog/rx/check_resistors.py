#!/usr/bin/env python3
"""Read back the RX resistors with the foundry extractor and the ngspice model."""

import argparse
import csv
import math
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_rx_cells import CELLS, NETLIST, PDK, parse_subckts
from layout_common import SG13G2_METALS, um
from rx_resistors import PAD_REL_TOL, RESISTOR_REL_TOL, physical_resistor


ASSEMBLY = "serdes_analog_top"
PAD = "rx_term_pad"


ANONYMOUS = re.compile(r"\\\$\d+")


def pad_net(label, other):
    """Map a flat assembly net to its RX pad port, checking every joined label.

    The assembly names only its external nets in the flat extraction (nested
    pin names are kept off the connected text layer), so a series resistor's
    core-side end is anonymous. It is bound to `inp`/`inn` by the polarity of
    the external pad net at its other end, and the sizing check then separates
    the series devices from the terminations.
    """
    if ANONYMOUS.fullmatch(label):
        pads = set(other.split("|")) & {"rx_padp", "rx_padn"}
        if len(pads) == 1:
            return "inp" if pads == {"rx_padp"} else "inn"
        raise ValueError(f"unexpected RX pad connection in assembly: {label}")
    names = set(label.split("|"))
    for port in ("padp", "padn", "vcm"):
        external = f"rx_{port}"
        if external in names and names <= {port, external}:
            return port
    if label in ("inp", "inn"):
        return label
    raise ValueError(f"unexpected RX pad connection in assembly: {label}")


def require_distinct_core_nets(ends):
    """Reject a short between the RX inputs before their raw names are discarded.

    `ends` holds (raw extracted label, bound schematic name) for every
    anonymous core-side end. The polarity binding in `pad_net` renames them to
    `inp`/`inn`, so a bridge that merges the two extracted nets would otherwise
    still emit one passing row per input.
    """
    raw = {}
    for label, bound in ends:
        raw.setdefault(bound, set()).add(label)
    shared = raw.get("inp", set()) & raw.get("inn", set())
    if shared:
        raise ValueError(f"RX inputs inp and inn are shorted: both extract as {sorted(shared)}")


def leaf_stream(layout, name, stream, work):
    """Expose the assembly's local net names only in the leaf being extracted."""
    # Deferred: both modules need klayout, and the harness self-test imports
    # this module without the PDK environment.
    import klayout.db as kdb
    from top.gen_analog_top import LOCAL_LABEL, LVS_TEXT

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
    core_ends = []
    for line in (run / f"{stream.stem}_extracted.cir").read_text().splitlines():
        if line.startswith("R"):
            _, a, b, sub, model, *params = line.split()
            if cell == ASSEMBLY:
                # The TX pad also has local padp/padn labels. Select only
                # devices touching an external RX pad in the full flat run.
                if {"rx_padp", "rx_padn"}.isdisjoint(a.split("|") + b.split("|")):
                    continue
                raw = (a, b)
                a, b = pad_net(a, b), pad_net(b, a)
                core_ends.extend((r, n) for r, n in zip(raw, (a, b)) if ANONYMOUS.fullmatch(r))
            key = tuple(sorted((a, b)))  # the foundry may swap symmetric ends
            if key in cards:
                raise ValueError(f"{cell}: ambiguous extracted resistor on {key}")
            cards[key] = (sub, model, dict(p.split("=") for p in params))
    require_distinct_core_nets(core_ends)
    return cards


def measure(rows, tech, work):
    """Measure V/I at low bias for each extracted device in one operating point."""
    (work / "pdk").symlink_to(tech / "ngspice", target_is_directory=True)
    lines = ["RX nominal resistances", ".lib pdk/models/cornerRES.lib res_typ", ".temp 27"]
    for i, (_, _, _, _, _, _, model, length, width) in enumerate(rows):
        lines.extend([f"V{i} n{i} 0 1m", f"X{i} n{i} 0 0 {model} l={length}u w={width}u"])
    lines.extend([".control", "pre_osdi pdk/osdi/r3_cmc.osdi", "op", "set wr_singlescale", "set numdgt=12"])
    for i in range(len(rows)):
        lines.append(f"let r{i} = -v(n{i})/i(v{i})")
    lines.extend(["wrdata ohms.txt " + " ".join(f"r{i}" for i in range(len(rows))), "quit", ".endc", ".end"])
    (work / "check.sp").write_text("\n".join(lines) + "\n")
    subprocess.run(["ngspice", "-n", "-b", "check.sp"], cwd=work, check=True, stdout=sys.stderr)
    return map(float, (work / "ohms.txt").read_text().split()[1:])  # omit scale


def check(stream, scope="core"):
    pad = scope != "core"
    tolerance = PAD_REL_TOL if pad else RESISTOR_REL_TOL
    netlist = parse_subckts(NETLIST)
    tech = Path(os.environ["PDK_ROOT"]).resolve() / PDK / "libs.tech"
    import klayout.db as kdb

    layout = kdb.Layout()
    layout.read(str(stream))
    rows = []
    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch)
        for cell in ([PAD] if pad else CELLS):
            resistors = [t for t in netlist[cell]["devs"] if t[0].startswith("R")]
            if not resistors:
                continue
            topcell = ASSEMBLY if scope == "assembled-pad" else cell
            source = stream if topcell == ASSEMBLY else leaf_stream(layout, cell, stream, work)
            cards = extract(source, topcell, tech, work)
            substrates = set()
            for t in resistors:
                ref = physical_resistor(t, pad=pad)
                key = tuple(sorted(t[1:3]))
                if key not in cards:
                    raise ValueError(f"{topcell}.{t[0]}: missing extracted resistor on {key}")
                sub, model, p = cards.pop(key)
                substrates.add(sub)
                length, width = um(p["l"]), um(p["w"])
                size_matches = all(math.isclose(um(p[k]), um(ref["kv"][k]), abs_tol=1e-9) for k in ("l", "w"))
                if (
                    model != ref["model"]
                    or not size_matches
                    or float(p["m"]) != 1
                    or float(p["b"]) != 0
                ):
                    raise ValueError(f"{cell}.{t[0]}: extracted {sub} {model} {p}, expected {ref}")
                rows.append((topcell, t[0], float(t[3]), *t[1:3], sub, model, length, width))
            # In isolation the bulk can have a run-local anonymous net name.
            # The complete assembly must resolve all four bodies to vss.
            if substrates != {"vss"} and not (
                scope == "pad" and len(substrates) == 1 and ANONYMOUS.fullmatch(next(iter(substrates)))
            ):
                raise ValueError(f"{topcell}: unexpected substrate nets {substrates}")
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
            if not abs(error) <= tolerance:
                raise ValueError(f"{row[0]}.{row[1]}: measured {resistance} ohm, error {error:.3%}")
            out.writerow((*row, f"{resistance:.6f}", f"{100 * error:+.6f}"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", choices=("core", "pad", "assembled-pad"), default="core")
    parser.add_argument("stream", type=Path)
    args = parser.parse_args()
    check(args.stream.resolve(), args.scope)
