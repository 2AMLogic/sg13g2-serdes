#!/usr/bin/env python3
"""Generate the pad/ESD cells `pad_esd` (TX) and `rx_term_pad` (RX).

Netlists: design/tx/netlists/pad_esd.spice, design/rx/netlists/rx_term_pad.spice.
Geometry sources:
  * bondpad, diodevdd_2kv, diodevss_2kv: the PDK's own fixed cells in
    libs.ref/sg13g2_pr/gds/sg13g2_pr.gds, placed as-drawn (`klt gen-compose`
    blocks[].cell). `klt gen --list-pdk-pcells` offers no SG13G2 pcells in this
    install (the PDK's pycell4klayout-api submodule is absent from the release
    tarball), so the fixed GDS cells are the PDK's own source available here.
  * rsil series/termination resistors: `klt gen res_array` (poly rsil flavour).
Both cells route the pad nets and both supply pins of each ESD diode. Diodes
carry the Recog.diode marker (99/31) so they extract. In pad_esd, the pad net
connects to the bondpad through a Metal2..TopMetal1 stack (#131). The
Cpad_p/Cpad_n 50 fF elements of rx_term_pad are pad-capacitance model elements
with no drawn devices. LVS (#27) and the pad model (#94) are tracked separately.

Usage: gen_pad_cells.py OUTDIR   (source scripts/env.sh first)
"""
import json, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from layout_common import (
    MAX_RESISTOR_STRIPE_LENGTH_UM,
    assert_blocks_disjoint,
    assert_nets_connected,
    assert_probes_are_netlist,
    call_nodes,
    gen_params,
    metal_components,
    parse_subckts,
    subckt_nets,
    run_klt as run,
    scrub_host_paths,
    um,
)

from rx_resistors import physical_resistor

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
PDK = "ihp-sg13g2"
PR_GDS = os.path.join(PDK, "libs.ref/sg13g2_pr/gds/sg13g2_pr.gds")
if os.environ.get("PDK_ROOT"):
    PR_GDS = os.path.abspath(os.path.join(os.environ["PDK_ROOT"], PR_GDS))
GAP = 5.0             # um between placed blocks


def netlist_devices(path, sub):
    return parse_subckts(path)[sub]["devs"]


def netlist_nets(path, sub):
    s = parse_subckts(path)[sub]
    return subckt_nets(s["ports"], s["devs"])


def res_block(out, cell, name, params):
    gds = os.path.join(out, cell, f"{name}.gds")
    rep = run(["klt", "gen", "res_array", "--pdk", PDK, "--params",
               json.dumps(params),
               "--cell-name", f"{cell}_{name}", "-o", gds, "--format", "json"])
    rep["gds_path"] = gds
    return {"id": name, "generator_report": rep}


def lib_block(name, cell_name, ports):
    return {"id": name, "cell": {"gds_path": PR_GDS, "cell_name": cell_name, "ports": ports}}


def diode_ports(kind):
    # label positions from the PDK cell (text layer 63/0); PAD is the left edge
    pad = (-0.32, 18.535) if kind == "vdd" else (-0.28, 18.525)
    return [{"name": "PAD", "x_um": pad[0], "y_um": pad[1]}]


RECOG_DIODE = (99, 31)   # Recog.diode: the sg13g2 extraction deck's diode device marker
ACTIV = (1, 0)


def add_diode_markers(gds, top):
    """Draw Recog.diode (99/31) over each placed diodevdd_2kv/diodevss_2kv.

    The PDK cells carry Recog.esd (99/30) but not Recog.diode, which the klt sg13g2
    deck requires for dantenna/dpantenna recognition (it is a user-drawn marker),
    so without it both clamps extract as no device. The marker covers the Activ
    bbox of each diode instance; it is a recognition layer, not a mask layer.
    Returns the number of markers drawn.
    """
    import klayout.db as db
    ly = db.Layout()
    ly.read(gds)
    tc = ly.cell(top)
    act = ly.layer(*ACTIV)
    mk = ly.layer(*RECOG_DIODE)
    n = 0
    for inst in list(tc.each_inst()):
        cn = inst.cell.name
        if cn.endswith("diodevdd_2kv") or cn.endswith("diodevss_2kv"):
            tc.shapes(mk).insert(inst.cell.bbox_per_layer(act).transformed(inst.trans))
            n += 1
    ly.write(gds)
    return n


