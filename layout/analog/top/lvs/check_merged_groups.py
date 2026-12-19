"""Trace the multi-label rows in an analog top LVS report through its saved GDS."""

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

import klayout.db as kdb

TOP_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOP_DIR))
from gen_analog_top import INSTANCE_NAME, TOP, pin_labels, sole_root
from layout_common import DBU, call_nodes, metal_components, parse_subckts


def report_layout(report):
    layout = report["layout"]
    if isinstance(layout, str):  # klt 0.9.0, relative to the request
        return TOP_DIR / "lvs" / layout
    if layout["scope"] == "repo":
        return TOP_DIR.parents[2] / layout["path"]
    raise ValueError(f"expected repository layout path, found {layout!r}")


def trace_layout(layout, circuits):
    """Bind physical assembly, partition and leaf labels to the supplied SPICE calls."""
    top = layout.top_cell()
    if layout.dbu != 1 / DBU or top is None or top.name != TOP:
        raise ValueError(f"expected a single {TOP} in {1 / DBU} µm units")
    _, root_at = metal_components(layout, top)
    pins_by_root = defaultdict(list)
    root_by_net = {}
    net_by_root = {}

    def probe(cell, path, transform, bindings):
        labels = pin_labels(layout, cell)
        missing = bindings.keys() - labels.keys()
        if missing:
            raise ValueError(f"{path or TOP}: missing pin labels {sorted(missing)}")
        for label, points in labels.items():
            pin = f"{path}.{label}" if path else label
            net = bindings.get(label, pin)
            root = sole_root(
                root_at, [(layer, transform * p) for layer, p in points], pin
            )
            if root_by_net.setdefault(net, root) != root:
                raise ValueError(
                    f"{pin}: schematic net {net} spans separate metal components"
                )
            if net_by_root.setdefault(root, net) != net:
                raise ValueError(
                    f"{pin}: schematic nets {net_by_root[root]} and {net} share metal"
                )
            pins_by_root[root].append(pin)

    def children(cell, path, transform, bindings):
        # The top places each partition model once. Inside each partition the
        # generator persists the schematic instance name as GDS property 1.
        calls = [call_nodes(card) for card in circuits[cell.name]["devs"]]
        key = "name" if path else "model"
        by_key = {call[key]: call for call in calls}
        if len(by_key) != len(calls):
            raise ValueError(f"{cell.name}: ambiguous schematic instances")
        for inst in cell.each_inst():
            ident = inst.property(INSTANCE_NAME) if path else inst.cell.name
            call = by_key.pop(ident, None)
            if (
                call is None
                or call["model"] != inst.cell.name
                or inst.is_regular_array()
                or inst.is_complex()
            ):
                raise ValueError(
                    f"{cell.name}: unexpected placement {ident!r} ({inst.cell.name})"
                )
            name = call["name"]
            child_path = f"{path}/{name}" if path else name
            nets = [bindings.get(n, f"{path}.{n}") for n in call["nodes"]]
            child_bindings = dict(
                zip(circuits[inst.cell.name]["ports"], nets, strict=True)
            )
            placement = transform * inst.trans
            probe(inst.cell, child_path, placement, child_bindings)
            if not path:
                children(inst.cell, child_path, placement, child_bindings)
        if by_key:
            raise ValueError(f"{cell.name}: missing placements {sorted(by_key)}")

    ports = {p: p for p in circuits[TOP]["ports"]}
    probe(top, "", kdb.Trans(), ports)
    children(top, "", kdb.Trans(), ports)

    groups = defaultdict(dict)
    for root, pins in pins_by_root.items():
        names = tuple(sorted({pin.rsplit(".", 1)[-1] for pin in pins}))
        if len(names) > 1:
            groups[names][net_by_root[root]] = sorted(pins)
    return groups


def compare(report, traced):
    rows = defaultdict(list)
    unmatched = [
        m["net"] for m in report["mismatches"] if m["category"] == "net.unmatched"
    ]
    matched = report["net_correspondence"]
    vdd_rows = []
    for row in unmatched + matched:
        names = tuple(sorted((row["layout"] or "").replace("|", ",").split(",")))
        ref = row["reference"]
        if "vdd" in names or (ref or "").upper() == "VDD":
            vdd_rows.append((names, ref))
        if len(names) > 1:
            rows[names].append(ref)
    if vdd_rows != [(("vdd",), "VDD")]:
        raise ValueError(f"expected one vdd / VDD report row, found {vdd_rows}")
    for row in matched:
        if not row["reference"]:
            raise ValueError(f"{row['layout']}: matched report row lacks its reference")

    for names in sorted(rows.keys() | traced.keys()):
        nets = traced.get(names, {})
        refs = rows.get(names, [])
        group = ",".join(names)
        if len(refs) != len(nets):
            raise ValueError(
                f"{group}: {len(refs)} report rows for {len(nets)} traced components"
            )
        # Flat SPICE names the internal Xtx.cn net TX_CN in the report.
        available = {net.removeprefix("X").replace(".", "_").upper() for net in nets}
        for ref in refs:
            if ref is not None:
                if ref.upper() not in available:
                    raise ValueError(
                        f"{group}: report reference {ref}, traced {', '.join(nets)}"
                    )
                available.remove(ref.upper())
        for net, pins in sorted(nets.items()):
            print(f"{group:28s} {net:18s} {' '.join(pins)}")
    print(f"{len(rows)} label groups, {sum(map(len, rows.values()))} traced components")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument(
        "reference", nargs="?", type=Path, default=Path("serdes_analog_top.cir")
    )
    args = parser.parse_args()
    report = json.loads(args.report.read_text())
    stream = report_layout(report)
    digest = "sha256:" + hashlib.sha256(stream.read_bytes()).hexdigest()
    if digest != report["provenance"]["input"]["content_hash"]:
        raise ValueError(f"{stream}: saved GDS hash differs from the report")
    layout = kdb.Layout()
    layout.read(str(stream))
    compare(report, trace_layout(layout, parse_subckts(args.reference)))


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        sys.exit(str(error))
