#!/usr/bin/env python3
"""Assemble and route the analog partition from the TX/RX SPICE hierarchy.

Use only the committed leaf streams and their drawn pin labels. The shelf
has one instance per SPICE call, a Metal4 escape per terminal, and one
Metal5 track per net in the channel below the row. The top joins the two
partitions' supplies, not their identically named TX-output/RX-input pads.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import klayout.db as kdb

ANALOG = Path(__file__).resolve().parents[1]
REPO = ANALOG.parents[1]
sys.path.insert(0, str(ANALOG))  # regen runs isolated Python (-I)
from layout_common import (
    DBU,
    SG13G2_METALS,
    SG13G2_VIAS,
    assert_nets_connected,
    call_nodes,
    metal_components,
    parse_subckts,
)

TOP = "serdes_analog_top"
INPUTS = {
    "tx": (("tx", "tx_core_lib"), ("pads", "pad_esd")),
    "rx": (("rx", "rx_core"), ("pads", "rx_term_pad")),
}
M4, M5, TM1 = 3, 4, 5  # indices in the SG13G2 stack, not GDS layer numbers
HALF_W = 250
GRID = 10
GAP = 20_000
PITCH = 2_000
METAL_CLEARANCE = 230
# SG13G2 minimum width / space per metal (Metal1..TopMetal2), nm. A landing
# touches its own net's leaf metal, so the clearances above do not protect it
# from leaving a notch or a narrow step in the merged shape.
MIN_WIDTH = (160, 200, 200, 200, 200, 1640, 2000)
MIN_SPACE = (180, 210, 210, 210, 210, 1640, 2000)
VIA_HALF = (95, 95, 95, 95, 210)
VIA_CLEARANCE = (230, 230, 230, 230, 430)
SUPPLY_X = {"vdd": -6_000, "vss": -9_000}
INSTANCE_NAME = 1  # integer GDS instance property key
LVS_TEXT = 25  # SG13G2 Metal*.text, connected by the flat foundry runset
LOCAL_LABEL = 1  # SG13G2 Metal*.label, for tracing pins inside the assembly
# The mux cap plates have the same x span. Bias their landings toward
# opposite edges so both drops fit within that common span.
PREFERRED_X = {("mux2to1_cml", "ckp"): 3_600, ("mux2to1_cml", "ckn"): 4_600}


def grid_up(n):
    return (n + GRID - 1) // GRID * GRID


def slab(x1, y1, x2, y2, h=HALF_W):
    return kdb.Box(min(x1, x2) - h, min(y1, y2) - h, max(x1, x2) + h, max(y1, y2) + h)


def region(ly, cell, layer):
    index = ly.find_layer(*layer)
    return (
        kdb.Region(cell.begin_shapes_rec(index)).merged()
        if index is not None
        else kdb.Region()
    )


def box_hit(region_, box):
    return not region_.overlapping(kdb.Region(box)).is_empty()


def merges_cleanly(own, box, index):
    """True if `box` drawn on top of its own net's metal breaks no width/space rule."""
    near = own.interacting(kdb.Region(box.enlarged(MIN_SPACE[index])))
    merged = (near + kdb.Region(box)).merged()
    return not any(
        pair.bbox().touches(box)
        for pairs in (
            merged.width_check(MIN_WIDTH[index]),
            merged.space_check(MIN_SPACE[index]),
        )
        for pair in pairs
    )


def pin_labels(ly, cell):
    labels = {}
    # Standalone leaves and older assembly records use Metal*.text throughout.
    datatypes = (LVS_TEXT,) if cell.name == TOP else (LVS_TEXT, LOCAL_LABEL)
    for layer, _ in SG13G2_METALS:
        for datatype in datatypes:
            for shape in cell.shapes(ly.layer(layer, datatype)).each(kdb.Shapes.STexts):
                label = shape.text
                labels.setdefault(label.string, []).append(
                    ((layer, 0), kdb.Point(label.x, label.y))
                )
    return labels