# Metal/via stack under the bondpad (layer numbers from the klt sg13g2 extraction deck).
M1, M2, M3, M4, M5, TM1 = (8, 0), (10, 0), (30, 0), (50, 0), (67, 0), (126, 0)
TM2 = (134, 0)
V1, V2, V3, V4, TV1, TV2 = (19, 0), (29, 0), (49, 0), (66, 0), (125, 0), (133, 0)
# (via layer, via size um, via pitch um, lower metal, upper metal); sizes/spaces are the
# `klt deck rules --deck sg13g2` values (V2-V4 0.19/0.22, TV1 0.42/0.42, TV2 0.9/1.06).
STACK = [(V2, 0.19, 0.41, M2, M3), (V3, 0.19, 0.41, M3, M4), (V4, 0.19, 0.41, M4, M5),
         (TV1, 0.42, 0.84, M5, TM1), (TV2, 0.9, 1.96, TM1, None)]
PLATE = (14.0, 70.0, 26.0, 82.0)   # um, relative to the leg origin x0; inside the bondpad


def _box(cell, ly, lay, x0, y0, x1, y1):
    import klayout.db as db
    cell.shapes(ly.layer(*lay)).insert(db.DBox(x0, y0, x1, y1))


def _via_array(tc, ly, lay, size, pitch, x0, y0, x1, y1):
    """Centred array of size x size vias fully inside [x0,x1]x[y0,y1]."""
    nx = int((x1 - x0 - size) / pitch) + 1
    ny = int((y1 - y0 - size) / pitch) + 1
    ox = x0 + ((x1 - x0) - ((nx - 1) * pitch + size)) / 2
    oy = y0 + ((y1 - y0) - ((ny - 1) * pitch + size)) / 2
    for i in range(nx):
        for j in range(ny):
            _box(tc, ly, lay, ox + i * pitch, oy + j * pitch,
                 ox + i * pitch + size, oy + j * pitch + size)
    return nx * ny


def strap_pad_net(gds, top, legs):
    """Tie, per leg, the seam resistor pad-side terminal, both ESD-diode PAD terminals and
    the bondpad into one net (the pad net) with M1/M2 straps and a Metal2..TopMetal1 via
    stack landing under the bondpad's TopMetal2. legs: {leg: x0_um}. Returns via counts.

    Geometry is relative to each leg origin x0 (diodes at x0-2.12 / x0+14, y=15; see
    build_pad_esd): Dh PAD pin box x0-4.24..x0-0.64, Dl PAD pin box x0+11.92..x0+15.52,
    both topping out at y=44.3; seam resistor B terminal = right 0.42 um strip of Rs{leg}.
    """
    import klayout.db as db
    ly = db.Layout()
    ly.read(gds)
    tc = ly.cell(top)
    counts = {}
    for leg, x0 in legs.items():
        rs = next(i for i in tc.each_inst() if i.cell.name.startswith(f"Rs{leg}__"))
        bb = rs.dbbox()
        bx0, bx1, by1 = bb.right - 0.42, bb.right, bb.top
        # seam-resistor B strip -> M1 link to a left-side M1 riser -> Via1 -> M2 bus
        _box(tc, ly, M1, bx0, by1 - 0.5, bx1, by1 + 2.0)
        _box(tc, ly, M1, x0 - 7.0, by1 + 1.0, bx1, by1 + 2.0)
        _box(tc, ly, M1, x0 - 7.0, by1 + 1.0, x0 - 6.0, 52.5)
        _box(tc, ly, M2, x0 - 7.0, 49.5, x0 + 15.52, 52.5)
        n1 = _via_array(tc, ly, V1, 0.19, 0.41, x0 - 6.9, 49.6, x0 - 6.1, 52.4)
        # diode PAD pin boxes (M2) -> risers to the bus / the plate
        _box(tc, ly, M2, x0 - 4.24, 44.0, x0 - 0.64, 49.8)
        _box(tc, ly, M2, x0 + 11.92, 44.0, x0 + 15.52, PLATE[3] - 10.0)
        # via stack M2 -> TM1 -> (TV2) -> bondpad TM2
        px0, py0, px1, py1 = x0 + PLATE[0], PLATE[1], x0 + PLATE[2], PLATE[3]
        _box(tc, ly, M2, px0, py0, px1, py1)
        nstack = {"via1": n1}
        for lay, size, pitch, lo, hi in STACK:
            inset = 1.0 if lay == TV2 else 0.6
            nstack[str(lay)] = _via_array(tc, ly, lay, size, pitch,
                                          px0 + inset, py0 + inset, px1 - inset, py1 - inset)
            if hi:
                _box(tc, ly, hi, px0, py0, px1, py1)
        counts[leg] = nstack
    ly.write(gds)
    return counts