def localize_child_labels(ly, top):
    """Keep nested pin names and landing points without naming the flat LVS nets."""
    for layer, _ in SG13G2_METALS:
        text = ly.layer(layer, LVS_TEXT)
        local = ly.layer(layer, LOCAL_LABEL)
        for cell in ly.each_cell():
            if cell != top:
                for shape in list(cell.shapes(text).each(kdb.Shapes.STexts)):
                    shape.layer = local


def partition_spec(side):
    path = REPO / "design" / side / "netlists" / f"{side}_top.spice"
    subs = parse_subckts(path)
    spec = subs[f"{side}_top"]
    calls = {}
    nets = {port: [] for port in spec["ports"]}
    for line in spec["devs"]:
        call = call_nodes(line)
        name, model = call["name"], call["model"]
        if not name.lower().startswith("x") or name in calls:
            raise ValueError(f"{path}: invalid or duplicate instance {name}")
        calls[name] = model
        for port, net in zip(subs[model]["ports"], call["nodes"], strict=True):
            nets.setdefault(net, []).append((name, port))
    if any(not pins for pins in nets.values()):
        raise ValueError(f"{path}: a partition port has no instance terminal")
    return spec["ports"], calls, nets


def root_of(root_at, layer, point):
    return root_at(layer, point.x / DBU, point.y / DBU)


def sole_root(root_at, labels, desc):
    roots = {root_of(root_at, layer, p) for layer, p in labels}
    if len(roots) != 1 or None in roots:
        raise ValueError(
            f"{desc}: expected one metal component at its label(s), found {roots}"
        )
    return next(iter(roots))