M3_LABEL, M1_LABEL = (30, 25), (8, 25)
PDK_LABEL, M1_PIN = (63, 0), (8, 2)
M1_SUPPLY_NET = {"diodevdd_2kv": "vss", "diodevss_2kv": "vdd"}
# Diode M2 landing spines, relative to the placed diode origin, from the PDK cells' M2
# polygons: comb spines are solid x-bands over the cell height. PAD is the left spine of
# both cells; VDD is the right spine of diodevdd_2kv, VSS the right spine of diodevss_2kv.
VDD_SPINE_DX = (7.5, 10.8)                       # inside 7.34..10.94 (diodevdd_2kv origin)
VSS_SPINE_DX = (7.5, 10.8)                       # inside 7.38..10.98 (diodevss_2kv origin)


def _text(cell, ly, lay, s, x, y):
    import klayout.db as db
    cell.shapes(ly.layer(*lay)).insert(db.DText(s, x, y))


def diode_m1_supplies(ly, cell):
    """Find each PDK diode's labelled Metal1 supply pin in parent coordinates."""
    import klayout.db as db

    supplies = {}
    for inst in cell.each_inst():
        block, _, kind = inst.cell.name.partition("__")
        if kind not in M1_SUPPLY_NET:
            continue
        net = M1_SUPPLY_NET[kind]
        labels = [s.dtext for s in inst.cell.shapes(ly.layer(*PDK_LABEL)).each()
                  if s.is_text() and s.dtext.string == net.upper()]
        pins = [s.dbox for s in inst.cell.shapes(ly.layer(*M1_PIN)).each() if s.is_box()]
        if len(labels) != 1 or len(pins) != 1:
            raise RuntimeError(f"{cell.name}: expected one Metal1 pin and {net} label for {block}")
        point = db.DPoint(labels[0].x, labels[0].y)
        if not pins[0].contains(point):
            raise RuntimeError(f"{cell.name}: {block} {net} label is outside its Metal1 pin")
        key = (net, block[-1])
        if key in supplies:
            raise RuntimeError(f"{cell.name}: duplicate diode Metal1 supply {key}")
        supplies[key] = pins[0].transformed(inst.dtrans), inst.dtrans * point
    if supplies.keys() != {(net, leg) for net in ("vdd", "vss") for leg in ("p", "n")}:
        raise RuntimeError(f"{cell.name}: expected a Metal1 pin for both supplies on each leg")
    return supplies


def strap_rails(gds, top, legs, y_vdd, y_vss, via_inset=0.15):
    """Connect both diode supplies on each leg to the named Metal3 rails.

    The Metal2 spines land directly through Via2. The opposite supply pins on
    Metal1 reach the rails through Via1, a Metal2 riser and Via2. Return via counts.
    """
    import klayout.db as db
    ly = db.Layout()
    ly.read(gds)
    tc = ly.cell(top)
    counts = {}
    xs = {"vdd": [], "vss": []}
    for leg, x0 in legs.items():
        vdd_x = (x0 - 2.12 + VDD_SPINE_DX[0], x0 - 2.12 + VDD_SPINE_DX[1])
        vss_x = (x0 + 14.0 + VSS_SPINE_DX[0], x0 + 14.0 + VSS_SPINE_DX[1])
        for net, (xa, xb), y in (("vdd", vdd_x, y_vdd), ("vss", vss_x, y_vss)):
            n = _via_array(tc, ly, V2, 0.19, 0.41, xa + via_inset, y + via_inset,
                           xb - via_inset, y + 2.0 - via_inset)
            _box(tc, ly, M3, xa, y, xb, y + 2.0)
            xs[net] += [xa, xb]
            counts[f"{net}_{leg}"] = n
    rail_y = {"vdd": y_vdd, "vss": y_vss}
    for (net, leg), (pin, point) in diode_m1_supplies(ly, tc).items():
        y = rail_y[net]
        # The M2 tracks run just right of the respective diode, clear of its
        # own M2 and either PAD spine. Only the named rail gets a Via2 landing.
        xa = pin.right + 1.8
        xb = xa + 2.0
        ya, yb = point.y - 0.5, point.y + 0.5
        _box(tc, ly, M1, pin.right - 0.25, ya, xb, yb)
        _box(tc, ly, M2, xa, min(ya, y), xb, max(yb, y + 2.0))
        counts[f"{net}_{leg}_m1_via1"] = _via_array(
            tc, ly, V1, 0.19, 0.41, xa + via_inset, ya + via_inset,
            xb - via_inset, yb - via_inset)
        counts[f"{net}_{leg}_m1_via2"] = _via_array(
            tc, ly, V2, 0.19, 0.41, xa + via_inset, y + via_inset,
            xb - via_inset, y + 2.0 - via_inset)
        xs[net] += [xa, xb]
    for net, y in rail_y.items():
        _box(tc, ly, M3, min(xs[net]), y, max(xs[net]), y + 2.0)
        _text(tc, ly, M3_LABEL, net, min(xs[net]) + 0.5, y + 1.0)
    ly.write(gds)
    return counts


def diode_points(x0, oy):
    """One point inside each landing M2 spine of a leg's two diodes (um, placed frame)."""
    return {"pad_h": (x0 - 2.12 - 0.3 + 0.0, oy + 15.0),     # diodevdd PAD spine
            "pad_l": (x0 + 14.0 - 0.3, oy + 15.0),           # diodevss PAD spine
            "vdd": (x0 - 2.12 + 9.0, oy + 25.0),
            "vss": (x0 + 14.0 + 9.0, oy + 25.0)}


def strap_rx_nets(gds, top, legs, oy, y_pad_bus):
    """rx_term_pad: per leg strap the pad net (termination resistor A strip, series resistor
    A strip, both diode PAD spines) with a left-hand Metal1 riser into a Metal2 bus above the
    diodes, and tie both termination resistors' B strips into the shared `vcm` net with a
    Metal1 bar under the resistor row. legs: {leg: x0_um}. Returns the via counts."""
    import klayout.db as db
    ly = db.Layout()
    ly.read(gds)
    tc = ly.cell(top)
    counts = {}
    b_edges = []
    for leg, x0 in legs.items():
        rt = next(i for i in tc.each_inst() if i.cell.name.startswith(f"Rt{leg}__")).dbbox()
        rs = next(i for i in tc.each_inst() if i.cell.name.startswith(f"Rs{leg}__")).dbbox()
        rx = x0 - 4.0
        _box(tc, ly, M1, rx, rt.bottom, rt.left + 0.42, rt.top)
        _box(tc, ly, M1, rx, rs.center().y - 0.5, rs.left + 0.42, rs.center().y + 0.5)
        _box(tc, ly, M1, rx, rt.bottom, rx + 1.0, y_pad_bus + 2.0)
        n1 = _via_array(tc, ly, V1, 0.19, 0.41, rx + 0.1, y_pad_bus + 0.1, rx + 0.9, y_pad_bus + 1.9)
        _box(tc, ly, M2, x0 - 4.24, oy + 27.0, x0 - 0.64, y_pad_bus + 2.5)
        _box(tc, ly, M2, x0 + 11.92, oy + 27.0, x0 + 15.52, y_pad_bus + 2.5)
        _box(tc, ly, M2, x0 - 4.24, y_pad_bus, x0 + 15.52, y_pad_bus + 2.5)
        counts[leg] = {"via1": n1}
        b_edges.append((rt.right - 0.42, rt.right))
    lo, hi = min(e[0] for e in b_edges), max(e[1] for e in b_edges)
    _box(tc, ly, M1, lo, -2.0, hi, -1.0)
    for a, b in b_edges:
        _box(tc, ly, M1, a, -2.0, b, 1.0)
    _text(tc, ly, M1_LABEL, "vcm", lo + 0.5, -1.5)
    ly.write(gds)
    return counts