class Leaf:
    """Local geometry of a routed leaf, reused by all its instances."""

    def __init__(self, ly, cell):
        self.cell = cell
        self.labels = pin_labels(ly, cell)
        _, root_at = metal_components(ly, cell)
        self.roots = {
            name: sole_root(root_at, pins, f"{cell.name}.{name}")
            for name, pins in self.labels.items()
        }
        self.metals = [region(ly, cell, layer) for layer in SG13G2_METALS]
        self.vias = [region(ly, cell, layer) for layer in SG13G2_VIAS]
        self.conductors = [{} for _ in self.metals]
        for i, metal in enumerate(self.metals):
            for polygon in metal.each():
                piece = polygon.decompose_trapezoids()[0]
                points = list(piece.each_point())
                point = kdb.Point(
                    sum(p.x for p in points) // len(points),
                    sum(p.y for p in points) // len(points),
                )
                root = root_of(root_at, SG13G2_METALS[i], point)
                if root is not None:
                    self.conductors[i].setdefault(root, kdb.Region()).insert(polygon)

    def access(self, port, floor, reserved, occupied, occupied_vias):
        """Choose a legal column and via stack on the labelled conductor.

        Only local landing positions vary. Child metal, existing cuts, and
        launches already placed on this instance are treated as obstacles.
        There is no inter-cell maze search or implicit connection by name.
        """
        root = self.roots[port]
        anchor = self.labels[port][0][1]
        target_x = PREFERRED_X.get((self.cell.name, port), anchor.x)
        for i in (M4, 2, 1, 0, M5, TM1):
            conductor = self.conductors[i].get(root)
            if conductor is None:
                continue
            span = range(min(i, M4), max(i, M4) + 1)
            own = {j: self.conductors[j].get(root, kdb.Region()) for j in span}
            foreign = {j: self.metals[j] - own[j] for j in span}
            candidates = set()
            for polygon in conductor.each():
                for piece in polygon.decompose_trapezoids():
                    b = piece.bbox()
                    # Probe the label, rectangle centers, near their edges,
                    # and a quarter-micron grid along longer runs.
                    xs = {b.center().x, target_x, b.left + 120, b.right - 120}
                    xs.update(range(grid_up(b.left + 120), b.right - 100, 250))
                    ys = {b.center().y, anchor.y, b.bottom + 120, b.top - 120}
                    ys.update(range(grid_up(b.bottom + 120), b.top - 100, 250))
                    candidates.update(
                        (grid_up(x), grid_up(y))
                        for x in xs
                        for y in ys
                        if b.left <= x <= b.right and b.bottom <= y <= b.top
                    )
            for x, y in sorted(
                candidates,
                key=lambda p: (abs(p[0] - target_x) + abs(p[1] - anchor.y), p),
            ):
                if any(
                    abs(x - prev) < 2 * HALF_W + METAL_CLEARANCE for prev in reserved
                ):
                    continue
                if y <= floor or not box_hit(conductor, slab(x, y, x, y, 5)):
                    continue
                # TopVia1 needs the larger 0.42 / 0.10 um enclosures on
                # TopMetal1 / Metal5, and the TopMetal1 pad is at least the
                # minimum width so it may overhang a plate. The other landings
                # enclose a 0.19 um cut.
                half_pads = {TM1: MIN_WIDTH[TM1] // 2, M5: 320 if i == TM1 else 200}
                landing = {j: slab(x, y, x, y, half_pads.get(j, 200)) for j in span}
                landing[M4] = slab(x, y, x, floor)
                if any(
                    box_hit(foreign[j], box.enlarged(METAL_CLEARANCE))
                    or box_hit(occupied[j], box.enlarged(METAL_CLEARANCE))
                    for j, box in landing.items()
                ):
                    continue
                if not all(
                    merges_cleanly(own[j], box, j) for j, box in landing.items()
                ):
                    continue
                cuts = {
                    j: slab(x, y, x, y, VIA_HALF[j])
                    for j in range(min(i, M4), max(i, M4))
                }
                if any(
                    box_hit(self.vias[j], box.enlarged(VIA_CLEARANCE[j]))
                    or box_hit(occupied_vias[j], box.enlarged(VIA_CLEARANCE[j]))
                    for j, box in cuts.items()
                ):
                    continue
                return x, landing, cuts
        raise ValueError(f"{self.cell.name}.{port}: no clear Metal4 escape")

    def access_order(self, port):
        root = self.roots[port]
        if root in self.conductors[TM1]:
            return 0  # cap plates, with just a small patch above the lower plate
        return max(m[root].bbox().width() for m in self.conductors if root in m)


def add_label(ly, cell, name, x, y):
    cell.shapes(ly.layer(SG13G2_METALS[M5][0], LVS_TEXT)).insert(kdb.Text(name, x, y))


def draw(ly, cell, stack, shapes, trans):
    for index, box in shapes.items():
        cell.shapes(ly.layer(*stack[index])).insert(box.transformed(trans))


def channel_tracks(nets):
    return {net: -PITCH * (i + 2) for i, net in enumerate(nets)}


def route_partition(ly, cell, side, cores):
    ports, calls, nets = partition_spec(side)
    left = 0
    positions = {}
    for name, model in calls.items():
        leaf = cores[model]
        bbox = leaf.cell.bbox()
        trans = kdb.Trans(grid_up(left - bbox.left), grid_up(-bbox.bottom))
        inst = cell.insert(kdb.CellInstArray(leaf.cell.cell_index(), trans))
        inst.set_property(INSTANCE_NAME, name)
        positions[name] = (leaf, trans, inst.bbox())
        left = grid_up(inst.bbox().right) + GAP

    tracks = channel_tracks(nets)
    columns = {net: [] for net in nets}
    assigned = {pin: net for net, pins in nets.items() for pin in pins}
    for name, (leaf, trans, _) in positions.items():
        reserved = []
        metal_used = [kdb.Region() for _ in SG13G2_METALS]
        via_used = [kdb.Region() for _ in SG13G2_VIAS]
        ports_by_access = sorted(
            (port for inst, port in assigned if inst == name),
            key=leaf.access_order,
        )
        for port in ports_by_access:
            net = assigned[(name, port)]
            y = tracks[net] - trans.disp.y
            try:
                x, landing, cuts = leaf.access(port, y, reserved, metal_used, via_used)
            except (ValueError, KeyError) as exc:
                raise ValueError(f"{side}:{name}.{port}: {exc}") from exc
            reserved.append(x)
            for j, box in landing.items():
                metal_used[j].insert(box)
            for j, box in cuts.items():
                via_used[j].insert(box)
            draw(ly, cell, SG13G2_METALS, landing, trans)
            draw(ly, cell, SG13G2_VIAS, cuts, trans)
            draw(ly, cell, SG13G2_VIAS, {M4: slab(x, y, x, y, VIA_HALF[M4])}, trans)
            columns[net].append(x + trans.disp.x)

    for net, y in tracks.items():
        xs = columns[net]
        x_port = SUPPLY_X.get(net, min(xs))
        draw(
            ly,
            cell,
            SG13G2_METALS,
            {M5: slab(min(x_port, *xs), y, max(xs), y)},
            kdb.Trans(),
        )
        if net in ports:
            add_label(ly, cell, net, x_port, y)
    return [
        {
            "instance": name,
            "cell": leaf.cell.name,
            "x_um": bbox.left / DBU,
            "y_um": bbox.bottom / DBU,
            "w_um": bbox.width() / DBU,
            "h_um": bbox.height() / DBU,
        }
        for name, (leaf, _, bbox) in positions.items()
    ], tracks


def load_leaves(ly, side):
    options = kdb.LoadLayoutOptions()
    options.cell_conflict_resolution = (
        kdb.LoadLayoutOptions.CellConflictResolution.RenameCell
    )
    leaves, sources = {}, []
    for group, stream in INPUTS[side]:
        path = max((ANALOG / group / "records").glob(f"*/{stream}.gds"))
        src = kdb.Layout()
        src.read(str(path))
        if src.dbu != ly.dbu:
            raise ValueError(f"{path}: unexpected layout DBU {src.dbu}")
        names = sorted(cell.name for cell in src.top_cells())
        if any(ly.cell(name) is not None for name in names):
            raise ValueError(f"{path}: duplicate leaf name")
        ly.read(str(path), options)
        leaves.update({name: Leaf(ly, ly.cell(name)) for name in names})
        sources.append(
            {
                "stream": str(path.relative_to(REPO)),
                "top_cells": names,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
        )
    return leaves, sources


def endpoints(ly, cell, calls, nets):
    placements = {}
    for inst in cell.each_inst():
        name = inst.property(INSTANCE_NAME)
        if (
            name not in calls
            or name in placements
            or inst.cell.name != calls[name]
            or inst.is_regular_array()
        ):
            raise ValueError(
                f"{cell.name}: unexpected or duplicate instance {name!r} ({inst.cell.name})"
            )
        if any(inst.bbox().overlaps(other.bbox()) for other in placements.values()):
            raise ValueError(f"{cell.name}: overlapping instance {name}")
        placements[name] = inst
    if set(placements) != set(calls):
        raise ValueError(
            f"{cell.name}: missing instances {sorted(set(calls) - set(placements))}"
        )
    by_instance = {name: pin_labels(ly, inst.cell) for name, inst in placements.items()}
    used = set()
    probes = {}
    for net, pins in nets.items():
        probes[net] = []
        for name, port in pins:
            used.add((name, port))
            for layer, p in by_instance[name][port]:
                probes[net].append((layer, placements[name].trans * p))
    internal = {
        f"{name}.{label}": [(layer, placements[name].trans * p) for layer, p in points]
        for name, labels in by_instance.items()
        for label, points in labels.items()
        if (name, label) not in used
    }
    return probes, internal


def check_nets(name, root_at, nets):
    probes = [{"net": net, "pins": points} for net, points in nets.items()]
    return assert_nets_connected(
        name, probes, lambda layer, p: (p.x / DBU, p.y / DBU, layer), root_at
    )


def check_partition(ly, cell, side):
    ports, calls, nets = partition_spec(side)
    probes, internal = endpoints(ly, cell, calls, nets)
    labels = pin_labels(ly, cell)
    if set(labels) != set(ports) or any(len(points) != 1 for points in labels.values()):
        raise ValueError(
            f"{cell.name}: expected exactly one drawn label per SPICE port"
        )
    for port in ports:
        probes[port].extend(labels[port])
    _, root_at = metal_components(ly, cell)
    all_probes = {**probes, **internal}
    check_nets(cell.name, root_at, all_probes)
    digest = check_nets(cell.name, root_at, probes)
    seam = [
        net
        for net, pins in nets.items()
        if any("pad" in calls[inst] for inst, _ in pins)
        and any("pad" not in calls[inst] for inst, _ in pins)
    ]
    return (
        {
            **digest,
            "instances": len(calls),
            "port_count": len(ports),
            "core_to_pad_nets": seam,
        },
        labels,
        all_probes,
    )


def verify(path):
    """Check only drawn connectivity after reloading the serialized stream."""
    ly = kdb.Layout()
    ly.read(str(path))
    if ly.dbu != 1 / DBU:
        raise ValueError(f"{path}: unexpected layout DBU {ly.dbu}")
    top = ly.top_cell()
    if top is None or top.name != TOP:
        raise ValueError(f"{path}: expected sole top {TOP}")
    counts, all_probes, ports = {}, {}, set()
    for inst in top.each_inst():
        name = inst.cell.name
        side = name.removesuffix("_top")
        if (
            name != f"{side}_top"
            or side not in INPUTS
            or name in counts
            or inst.is_regular_array()
        ):
            raise ValueError(
                f"{TOP}: unexpected or duplicate partition instance {name!r}"
            )
        counts[name], labels, partition_probes = check_partition(ly, inst.cell, side)
        for local_net, points in partition_probes.items():
            net = local_net if local_net in SUPPLY_X else f"{side}_{local_net}"
            all_probes.setdefault(net, []).extend(
                (layer, inst.trans * p) for layer, p in points
            )
            if local_net in labels:
                ports.add(net)
    if set(counts) != {f"{side}_top" for side in INPUTS}:
        raise ValueError(f"{TOP}: missing a partition")
    labels = pin_labels(ly, top)
    if set(labels) != ports or any(len(points) != 1 for points in labels.values()):
        raise ValueError(f"{TOP}: expected exactly one drawn label per analog port")
    for net, points in labels.items():
        all_probes[net].extend(points)
    _, root_at = metal_components(ly, top)
    check_nets(TOP, root_at, all_probes)
    counts[TOP] = check_nets(TOP, root_at, {port: all_probes[port] for port in labels})
    return counts


def generate(out):
    ly = kdb.Layout()
    ly.dbu = 1 / DBU
    top = ly.create_cell(TOP)
    placements, sources, ys = {}, [], {}
    next_bottom = 0
    for side in INPUTS:
        name = f"{side}_top"
        partition = ly.create_cell(name)
        leaves, inputs = load_leaves(ly, side)
        sources.extend(inputs)
        placements[name], tracks = route_partition(ly, partition, side, leaves)
        offset = grid_up(next_bottom - partition.bbox().bottom)
        top.insert(kdb.CellInstArray(partition.cell_index(), kdb.Trans(0, offset)))
        next_bottom = offset + partition.bbox().top + GAP
        for port, points in pin_labels(ly, partition).items():
            _, p = points[0]
            if port in SUPPLY_X:
                ys.setdefault(port, []).append(offset + tracks[port])
            else:
                add_label(ly, top, f"{side}_{port}", p.x, p.y + offset)
    for net, (y1, y2) in ys.items():
        x = SUPPLY_X[net]
        draw(ly, top, SG13G2_METALS, {M4: slab(x, y1, x, y2)}, kdb.Trans())
        for y in (y1, y2):
            draw(
                ly, top, SG13G2_VIAS, {M4: slab(x, y, x, y, VIA_HALF[M4])}, kdb.Trans()
            )
        add_label(ly, top, net, x, y1)
    localize_child_labels(ly, top)
    out.mkdir(parents=True, exist_ok=True)
    stream = out / f"{TOP}.gds"
    ly.write(str(stream))
    summary = {
        "top": TOP,
        "partition": placements,
        "sources": sources,
        "connectivity": verify(stream),
        "shared_supplies": list(SUPPLY_X),
        "claims": "drawn metal connectivity only; no DRC/LVS/extraction/capacitance/5 GHz claim",
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "path", type=Path, help="output directory, or GDS file with --check"
    )
    parser.add_argument(
        "--check", action="store_true", help="verify a saved GDS without regenerating"
    )
    args = parser.parse_args()
    print(
        json.dumps(verify(args.path) if args.check else generate(args.path), indent=2)
    )


if __name__ == "__main__":
    main()