def check_pad_cell(gds, top, nets, placed_blocks, netlist_net_set):
    """Measure the routed GDS and check its placement and metal connectivity.

    `nets` maps each net to its probes as (layer, x, y) tuples. Add the diode
    Metal1 supply and Metal3 rail probes from the labels in the GDS itself.
    Group probes by case-insensitive SPICE net name for both coverage and
    metal connectivity. The probe set must be the subckt's nets, both ways
    (`netlist_net_set`).
    """
    import klayout.db as db

    ly = db.Layout()
    ly.read(gds)
    cell = ly.cell(top)
    bbox = cell.dbbox()
    placed = {block["id"]: block["placed_cell_name"] for block in placed_blocks}
    block_count = assert_blocks_disjoint(top, ly, cell, placed)

    probes_by_net = {}
    for net, points in nets.items():
        probes_by_net.setdefault(net.lower(), []).extend(points)
    for (net, _leg), (_pin, point) in diode_m1_supplies(ly, cell).items():
        probes_by_net[net].append((M1, point.x, point.y))
    rail_labels = [s.dtext for s in cell.shapes(ly.layer(*M3_LABEL)).each()
                   if s.is_text() and s.dtext.string in ("vdd", "vss")]
    if sorted(label.string for label in rail_labels) != ["vdd", "vss"]:
        raise RuntimeError(f"{top}: expected one Metal3 label per supply rail")
    for label in rail_labels:
        probes_by_net[label.string].append((M3, label.x, label.y))

    def pin_at(layer, point):
        x, y = point
        return x, y, layer

    probe_nets = [{"net": net, "pins": [(layer, (x, y)) for layer, x, y in points]}
                  for net, points in probes_by_net.items()]
    probe_cover = assert_probes_are_netlist(top, netlist_net_set, probe_nets)
    _, root_at = metal_components(ly, cell)
    connectivity = assert_nets_connected(top, probe_nets, pin_at, root_at)
    return {
        "metal_connectivity": {
            "nets": {net: len(points) for net, points in probes_by_net.items()},
            "components": connectivity["components"],
            "probes_vs_netlist": probe_cover,
        },
        "bbox_um": {"x0": bbox.left, "y0": bbox.bottom, "x1": bbox.right, "y1": bbox.top},
        "placement": {"blocks": block_count, "overlaps": 0},
    }


def inst_box(gds, top, prefix):
    """Placed bbox (x0, y0, x1, y1) um of the instance of `top` whose cell starts `prefix`."""
    import klayout.db as db
    ly = db.Layout()
    ly.read(gds)
    b = next(i for i in ly.cell(top).each_inst() if i.cell.name.startswith(prefix)).dbbox()
    return b.left, b.bottom, b.right, b.top


def pad_cell_nets(gds, top, legs, oy, res):
    """Net -> probe points for check_pad_cell. `res` maps leg -> {term: (resistor prefix,
    "A"|"B")} pairs that belong on that leg's pad net; the other terminals are probed as
    their own single-terminal nets by the caller."""
    nets = {"vdd": [], "vss": []}
    for leg, x0 in legs.items():
        d = diode_points(x0, oy)
        pad = [(M2, *d["pad_h"]), (M2, *d["pad_l"])]
        for prefix, term in res[leg]:
            x0_, y0_, x1_, y1_ = inst_box(gds, top, prefix)
            pad.append((M1, (x0_ + 0.2) if term == "A" else (x1_ - 0.2), (y0_ + y1_) / 2))
        nets[f"pad{leg}"] = pad
        nets["vdd"].append((M2, *d["vdd"]))
        nets["vss"].append((M2, *d["vss"]))
    return nets


def compose(out, cell, blocks, origins, pins):
    req = {"schema": "klt.gen_compose.request/1", "pdk": {"variant": PDK},
           "blocks": blocks,
           "placement": {"strategy": "explicit", "order": [b["id"] for b in blocks],
                         "origins_um": origins},
           "pins": pins,
           "options": {"cell_name": cell, "output": os.path.join(out, f"{cell}.gds")}}
    rp = os.path.join(out, cell, "compose.request.json")
    json.dump(req, open(rp, "w"), indent=1)
    res = run(["klt", "gen-compose", rp, "--format", "json"])
    res["diode_markers"] = add_diode_markers(os.path.join(out, f"{cell}.gds"), cell)
    return res


def pad_esd_resistors(devs):
    """Translate the two physical TX seam cards into one straight stripe per leg."""
    for name, leg in (("XRs0", "p"), ("XRs1", "n")):
        matches = [t for t in devs if t[0].lower() == name.lower()]
        if len(matches) != 1:
            raise ValueError(f"pad_esd: expected one {name} card, found {len(matches)}")
        card = call_nodes(matches[0])
        core, pad = f"c{leg}", f"pad{leg}"
        if [node.lower() for node in card["nodes"]] != [core, pad, "vss"]:
            raise ValueError(f"pad_esd.{name}: routing expects {core}, {pad}, vss")
        kv = {key.lower(): value for key, value in card["kv"].items()}
        if card["model"].lower() != "rsil" or float(kv.get("b", 0)) != 0 or float(kv.get("m", 1)) != 1:
            raise ValueError(f"pad_esd.{name}: expected rsil with b=0 and m=1")
        length_um = um(kv["l"])
        if length_um > MAX_RESISTOR_STRIPE_LENGTH_UM:
            raise ValueError(
                f"pad_esd.{name}: l={kv['l']} exceeds the single-stripe limit of {MAX_RESISTOR_STRIPE_LENGTH_UM:g} µm"
            )
        yield leg, core, pad, {"num": 1, "dummy": 0, "width_um": um(kv["w"]), "length_um": length_um}


def build_pad_esd(out):
    cell = "pad_esd"
    os.makedirs(os.path.join(out, cell), exist_ok=True)
    nl = os.path.join(REPO, "design/tx/netlists/pad_esd.spice")
    devs = netlist_devices(nl, cell)
    assert sum(t[0].startswith("XXPAD") for t in devs) == 2
    blocks, origins, pins = [], {}, []
    # one column per differential leg: seam resistor (core side) -> ESD pair -> bondpad
    for leg, core, pad, params in pad_esd_resistors(devs):
        x0 = 0.0 if leg == "p" else 100.0   # 100 um pad pitch
        rs = res_block(out, cell, f"Rs{leg}", params)
        blocks += [rs,
                   lib_block(f"Dh{leg}", "diodevdd_2kv", diode_ports("vdd")),
                   lib_block(f"Dl{leg}", "diodevss_2kv", diode_ports("vss")),
                   lib_block(f"PAD{leg}", "bondpad", [])]
        bb = rs["generator_report"]["bbox_um"]
        origins[f"Rs{leg}"] = {"x": x0 - bb["x0"], "y": 0.0 - bb["y0"]}
        origins[f"Dh{leg}"] = {"x": x0 - 2.12, "y": 15.0}
        origins[f"Dl{leg}"] = {"x": x0 + 14.0, "y": 15.0}
        origins[f"PAD{leg}"] = {"x": x0 + 20.0, "y": 15.0 + 37.05 + GAP + 40.0}
        pins += [{"net": core, "block": f"Rs{leg}", "port": "R0_A"},     # core-to-pad seam
                 {"net": pad, "block": f"Rs{leg}", "port": "R0_B"}]
    res = compose(out, cell, blocks, origins, pins)
    gds = os.path.join(out, f"{cell}.gds")
    legs = {"p": 0.0, "n": 100.0}
    strapped = strap_pad_net(gds, cell, legs)
    rails = strap_rails(gds, cell, legs, y_vdd=36.0, y_vss=40.0)
    nets = pad_cell_nets(gds, cell, legs, 15.0, {l: [(f"Rs{l}__", "B")] for l in legs})
    for l, x0 in legs.items():     # the bondpad plate (TM2) is on the pad net too
        nets[f"pad{l}"].append((TM2, x0 + 20.0, 76.0))
        x0_, y0_, x1_, y1_ = inst_box(gds, cell, f"Rs{l}__")
        nets[f"c{l}"] = [(M1, x0_ + 0.2, (y0_ + y1_) / 2)]     # seam resistor A: core side, own net
    return {"cell": cell, "blocks": len(blocks), "pins": [p["net"] for p in pins],
            "routed": "pad nets (resistor B, both diode PAD spines, bondpad) + vdd/vss rails",
            "pad_stack_vias": strapped, "rail_vias": rails,
            **check_pad_cell(gds, cell, nets, res["blocks"], netlist_nets(nl, cell))}


def build_rx_term_pad(out):
    cell = "rx_term_pad"
    os.makedirs(os.path.join(out, cell), exist_ok=True)
    nl = os.path.join(REPO, "design/rx/netlists/rx_term_pad.spice")
    devs = netlist_devices(nl, cell)
    assert {t[0] for t in devs if t[0].startswith("C")} == {"Cpad_p", "Cpad_n"}
    resistors = {t[0]: physical_resistor(t, pad=True) for t in devs if t[0].startswith("R")}
    blocks, origins, pins = [], {}, []
    for leg, (pad, inp) in {"p": ("padp", "inp"), "n": ("padn", "inn")}.items():
        x0 = 0.0 if leg == "p" else 60.0
        for name, end in ((f"Rt{leg}", "vcm"), (f"Rs{leg}", inp)):
            ref = resistors[name]
            if ref["nodes"] != [pad, end, "vss"]:
                raise ValueError(f"{cell}.{name}: routing expects {pad}, {end}, vss")
            _, params = gen_params(ref)
            blocks.append(res_block(out, cell, name, params))
        blocks += [lib_block(f"Du{leg}", "diodevdd_2kv", diode_ports("vdd")),
                   lib_block(f"Dd{leg}", "diodevss_2kv", diode_ports("vss"))]
        origins[f"Rt{leg}"] = {"x": x0, "y": 0.0}
        origins[f"Rs{leg}"] = {"x": x0, "y": 15.0}
        origins[f"Du{leg}"] = {"x": x0 - 2.12, "y": 30.0}
        origins[f"Dd{leg}"] = {"x": x0 + 14.0, "y": 30.0}
        pins += [{"net": pad, "block": f"Rs{leg}", "port": "R0_A"},
                 {"net": inp, "block": f"Rs{leg}", "port": "R0_B"},
                 {"net": "vcm", "block": f"Rt{leg}", "port": "R0_B"}]
    res = compose(out, cell, blocks, origins, pins)
    gds = os.path.join(out, f"{cell}.gds")
    legs = {"p": 0.0, "n": 60.0}
    pad_bus = strap_rx_nets(gds, cell, legs, 30.0, 64.0)
    rails = strap_rails(gds, cell, legs, y_vdd=51.0, y_vss=55.0)
    nets = pad_cell_nets(gds, cell, legs, 30.0,
                         {l: [(f"Rt{l}__", "A"), (f"Rs{l}__", "A")] for l in legs})
    nets["vcm"] = []
    for l in legs:
        x0_, y0_, x1_, y1_ = inst_box(gds, cell, f"Rt{l}__")
        nets["vcm"].append((M1, x1_ - 0.2, (y0_ + y1_) / 2))
        x0_, y0_, x1_, y1_ = inst_box(gds, cell, f"Rs{l}__")
        nets[f"in{l}"] = [(M1, x1_ - 0.2, (y0_ + y1_) / 2)]    # series resistor B: its own net
    return {"cell": cell, "blocks": len(blocks), "pins": [p["net"] for p in pins],
            "routed": "padp/padn, vcm, vdd, vss drawn; inp/inn are single-terminal cell ports",
            "pad_net_vias": pad_bus, "rail_vias": rails,
            **check_pad_cell(gds, cell, nets, res["blocks"], netlist_nets(nl, cell))}


def main():
    out = os.path.abspath(sys.argv[1])
    summary = {"pdk": PDK, "pr_gds": "libs.ref/sg13g2_pr/gds/sg13g2_pr.gds",
               "claims": "placed and routed (pad nets, vcm, vdd/vss rails drawn; inp/inn single-terminal ports); no LVS run, no 5 GHz claim; extracted interconnect C only",
               "cells": [build_pad_esd(out), build_rx_term_pad(out)]}
    json.dump(summary, open(os.path.join(out, "summary.json"), "w"), indent=1)
    scrub_host_paths(out)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
