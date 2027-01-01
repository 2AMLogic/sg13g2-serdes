"""Shared helpers for the analog layout generators under layout/analog/.

One `.subckt` netlist parser, one `klt` subprocess runner, one SPICE
length-to-micrometre converter and one host-path rewrite for the JSON records,
used by rx/gen_rx_cells.py, tx/gen_tx_core.py and pads/gen_pad_cells.py. The
device-to-`klt gen` mapping stays in each generator (it legitimately differs).
The generators run under `python3 -I`, so each puts this directory on sys.path
itself before importing.

The body-tie straps (issue #199) and the composed-route plan helpers below are
shared by the RX and TX per-cell routed generators.
"""
import json
import math
import os
import re
import subprocess
import sys

_UM = re.compile(r"([0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?)([unm]?)")
_UM_SCALE = {"u": 1.0, "n": 1e-3, "m": 1e3, "": 1e6}   # suffix -> um per unit; bare = metres


# ---------------------------------------------------------------------------
# sg13g2 body-tie straps (issue #199; the opamp canary's #57 precedent).
#
# `klt gen` at the pinned 0.9.0 draws no substrate/well-tie implant a
# `klt extract --deck sg13g2` recognises: mos_array's optional guard ring is
# bare Activ (no pSD/nSD marker, so every nfet body falls back to the deck's
# synthesized `vsubs` global and every pfet body to an anonymous well net),
# and `klt gen guard_ring` draws Cont off the 5 nm manufacturing grid
# (2AMLogic/klayout-tools#5231, fixed upstream after 0.9.0 by PR #5235).
# The curated deck derives a tie from the doping implant instead:
# tap_pplus pSD (14,0) on Activ outside every NWell is a substrate tie,
# tap_nplus nSD (7,0) on Activ inside an NWell is a well tie. These helpers
# draw that geometry directly, on-grid, sized from the same curated-deck rules
# `klt drc --deck sg13g2` checks.
#
# The curated deck does not check the implant against the diffusion it marks
# (pSD.c1 / Cnt.g2 are among its "not transcribed" rules,
# 2AMLogic/klayout-tools#7640), so a substrate strap drawn with its pSD
# coincident with the Activ is `clean` there and fails both rules under the
# foundry's own deck, IHP-Open-PDK v0.3.0 `run_drc.py` (issue #359). The strap
# is sized from both decks, and the routed cells are run through the foundry
# deck as well (scripts/analog-foundry-drc.sh).
# ---------------------------------------------------------------------------
DBU = 1000                                    # dbu per um (klt sg13g2 deck)
L_ACTIV, L_POLY, L_CONT = (1, 0), (5, 0), (6, 0)
L_PSD, L_NSD, L_NWELL = (14, 0), (7, 0), (31, 0)
L_M1, L_M1_LBL = (8, 0), (8, 25)
# Rule floors in um. The tie geometry is sized from these so each deck sees
# legal shapes by construction rather than by luck: the curated deck's
# (klayout_tools.decks.sg13g2.DECK at klt 0.9.0) and, where it transcribes no
# rule, the foundry deck's (IHP-Open-PDK v0.3.0 rule_decks/feol).
R_CONT = 0.16              # cont.width.1: fixed square
R_CONT_S = 0.18
R_ACTIV_ENC_CONT = 0.07
R_NWELL_ENC_NACT = 0.31    # cover NW.d at reentrant corners where the well strap joins the bar
R_PSD_ENC_PACT = 0.03      # foundry pSD.c1: pSD enclosure of P+Activ in PWell (the foundry ptap's own value)
R_PSD_ENC_CONT = 0.09      # foundry Cnt.g2: pSD overlap of Cont on pSD-Activ


def _g(v):
    """um float snapped to the 10 nm manufacturing grid."""
    return round(round(v * DBU / 10.0) * 10) / DBU


def _d(v):
    """um -> on-grid dbu int."""
    return int(round(_g(v) * DBU))


def snap_up_to_drawing_grid(coordinate_um):
    """Round a placement coordinate up to the SG13G2 5 nm grid."""
    ticks_per_um = DBU // 5
    ticks = round(coordinate_um * ticks_per_um)
    snapped_um = ticks / ticks_per_um
    return snapped_um if snapped_um >= coordinate_um else (ticks + 1) / ticks_per_um


def draw_tie_strap(ly, cell, kind, x0, y0, w, h, net, port_name):
    """Draw one body-tie strap into `cell` (a klayout.db layout, um coords).

    kind "sub": Activ + pSD + Cont + Metal1 -- a substrate tie, its pSD the
    Activ box enlarged by R_PSD_ENC_PACT (the foundry pSD.c1 floor, which the
    curated deck does not check); the caller must keep it outside every NWell
    (asserted later on the composed layout).
    kind "well": Activ + nSD inside its own NWell + Cont + Metal1 -- a well
    tie; the caller merges this NWell with the pfet wells (overlay_nwell_merge).

    All shapes land on the 10 nm manufacturing grid. Returns the
    gen-compose `blocks[].cell.ports[]` entry for the Metal1 landing pad.
    """
    import klayout.db as kdb
    if kind not in ("sub", "well"):
        raise ValueError(kind)
    x0, y0, w, h = (_g(v) for v in (x0, y0, w, h))
    act = kdb.Box(_d(x0), _d(y0), _d(x0 + w), _d(y0 + h))
    lay = {n: ly.layer(*l) for n, l in (
        ("act", L_ACTIV), ("psd", L_PSD), ("nsd", L_NSD), ("nw", L_NWELL),
        ("cont", L_CONT), ("m1", L_M1), ("lbl", L_M1_LBL))}
    cell.shapes(lay["act"]).insert(act)
    if kind == "sub":
        e = _d(R_PSD_ENC_PACT)
        cell.shapes(lay["psd"]).insert(act.enlarged(e, e))
    else:
        cell.shapes(lay["nsd"]).insert(act)
        cell.shapes(lay["nw"]).insert(act.enlarged(_d(R_NWELL_ENC_NACT)))
    # Contact centres, one grid step inside the stricter of the two enclosure
    # floors on both ends -- Activ around the Cont (activ.enclosing.cont.1,
    # 0.07 um) and pSD around the Cont (foundry Cnt.g2, 0.09 um less the pSD
    # overhang) -- so the 10 nm snap can never shave an enclosure below its
    # floor (the first scratch build stuck out 10 nm).
    m = max(R_ACTIV_ENC_CONT, R_PSD_ENC_CONT - R_PSD_ENC_PACT) + 0.01
    n = max(1, min(int((h - 2 * m - R_CONT) / (R_CONT + R_CONT_S + 0.02)) + 1, 12))
    if n > 1:
        step = (h - 2 * m - R_CONT) / (n - 1)
        ys = [y0 + m + R_CONT / 2 + i * step for i in range(n)]
    else:
        ys = [y0 + (h - R_CONT) / 2]
    for cy0 in ys:
        cy = _g(cy0)
        cell.shapes(lay["cont"]).insert(kdb.Box(
            _d(x0 + (w - R_CONT) / 2), _d(cy - R_CONT / 2),
            _d(x0 + (w + R_CONT) / 2), _d(cy + R_CONT / 2)))
    pad = act.enlarged(_d(0.05), _d(0.05))
    cell.shapes(lay["m1"]).insert(pad)
    cell.shapes(lay["lbl"]).insert(kdb.Text(net, act.center().x, act.center().y))
    return {"name": port_name, "layer": {"layer": L_M1[0], "datatype": L_M1[1]},
            "x_um": round(x0 + w / 2, 3), "y_um": round(y0 + h / 2, 3),
            "width_um": round(min(w, h), 3), "direction_deg": 90}


def write_tie_block(path, cell_name, kind, w, h, net, port_name="TAP"):
    """Write one standalone tie-strap GDS (a gen-compose `blocks[].cell` block)."""
    import klayout.db as kdb
    ly = kdb.Layout()
    ly.dbu = 0.001
    cell = ly.create_cell(cell_name)
    port = draw_tie_strap(ly, cell, kind, 0.0, 0.0, w, h, net, port_name)
    ly.write(path)
    return port


def default_tie_blocks(work, cell, well=True, *, extra_substrate_ties=(), extra_well_ties=()):
    """The body-tie straps a routed cell carries, as gen-compose blocks.

    With well=True (a cell with pfets): tie_vdd.gds (well tie, 1.5 x 3.0 um,
    net vdd) and tie_vss.gds (substrate tie, 1.5 x 2.5 um, net vss) under
    `work`. With well=False (a cell without an NWell, the HBT-only cells): the
    substrate tie alone by default. Each extra substrate tie id gets its own
    block with the same geometry. Returns the blocks and their placement order.
    """
    blocks = []
    straps = [("sub", "vss", 2.5, ("TIE_VSS", *extra_substrate_ties))]
    if well:
        straps.insert(0, ("well", "vdd", 3.0, ("TIE_VDD", *extra_well_ties)))
    for kind, net, height, names in straps:
        for name in names:
            gds = os.path.join(work, f"{name.lower()}.gds")
            cell_name = f"{cell}_{name.lower()}"
            port = write_tie_block(gds, cell_name, kind, 1.5, height, net)
            blocks.append({"id": name, "cell": {"gds_path": gds, "cell_name": cell_name, "ports": [port]}})
    return blocks, [block["id"] for block in blocks]


def _region(ly, cell, layer):
    import klayout.db as kdb
    return kdb.Region(kdb.RecursiveShapeIterator(ly, cell, ly.layer(*layer))).merged()


def overlay_nwell_merge(ly, cell, extra_nwell):
    """Merge every pfet NWell (and any tie NWell) into one region, assert it.

    Draws `extra_nwell` ([x0, y0, x1, y1] um boxes) into the NWell layer, then
    asserts the merged NWell region touching the tie strap is a single
    polygon: a disjoint pfet well would leave that pfet's body on an
    anonymous net and fail LVS with a symptom far from its cause.
    Returns the merged-region polygon count (== 1) for the summary.
    """
    import klayout.db as kdb
    lnw = ly.layer(*L_NWELL)
    for x0, y0, x1, y1 in extra_nwell:
        cell.shapes(lnw).insert(kdb.Box(_d(x0), _d(y0), _d(x1), _d(y1)))
    return _region(ly, cell, L_NWELL).count()


def assert_ties(ly, cell, exclude=None):
    """Assert the two tie invariants the whole body-tie scheme rests on.

    1. Substrate ties (pSD-marked active without a gate) lie outside NWell.
       Gate-crossed P+ active in NWell belongs to the PFETs.
    2. The well tie (nSD-marked Activ) lies inside an NWell: nSD outside a
       well is an nfet S/D diffusion, not a well tie.
    Returns (n_sub_ties, n_well_ties) found, so a tie silently missing from
    the composed layout fails loudly too (0, 0 is always wrong here).

    exclude: an optional kdb.Region (composed frame) removed from the
    substrate-tie count first -- the placed `npn13G2` blocks. The foundry HBT
    cell draws a full-cell pSD (14,0) over its n+ sub-collector, which this
    derivation would otherwise count as one substrate tie per column; an HBT
    has no body terminal to tie, and the exclusion is what keeps the count
    meaning "tie straps drawn". The two invariants are checked before the
    exclusion, so an HBT inside a well is still refused.
    """
    act, nw = _region(ly, cell, L_ACTIV), _region(ly, cell, L_NWELL)
    psd, nsd = _region(ly, cell, L_PSD), _region(ly, cell, L_NSD)
    # PFET diffusion now carries the same implant as a substrate tie.
    # Only the gate-crossed active islands inside NWell belong to PFETs.
    pfet = act.overlapping(_region(ly, cell, L_POLY)).inside(nw)
    p_tap = (psd & act) - pfet
    sub, well = p_tap - nw, (nsd & act) & nw
    stray_sub, stray_well = p_tap & nw, (nsd & act) - nw
    if not stray_sub.is_empty():
        raise AssertionError(f"substrate tie overlaps NWell ({stray_sub.area()} dbu^2)")
    if not stray_well.is_empty():
        raise AssertionError(f"well tie outside every NWell ({stray_well.area()} dbu^2)")
    if exclude is not None:
        sub = sub - exclude
    return sub.count(), well.count()


# ---------------------------------------------------------------------------
# npn13G2 terminal bridges (issue #127). `klt gen bjt_array` exposes each
# column's C, B and E as a 0.16 um Metal1 port in one column, with the
# emitter's own Metal2 bar 0.24 um from the C pad and 0.235 um from the B pad:
# a router landing on C or B from Metal2 is a `metal2.space.1` marker, and the
# one landing it does draw, onto E, drops a via into the foundry cell's via
# array (layout/analog/hbt-landing/records/2026-12-05-f99fd49). What works
# there is a generator-drawn Metal1 extension clear of the bar and the emitter
# port on the bar itself. A multi-column block repeats the 1 x 1 cell at a
# fixed pitch (read back and asserted below, never assumed), so one Metal1
# bridge per rail (C, B) and one Metal2 bridge (E) tie every column and expose
# each terminal where a route can land: at the block's west and east ends, and
# -- between two columns, over bare substrate -- a north stub on C or a south
# stub on B.
# ---------------------------------------------------------------------------
HBT_PITCH = 8.7                                # um between two columns of a bjt_array (npn13G2)
HBT_H = 7.11                                   # the block's height, um
HBT_Y = {"C": 4.46, "E": 3.325, "B": 2.19}     # terminal pad centre lines, block-local y (um)
L_M2, L_V1 = (10, 0), (19, 0)
#: the foundry pads a bridge lands on (terminal, layer, x0, y0, x1, y1), block-
#: local um, for column k at dx = HBT_PITCH * k. Checked before anything is drawn.
_HBT_PADS = (("C", L_M1, 2.425, 4.34, 4.275, 4.58), ("B", L_M1, 2.375, 2.07, 4.325, 2.31),
             ("E", L_M1, 3.0, 2.545, 3.7, 4.1), ("E", L_M2, 2.425, 2.545, 4.275, 4.1))
_HBT_EDGE = 0.4      # a bridge spans [0.4, W - 0.4]: clear of the block's own edge
_HBT_ZONE = 2.0      # ... its end zones [0.4, 2.0] and [W - 2.0, W - 0.4] ...
_HBT_TALL = 0.40     # ... are this tall, so the router's 0.19 um cut keeps 0.105 um
_HBT_PAD_H = 0.24    # ... and over the columns a bridge keeps its pad's own height: the
                     # emitter's Metal1 pad is 0.24 um away and metal1.space.1 is 0.18
_HBT_PORT_X = 0.7    # the W / X ports sit this far inside the west / east edge
_HBT_STUB = 1.2      # a north / south stub reaches HBT_H + 1.2 / -1.2; its port 0.2 short


def hbt_width(cols):
    """Width (um) of a `bjt_array` (npn13G2) block of `cols` columns."""
    return round(6.7 + HBT_PITCH * (cols - 1), 3)


def hbt_terminal_bridges(gds, rep, cols, north=(), south=()):
    """Tie every column of a `klt gen bjt_array` (npn13G2) block; replace its ports.

    Reads the block's own GDS (`rep["gds_path"]`), asserts that every column
    carries the foundry pads the bridges land on, draws into the GDS and
    rewrites it: a Metal1 bridge across the C pads, one across the B pads and
    a Metal2 bridge across the emitter bars (the foundry via array joins each
    bar to its E pad). `rep["ports"]` then names, per terminal t in C, E, B:

        t_W, t_X     0.7 um in from the block's west / east edge on the
                     terminal's centre line (Metal1 for C and B, the emitter's
                     Metal2 for E), facing out of the block
        C_N<j>       for each gap j in `north` (0-based, between column j and
                     j+1): a Metal1 stub up from the C bridge to 1.2 um above
                     the block, facing north
        B_S<j>       for each gap j in `south`: a Metal1 stub down from the B
                     bridge to 1.2 um below it, facing south

    and `rep["hbt_bridges"]` records what was drawn. A plan routes to any
    subset of the ports; an unused one is never routed to. Two ports of one
    terminal are one node by the bridge between them, but gen-compose models
    a block by its ports alone: a plan that routes to both ends of a C or B
    bridge names a leg between them on layer_role "metal", which is drawn on
    the bridge itself. A plan never routes to both E ends -- the foundry
    emitter pads carry no port, so a leg over them is refused as a short, the
    same reason the bridge cannot be left to the router.

    Returns `rep`. Raises AssertionError when the block is not the pad pattern
    the bridges are drawn for, or when a bridge or stub fails to merge with
    every pad it must carry.
    """
    import klayout.db as kdb
    north, south = tuple(north), tuple(south)
    for j in north + south:
        if not 0 <= j < cols - 1:
            raise ValueError(f"hbt_terminal_bridges: gap {j} outside a {cols}-column block")
    W = hbt_width(cols)
    b = rep["bbox_um"]
    if (b["x0"], b["y0"], b["x1"], b["y1"]) != (0.0, 0.0, W, HBT_H):
        raise AssertionError(f"hbt_terminal_bridges: block bbox {b} is not the {cols}-column "
                             f"npn13G2 pattern [0, 0, {W}, {HBT_H}]")
    ly = kdb.Layout()
    ly.read(gds)
    tc = ly.top_cell()
    m1, m2 = ly.layer(*L_M1), ly.layer(*L_M2)

    def region(layer):
        return kdb.Region(kdb.RecursiveShapeIterator(ly, tc, ly.layer(*layer))).merged()

    def covered(reg, box):
        return (reg & kdb.Region(box)).area() == kdb.Region(box).area()

    # the foundry pads, column by column, before anything is drawn (the
    # foundry cell sits on the 5 nm grid: no 10 nm snap on anything read back)
    d = lambda v: int(round(v * DBU))
    r1, r2 = region(L_M1), region(L_M2)
    for k in range(cols):
        dx = HBT_PITCH * k
        for t, layer, x0, y0, x1, y1 in _HBT_PADS:
            box = kdb.Box(d(x0 + dx), d(y0), d(x1 + dx), d(y1))
            if not covered(r1 if layer == L_M1 else r2, box):
                raise AssertionError(f"hbt_terminal_bridges: column {k + 1} has no {t} pad at "
                                     f"{[x0 + dx, y0, x1 + dx, y1]} um on {layer}")

    xs, xe, zw, ze = d(_HBT_EDGE), d(W - _HBT_EDGE), d(_HBT_ZONE), d(W - _HBT_ZONE)
    tall, pad_h = d(_HBT_TALL), d(_HBT_PAD_H)
    drawn = {L_M1: [], L_M2: []}
    for t in ("C", "B"):
        yc = d(HBT_Y[t])
        for x0, y0, x1, y1 in ((xs, yc - tall // 2, zw, yc - tall // 2 + tall),
                               (zw, yc - pad_h // 2, ze, yc - pad_h // 2 + pad_h),
                               (ze, yc - tall // 2, xe, yc - tall // 2 + tall)):
            tc.shapes(m1).insert(kdb.Box(x0, y0, x1, y1))
            drawn[L_M1].append([v / DBU for v in (x0, y0, x1, y1)])
    ye = d(HBT_Y["E"])
    tc.shapes(m2).insert(kdb.Box(xs, ye - d(_HBT_TALL) // 2, xe, ye + d(_HBT_TALL) // 2))
    drawn[L_M2].append([v / DBU for v in (xs, ye - d(_HBT_TALL) // 2, xe, ye + d(_HBT_TALL) // 2)])
    ports = []
    for t in ("C", "E", "B"):
        layer, w = (L_M2, _HBT_TALL) if t == "E" else (L_M1, 0.16)
        for side, x, deg in (("W", _HBT_PORT_X, 180), ("X", round(W - _HBT_PORT_X, 3), 0)):
            ports.append({"name": f"{t}_{side}", "x_um": x, "y_um": HBT_Y[t], "width_um": w,
                          "direction_deg": deg, "layer": {"layer": layer[0], "datatype": layer[1]}})
    stub_w = d(_HBT_TALL)
    # the centre of the gap between column j's pads and column j + 1's: the C
    # pads end at 4.275 and restart at 11.125, the B pads at 4.325 / 11.075
    gap_x = lambda j: round((4.325 + 2.375 + HBT_PITCH) / 2 + HBT_PITCH * j, 3)
    for j in north:
        x = gap_x(j)
        box = kdb.Box(d(x) - stub_w // 2, d(HBT_Y["C"]) - pad_h // 2, d(x) + stub_w // 2, d(HBT_H + _HBT_STUB))
        tc.shapes(m1).insert(box)
        drawn[L_M1].append([v / DBU for v in (box.left, box.bottom, box.right, box.top)])
        ports.append({"name": f"C_N{j}", "x_um": x, "y_um": round(HBT_H + _HBT_STUB - 0.2, 3), "width_um": _HBT_TALL,
                      "direction_deg": 90, "layer": {"layer": L_M1[0], "datatype": L_M1[1]}})
    for j in south:
        x = gap_x(j)
        box = kdb.Box(d(x) - stub_w // 2, d(-_HBT_STUB), d(x) + stub_w // 2, d(HBT_Y["B"]) + pad_h // 2)
        tc.shapes(m1).insert(box)
        drawn[L_M1].append([v / DBU for v in (box.left, box.bottom, box.right, box.top)])
        ports.append({"name": f"B_S{j}", "x_um": x, "y_um": round(-_HBT_STUB + 0.2, 3), "width_um": _HBT_TALL,
                      "direction_deg": 270, "layer": {"layer": L_M1[0], "datatype": L_M1[1]}})
    # every bridge is one polygon carrying every pad it must, and every emitter
    # pad reaches its Metal2 bar through the foundry via array
    r1, r2, rv = region(L_M1), region(L_M2), region(L_V1)
    for t in ("C", "B"):
        yc = d(HBT_Y[t])
        chain = r1.interacting(kdb.Region(kdb.Box(xs, yc - tall // 2, zw, yc + tall // 2)))
        if chain.count() != 1 or chain.bbox().left != xs or chain.bbox().right != xe:
            raise AssertionError(f"hbt_terminal_bridges: the {t} bridge is {chain.count()} polygon(s) "
                                 f"spanning {chain.bbox()}, not one chain across [{_HBT_EDGE}, {W - _HBT_EDGE}]")
    if r2.count() != 1 or r2.bbox().left != xs or r2.bbox().right != xe:
        raise AssertionError(f"hbt_terminal_bridges: the E bridge is {r2.count()} polygon(s) spanning {r2.bbox()}")
    for k in range(cols):
        box = kdb.Region(kdb.Box(d(3.0 + HBT_PITCH * k), d(2.545), d(3.7 + HBT_PITCH * k), d(4.1)))
        if rv.interacting(box).interacting(r2).is_empty():
            raise AssertionError(f"hbt_terminal_bridges: column {k + 1}'s emitter pad has no via onto its Metal2 bar")
    ly.write(gds)
    rep["ports"] = ports
    rep["hbt_bridges"] = {"cols": cols, "north": list(north), "south": list(south),
                          "metal1_um": drawn[L_M1], "metal2_um": drawn[L_M2],
                          "ports": [p["name"] for p in ports]}
    return rep


#: A block's gen-compose `orientation` (klt 0.9.0 `blocks[].orientation`) ->
#: the flip it applies to a point of the block's own local frame, about the
#: block's own origin and before the placement origin translates it, and the
#: `direction_deg` remap that goes with it (a mirrored block's port keeps
#: facing out of the block).
_ORIENT = {
    "none": (lambda x, y: (x, y), {0: 0, 90: 90, 180: 180, 270: 270}),
    "mirror_x": (lambda x, y: (-x, y), {0: 180, 90: 90, 180: 0, 270: 270}),
    "mirror_y": (lambda x, y: (x, -y), {0: 0, 90: 270, 180: 180, 270: 90}),
    "rotate_180": (lambda x, y: (-x, -y), {0: 180, 90: 270, 180: 0, 270: 90}),
}


def composed_pin(block, port, reports, origins, orientation="none"):
    """Composed-frame (x, y, width, direction, layer) of a placed block's port (um).

    orientation is the block's gen-compose `orientation` (default "none"): the
    port's own position is flipped about the block's origin first. layer is
    the port's own (layer, datatype) pair as its block reports it."""
    rep, o = reports[block], origins[block]
    flip, turn = _ORIENT[orientation]
    for p in rep["ports"]:
        if p["name"] == port:
            x, y = flip(p["x_um"], p["y_um"])
            return {"x": round(o["x"] + x, 3), "y": round(o["y"] + y, 3),
                    "width": p.get("width_um", 0.2),
                    "dir": turn.get(p.get("direction_deg", 90)),
                    "layer": (p["layer"]["layer"], p["layer"]["datatype"])}
    raise KeyError(f"{block}.{port}")


def bbox_um(rep, o, orientation="none"):
    """Placed bbox (x0, y0, x1, y1) of a block, um, composed frame; the
    block's own bbox is flipped about its origin per its gen-compose
    `orientation` before the placement origin translates it."""
    b = rep["bbox_um"]
    flip = _ORIENT[orientation][0]
    x0, y0 = flip(b["x0"], b["y0"])
    x1, y1 = flip(b["x1"], b["y1"])
    return (round(o["x"] + min(x0, x1), 3), round(o["y"] + min(y0, y1), 3),
            round(o["x"] + max(x0, x1), 3), round(o["y"] + max(y0, y1), 3))


def bbox_origin(rep, x0, y0, orientation="none"):
    """The placement origin that puts a block's bbox lower-left at (x0, y0).

    The inverse of bbox_um for the corner: a mirrored or rotated block hangs
    off the other side of its origin (mirror_x occupies [x - x1, x - x0]), so
    a plan that thinks in placed edges places through this."""
    b = rep["bbox_um"]
    flip = _ORIENT[orientation][0]
    fx0, fy0 = flip(b["x0"], b["y0"])
    fx1, fy1 = flip(b["x1"], b["y1"])
    return {"x": round(x0 - min(fx0, fx1), 3), "y": round(y0 - min(fy0, fy1), 3)}


def um(v):
    """SPICE length -> micrometres. Suffix u (micro), n (nano), m (milli), or a
    bare number in metres (exponent form allowed). Anything else raises."""
    m = _UM.fullmatch(v)
    if not m:
        raise ValueError(f"unsupported SPICE length {v!r}")
    return float(m.group(1)) * _UM_SCALE[m.group(2)]


def spice_statements(path):
    """Yield each logical SPICE statement as tokens, stripping comments before joining lines."""
    pending = []
    with open(path) as source:
        for number, line in enumerate(source, start=1):
            line = re.split(r"(?:^|\s)\$", line, maxsplit=1)[0].strip()
            if not line or line.startswith("*"):
                continue
            if line.startswith("+"):
                if not pending:
                    raise ValueError(f"{path}:{number}: SPICE continuation has no preceding statement")
                pending.extend(line[1:].split())
                continue
            if pending:
                yield pending
            pending = line.split()
    if pending:
        yield pending


def parse_subckts(path):
    """-> {subckt: {"ports": [net, ...], "devs": [[token, ...], ...]}}.
    Each statement inside a subckt is one device token list.
    Names must be unique ignoring case. Nested definitions are unsupported."""
    cells, current = {}, None
    seen_names = set()
    for t in spice_statements(path):
        d = t[0].lower()
        if d == ".subckt":
            if current is not None:
                raise ValueError(f"{path}: nested SPICE subcircuit {t[1]!r} inside {current!r} is unsupported")
            current = t[1]
            if current.lower() in seen_names:
                raise ValueError(f"{path}: duplicate SPICE subcircuit {current!r}")
            seen_names.add(current.lower())
            cells[current] = {"ports": t[2:], "devs": []}
        elif d == ".ends":
            current = None
        elif current is not None:
            cells[current]["devs"].append(t)
    return cells


def call_nodes(tokens):
    """One subckt device line -> {name, model, nodes, kv}: the model is the
    subckt named by the last positional token, `nodes` the nets ahead of it
    in call order (the terminals assert_plan_is_netlist checks a plan
    against) and `kv` the name=value parameters."""
    nodes = [x for x in tokens[1:] if "=" not in x]
    return {"name": tokens[0], "model": nodes[-1], "nodes": nodes[:-1],
            "kv": dict(x.split("=") for x in tokens if "=" in x)}


def subckt_nets(ports, devs):
    """-> the set of nets a parsed subckt names: its ports and every device node.
    devs: parse_subckts token lists. An X line's nodes are the positional tokens
    ahead of its model (call_nodes). R, C and L have two leading node tokens.
    Raise for any other statement inside the subckt."""
    nets = set(ports)
    for tokens in devs:
        name = tokens[0]
        kind = name[0].upper()
        if kind == "X":
            nets.update(call_nodes(tokens)["nodes"])
        elif kind in {"R", "C", "L"}:
            nets.update(tokens[1:3])
        else:
            raise ValueError(f"unsupported SPICE statement {name!r} in pad net coverage")
    return nets


def assert_probes_are_netlist(cell, netlist_nets, probe_nets):
    """Raise unless the connectivity probes cover the netlist, in both directions.

    assert_nets_connected proves each probed net is one piece of metal, so its
    digest counts the probe set; this ties that set to the netlist so an
    unprobed net cannot read as a clean one (the assert_plan_is_netlist
    contract, applied to probes).
    netlist_nets: subckt_nets(...). probe_nets: the {"net", "pins"} list handed
    to assert_nets_connected -- a net with no pins is no probe. Match SPICE
    net names case-insensitively.
    -> a digest for the record: {"netlist_nets", "probed_nets"}.
    """
    netlist_nets = {net.lower() for net in netlist_nets}
    probed = {n["net"].lower() for n in probe_nets if n["pins"]}
    bad = [f"{net} is probed but is not a netlist net" for net in sorted(probed - netlist_nets)]
    bad += [f"{net} is a netlist net with no probe" for net in sorted(netlist_nets - probed)]
    if bad:
        raise AssertionError(f"{cell}: connectivity probes are not the netlist:\n  " + "\n  ".join(bad))
    return {"netlist_nets": len(netlist_nets), "probed_nets": len(probed)}


def run_klt(args, **kw):
    """Run a klt command, parse its JSON stdout. Exit 0 or 3 is OK, else exit."""
    r = subprocess.run(args, capture_output=True, text=True, **kw)
    if r.returncode not in (0, 3):
        sys.exit(f"{' '.join(args)} failed ({r.returncode}):\n{r.stderr}{r.stdout}")
    return json.loads(r.stdout)


def gen_part(gen, params, cell_name, gds):
    """Generate a routed device part and report its final placement bounds."""
    rep = run_klt(["klt", "gen", gen, "--pdk", "ihp-sg13g2", "--params", json.dumps(params),
                   "--cell-name", cell_name, "-o", gds, "--format", "json"])
    rep["gds_path"] = gds
    if gen == "mos_array" and params["flavor"] == "pfet":
        # Backport the LV SG13G2 mos_array masks from klayout-tools#7535 to
        # the pinned 0.9.0. These parts contain only the device (no ring).
        import klayout.db as kdb
        ly = kdb.Layout()
        ly.read(gds)
        cell = ly.cell(cell_name)
        active = _region(ly, cell, L_ACTIV)
        if active.is_empty():
            raise ValueError(f"{cell_name}: empty PFET active")
        # The pinned array has vertical gate stripes ending flush with active
        # on one side. Extend only the channel stripes for Gat.c (end cap).
        gate = active & _region(ly, cell, L_POLY)
        cell.shapes(ly.layer(*L_POLY)).insert(gate.sized(0, round(0.18 / ly.dbu), 2))
        # pSD.c requires 0.18 um around active, pSD.i needs 0.30 um
        # around the gate. A single margin satisfies both on every finger.
        implant = active.sized(round(0.30 / ly.dbu))
        half_gap = round(0.31 / (2 * ly.dbu))  # close subminimum pSD.b gaps
        cell.shapes(ly.layer(*L_PSD)).insert(implant.sized(half_gap).sized(-half_gap))
        # Preserve the generator's well and enclose all LV diffusion (NW.c).
        well = _region(ly, cell, L_NWELL).bbox() + active.sized(round(0.31 / ly.dbu)).bbox()
        cell.shapes(ly.layer(*L_NWELL)).clear()
        cell.shapes(ly.layer(*L_NWELL)).insert(well)
        ly.write(gds)
        box = cell.dbbox()
        rep["bbox_um"] = dict(x0=box.left, y0=box.bottom, x1=box.right, y1=box.top)
        hints = rep["drc_hints"]
        hints["sd_implant_present"] = True
        hints["notes"] = [n for n in hints["notes"] if "no implant mask was drawn" not in n]
        hints["notes"].append("SG13G2 LV PFET pSD and NWell completed by layout_common.gen_part.")
    return rep


REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
# Consume keys with their colon so only string values are eligible for rewriting.
_JSON_STRING = re.compile(r'"(?:[^"\\]|\\.)*"(?P<key>\s*:)?')
# Each match spells one decoded character, including a UTF-16 surrogate pair.
_JSON_CHAR = re.compile(r'\\u[dD][89a-bA-B]..\\u[dD][c-fC-F]..|\\u....|\\.|.', re.DOTALL)


def scrub_host_paths(out, pdk_root=None):
    """Rewrite host paths in JSON values, preserving the bytes around each root.

    Prefer the output directory, then the configured PDK, then the checkout.
    A relative PDK_ROOT is relative to the generator's working directory.
    """
    out = os.path.abspath(out)
    if pdk_root is None:
        pdk_root = os.environ.get("PDK_ROOT")
    roots = {out: "."}
    if pdk_root:
        roots.setdefault(os.path.abspath(pdk_root), "$PDK_ROOT")
    roots.setdefault(REPO, "<repo>")

    # Paths also occur after whitespace in klt diagnostics ("read from /...").
    boundary = rf"(?={re.escape(os.sep)}|\Z)"
    prefixes = [re.escape(root) + ("" if root.endswith(os.sep) else boundary) for root in roots]
    path_root = re.compile(r"(?<!\S)(?:" + "|".join(prefixes) + ")")

    def rewrite_value(token):
        if token["key"]:
            return token[0]
        value = json.loads(token[0])
        matches = list(path_root.finditer(value))
        if not matches:
            return token[0]
        # Splice at decoded character offsets but retain the original spelling
        # of escapes everywhere outside the roots, even inside a changed value.
        chars = _JSON_CHAR.findall(token[0][1:-1])
        for match in reversed(matches):
            root = match[0]
            end = match.end()
            if root.endswith(os.sep) and end < len(value):
                end -= 1  # keep the filesystem root's separator before a descendant
            chars[match.start():end] = [roots[root]]
        return '"' + "".join(chars) + '"'

    for root, _, files in os.walk(out):
        for f in files:
            if f.endswith(".json"):
                p = os.path.join(root, f)
                with open(p, encoding="utf-8", newline="") as s:
                    txt = s.read()
                rewritten = _JSON_STRING.sub(rewrite_value, txt)
                if rewritten != txt:
                    with open(p, "w", encoding="utf-8", newline="") as s:
                        s.write(rewritten)


# ---------------------------------------------------------------------------
# Explicit per-net route-plan composition (issue #199, first split of #127).
#
# `klt gen-compose` at 0.9.0 supports everything a hand-specified plan needs
# (connectivity[].layer_role per net, legs[] with from_pin/to_pin and
# per-leg waypoints_um), but its automatic spanning-tree search cannot assign
# planes across mutually-crossing nets (2AMLogic/klayout-tools#1962). The
# helpers below express the whole plan in the request: every net names its
# plane and, for bundle nets, the exact legs it is drawn as, each steered
# through caller-chosen waypoints (trunk lines and lanes in the free corridors
# between device rows). Nothing is left to the automatic search except pins a
# plan deliberately does not cover.
#
# Three gates read the plan and the result back instead of trusting flags:
# assert_plan_is_netlist (before composing: the plan is the netlist, terminal
# by terminal), assert_plan_followed (the legs drawn are the legs planned) and
# assert_nets_connected (the drawn metal of every net is one component, and no
# component carries two nets).
# ---------------------------------------------------------------------------

#: A subckt device's SPICE nodes in call order -> the terminal of its `klt gen`
#: block that draws each one, or None where the block has no terminal for it
#: (a resistor's body node, an HBT's substrate node, a MOS body -- tied by the
#: tie straps, never a port).
NETLIST_TERMINALS = {
    "rsil": ("A", "B", None), "rppd": ("A", "B", None), "R": ("A", "B"), "cap_cmim": ("TOP", "BOT"),
    "npn13G2": ("C", "B", "E", None),
    "sg13_lv_nmos": ("D", "G", "S", None), "sg13_lv_pmos": ("D", "G", "S", None),
}


def port_terminal(model, port):
    """The NETLIST_TERMINALS[model] terminal a block port lands on: the device
    generators suffix it (U0_D, C0_TOP, R0_A, R1_B) and the HBT bridges
    prefix it (C_W, E_X, B_S1; hbt_terminal_bridges)."""
    return port.split("_")[0] if model == "npn13G2" else port.rsplit("_", 1)[-1]


def assert_plan_is_netlist(cell, ports, devs, nets, pins):
    """Raise unless the route plan is the netlist, terminal by terminal.

    An explicit plan routes the nets it names and nothing in gen-compose
    reads the netlist: the leg gate proves the drawn metal is the plan and
    the connectivity gate proves the plan's pins are joined, so a plan that
    puts one pin on the wrong net routes, passes both and would be published.
    LVS is what catches that where the engine extracts the devices, and none
    at klt 0.9.0 extracts npn13G2 (layout/analog/hbt-recognition); this is
    that check without an engine.

    ports: the subckt's ports. devs: its devices, each {name, model, nodes}
        with `nodes` in SPICE call order -- the block id is the device name.
        nets / pins: the plan, in compose_routed_cell's shape.
    1. every netlist device is placed and each of its drawn terminals sits on
       the node the netlist gives it;
    2. the plan names no net the netlist does not, and leaves no netlist net
       without a pin;
    3. each subckt port is a cell pin on its own net, and each cell pin is
       a planned pin on that net;
    4. a tie strap (a block named TIE_<rail>, or TIE_<rail>_<tag> for an
       additional strap on that rail) taps that rail.
    -> a digest for the record: {"devices", "terminals", "nets", "ports"}.
    """
    planned, bad = {}, []
    for n in nets:
        for b, p in n["pins"]:
            if (b, p) in planned:
                bad.append(f"{b}.{p} is planned on both {planned[(b, p)]} and {n['net']}")
            planned[(b, p)] = n["net"]
    netlist_nets, terminals = set(), 0
    for d in devs:
        b, m = d["name"], d["model"]
        if m not in NETLIST_TERMINALS:
            raise ValueError(f"{b}: no terminal order for device model {m!r}")
        netlist_nets.update(d["nodes"])
        mine = {p: net for (bb, p), net in planned.items() if bb == b}
        want = {t: node for node, t in zip(d["nodes"], NETLIST_TERMINALS[m]) if t is not None}
        if not mine:
            bad.append(f"{b} is in the netlist and the plan places none of it")
        for t, node in want.items():
            terminals += 1
            on = sorted({net for p, net in mine.items() if port_terminal(m, p) == t})
            if not on:
                bad.append(f"{b}.{t} is on {node} in the netlist and no plan pin lands on it")
            bad += [f"{b}.{t} is planned on {net}, the netlist has it on {node}"
                    for net in on if net != node]
        bad += [f"{b}.{p} is no terminal of a {m}" for p in mine if port_terminal(m, p) not in want]
    plan_nets = {n["net"] for n in nets}
    bad += [f"{net} is planned but is not a netlist net" for net in sorted(plan_nets - netlist_nets)]
    bad += [f"{net} is a netlist net with no plan pin" for net in sorted(netlist_nets - plan_nets)]
    pin_nets = [p["net"] for p in pins]
    bad += [f"port {net} has no cell pin" for net in sorted(set(ports) - set(pin_nets))]
    bad += [f"{p['block']}.{p['port']} is a cell pin for {p['net']}, a net that is not a subckt port"
            for p in pins if p["net"] not in ports]
    bad += [f"pin {net} is planned twice" for net in sorted(set(pin_nets)) if pin_nets.count(net) > 1]
    bad += [f"cell pin {p['net']} sits on {p['block']}.{p['port']}, planned on {planned.get((p['block'], p['port']))}"
            for p in pins if planned.get((p['block'], p['port'])) != p["net"]]
    devices = {d["name"] for d in devs}
    bad += [f"{b} is neither a netlist device nor a tie tapping its own rail (TIE_<rail>)"
            for b, _ in planned if b not in devices
            and not (b.startswith("TIE_") and planned.get((b, "TAP")) == b[4:].split("_")[0].lower())]
    if bad:
        raise AssertionError(f"{cell}: the route plan is not the netlist: " + "; ".join(bad))
    return {"devices": len(devs), "terminals": terminals, "nets": len(netlist_nets), "ports": len(ports)}


#: The curated sg13g2 deck's conductor and via stack (klayout_tools.decks.sg13g2
#: `metals` / `vias` at klt 0.9.0): Metal1 .. Metal5, TopMetal1, TopMetal2 and
#: the six vias between them -- every plane gen-compose draws on or drops
#: through, the cap terminals' Metal5 and TopMetal1 ports included.
SG13G2_METALS = ((8, 0), (10, 0), (30, 0), (50, 0), (67, 0), (126, 0), (134, 0))
SG13G2_VIAS = ((19, 0), (29, 0), (49, 0), (66, 0), (125, 0), (133, 0))


def metal_components(ly, cell, metals=SG13G2_METALS, vias=SG13G2_VIAS):
    """Union-find over the drawn metal of `cell` -> (n_nodes, root_at).

    Every merged conductor polygon on `metals` is a node; two nodes on
    neighbouring metals are joined wherever a polygon on the via between them
    overlaps both. Overlap in XY alone joins nothing, so a leg crossing
    another net's wire on another plane stays two components, and a device's
    own terminals (a resistor's two end pads, an HBT's C and E) stay separate
    nodes until metal and vias join them. root_at(layer, x, y) -> the
    component holding the polygon of `layer` (a (layer, datatype) pair) that
    contains (x, y) um, or None when none does. Needs no deck: it reads the
    stack as drawn, which is what makes it the connectivity evidence for a
    cell whose devices no engine at the pin recognises (npn13G2, klt 0.9.0).
    """
    import klayout.db as kdb
    regions = [kdb.Region(kdb.RecursiveShapeIterator(ly, cell, ly.layer(*m))).merged() for m in metals]
    offsets, n = [], 0
    for r in regions:
        offsets.append(n)
        n += r.count()
    index = [{p: i for i, p in enumerate(r.each())} for r in regions]
    parent = list(range(n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for k, via_layer in enumerate(vias):
        cuts = kdb.Region(kdb.RecursiveShapeIterator(ly, cell, ly.layer(*via_layer))).merged()
        for v in cuts.each():
            one = kdb.Region(v)
            ends = ([offsets[k] + index[k][p] for p in regions[k].overlapping(one).each()],
                    [offsets[k + 1] + index[k + 1][p] for p in regions[k + 1].overlapping(one).each()])
            for a in ends[0]:
                for b in ends[1]:
                    ra, rb = find(a), find(b)
                    if ra != rb:
                        parent[rb] = ra

    def root_at(layer, x, y):
        if layer not in metals:
            return None
        li = metals.index(layer)
        cx, cy = int(round(x * DBU)), int(round(y * DBU))
        probe = kdb.Region(kdb.Box(cx - 2, cy - 2, cx + 3, cy + 3))
        hits = [offsets[li] + index[li][p] for p in regions[li].overlapping(probe).each()]
        return find(hits[0]) if hits else None

    return n, root_at


def assert_nets_connected(cell, nets, pin_at, root_at):
    """Raise unless the drawn metal is the net list, net by net.

    For every net: each of its pins sits on a conductor polygon (pin_at(block,
    port) -> its composed (x, y, layer)), all of them on one component (an
    open is a pin the plan listed but no drawn metal joins), and that
    component carries no other net's pin (a short). A single-pin net checks
    only that its pin lands on metal. -> a digest for the record:
    {"nets", "pins", "components"}.
    """
    owner, bad = {}, []
    for n in nets:
        roots = set()
        for b, p in n["pins"]:
            x, y, layer = pin_at(b, p)
            r = root_at(layer, x, y)
            if r is None:
                bad.append(f"{n['net']}: {b}.{p} sits on no {layer} polygon")
                continue
            roots.add(r)
            other = owner.setdefault(r, n["net"])
            if other != n["net"]:
                bad.append(f"{n['net']} is shorted to {other} at {b}.{p}")
        if len(roots) > 1:
            bad.append(f"{n['net']}: its {len(n['pins'])} pins lie on {len(roots)} metal components")
    if bad:
        raise AssertionError(f"{cell}: drawn metal does not match the net list: " + "; ".join(bad))
    return {"nets": len(nets), "pins": sum(len(n["pins"]) for n in nets), "components": len(owner)}


def assert_plan_followed(cell, nets, res):
    """Raise unless the response draws exactly the legs the plan names.

    gen-compose reports a net `routed` when its pins end up connected, even if
    it rejected a planned leg and substituted a connection of its own, and a
    planned leg it never attempted is simply absent from the response. This
    checks the legs against the plan, not the net's `routed` flag: (1) no leg
    in the response may be unrouted (`routed` false), on a planned net or one
    left to the automatic search; (2) for a net that supplies legs, every
    response leg must be one of those planned pin pairs -- an extra leg is the
    router's substitute; (3) every planned leg must appear in the response --
    a missing pair is a connection the plan asked for that was not drawn. All
    three are an explicit-plan defect, never a pass.
    """
    planned = {n["net"]: {frozenset((tuple(lg["a"]), tuple(lg["b"]))) for lg in n["legs"]}
               for n in nets if n.get("legs")}
    drawn = {}
    bad = []
    for n in res.get("nets", []):
        name = n.get("net")
        for lg in n.get("legs", []):
            ps = [(p["block"], p["port"]) for p in lg.get("pins", [])]
            label = f"{name}: {ps[0][0]}.{ps[0][1]}-{ps[1][0]}.{ps[1][1]}" if len(ps) == 2 else str(name)
            if not lg.get("routed"):
                bad.append(f"{label} rejected ({str(lg.get('reason'))[:90]})")
            elif name in planned:
                pair = frozenset(ps) if len(ps) == 2 else None
                if pair not in planned[name]:
                    bad.append(f"{label} not in the plan (router substitute)")
                drawn.setdefault(name, set()).add(pair)
    for name, pairs in planned.items():
        for pair in sorted(pairs, key=sorted):
            if pair not in drawn.get(name, ()):
                (ab, ap), (bb, bp) = sorted(pair)
                bad.append(f"{name}: {ab}.{ap}-{bb}.{bp} planned but not drawn (missing from the response)")
    if bad:
        raise AssertionError(f"{cell}: explicit route plan not followed: " + "; ".join(bad))


def assert_blocks_disjoint(cell, ly, top, placed):
    """Raise unless no two placed blocks' drawn geometry overlaps; -> the block count.

    Two device bodies drawn over each other are a short between whatever
    nets they carry, and nothing else in the generator or the deck sees it:
    the metal gate reads conductors only, and a resistor body sits on layers
    the curated deck has no rule for (the first `clk_buf_quad` plan placed
    two loads of different chains over each other; every gate, `klt drc` and
    the PDK's own rule deck passed it). Read back from the composed GDS:
    every direct child cell of `top` is one placed block (`placed`: block id
    -> its placed cell name); on every drawing layer (datatype 0 -- pins and
    labels are not geometry) the merged shapes of two blocks must not share
    a positive area. Blocks of one net are not exempt: two devices never
    share drawn geometry.
    """
    import klayout.db as kdb
    index_of = {c.name: c.cell_index() for c in ly.each_cell()}
    missing = sorted(name for name in placed.values() if name not in index_of)
    if missing:
        raise AssertionError(f"{cell}: no placed cell {missing} in the composed GDS")
    by_index = {index_of[name]: b for b, name in placed.items()}
    shapes, drawn = {}, {}
    for inst in top.each_inst():
        index = inst.cell_index
        if index not in by_index or inst.is_regular_array() or inst.is_complex():
            raise AssertionError(f"{cell}: a placed block is not one plain instance (cell index {index})")
        trans = inst.trans
        for li in ly.layer_indexes():
            if ly.get_info(li).datatype != 0:
                continue
            if (index, li) not in shapes:
                shapes[(index, li)] = kdb.Region(ly.cell(index).begin_shapes_rec(li)).merged()
            if not shapes[(index, li)].is_empty():
                drawn.setdefault(by_index[index], {})[ly.get_info(li)] = \
                    shapes[(index, li)].transformed(trans)
    bad = []
    names = sorted(drawn)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            for info in sorted(set(drawn[a]) & set(drawn[b]), key=lambda i: (i.layer, i.datatype)):
                overlap = drawn[a][info] & drawn[b][info]
                if not overlap.is_empty():
                    bad.append(f"{a} and {b} overlap on {info.layer}/{info.datatype} "
                               f"over {overlap.area() * DBU ** -2:.3f} um^2")
    if bad:
        raise AssertionError(f"{cell}: placed blocks overlap: " + "; ".join(bad))
    return len(placed)


def compose_routed_cell(out, cell, pdk, blocks, order, origins, nets, pins,
                        nwell_merge_boxes, default_route=None,
                        expect_ties=(1, 1), expect_wells=1, subckt=None):
    """Compose one cell from an explicit plan; return (request, response).

    blocks: [{id, generator_report | cell}] -- device blocks are `klt gen`
        reports; tie straps are `blocks[].cell` entries (write_tie_block).
    nets: [{net, layer_role, pins: [[block, port], ...], legs:
        [{a: [block, port], b: [block, port], waypoints_um: [[x, y] |
        [x, y, "layer_role"], ...], layer_role (optional, per leg)}]}]
        -- every leg becomes one named gen-compose leg (from_pin/to_pin) with
        the given waypoints; legs are seeded before the automatic search. A
        waypoint triple changes the leg's plane there (gen-compose #2930). A
        net with one pin is a cell port on a single terminal: it is not sent
        to gen-compose (nothing to route; its `pins` label declares it) but
        its pin is still checked to land on metal.
    nwell_merge_boxes: [[x0, y0, x1, y1], ...] um boxes drawn into NWell after
        composition to merge the pfet wells and the well-tie strap into one
        region (a disjoint well would float its pfet bodies).
    expect_ties: (substrate ties, well ties) the cell must contain -- tie
        straps only: a placed `bjt_array` block's own pSD (the foundry cell's
        full-cell implant over its sub-collector) is excluded first;
    expect_wells: merged NWell polygon count the cell must contain (one well).
    subckt: the cell's {ports, devs} as parsed from the netlist; when given,
        assert_plan_is_netlist runs first, so a plan that is not the netlist
        is refused before anything is composed.
    After gen-compose the gates read the composed GDS back before it is
    rewritten in place: the legs drawn are the legs planned
    (assert_plan_followed), the tie / merged-well invariants hold with the
    expected counts (a dropped tie or a split well is never published), no
    two placed blocks' drawn geometry overlaps (assert_blocks_disjoint), and
    the drawn metal is the net list (assert_nets_connected: no open, no
    short). The response carries the netlist digest as `netlist_plan`, the
    tie counts as `body_ties`, the block count as `placement` and the
    connectivity digest as `metal_connectivity`.
    """
    import klayout.db as kdb
    plan_digest = assert_plan_is_netlist(cell, subckt["ports"], subckt["devs"], nets, pins) \
        if subckt else None
    work = os.path.join(out, cell)
    os.makedirs(work, exist_ok=True)
    conn = []
    for n in nets:
        if len(n["pins"]) < 2:
            continue    # a cell port on one terminal: its `pins` label declares it, nothing to route
        e = {"net": n["net"],
             "pins": [{"block": b, "port": p} for b, p in n["pins"]],
             "layer_role": n["layer_role"]}
        if n.get("legs"):
            e["legs"] = [{"from_pin": {"block": lg["a"][0], "port": lg["a"][1]},
                          "to_pin": {"block": lg["b"][0], "port": lg["b"][1]},
                          **({"layer_role": lg["layer_role"]} if lg.get("layer_role") else {}),
                          **({"waypoints_um": [[x if isinstance(x, str) else round(x, 3) for x in w]
                                               for w in lg["waypoints_um"]]}
                             if lg.get("waypoints_um") else {})}
                         for lg in n["legs"]]
        conn.append(e)
    req = {"schema": "klt.gen_compose.request/1", "pdk": {"variant": pdk},
           "blocks": blocks,
           "placement": {"strategy": "explicit", "order": order, "origins_um": origins},
           "connectivity": conn, "pins": pins,
           "routing": default_route or {"layer_role": "metal3", "width_um": 0.2},
           "options": {"cell_name": cell, "output": os.path.join(out, f"{cell}.gds")}}
    rp = os.path.join(work, "compose.request.json")
    json.dump(req, open(rp, "w"), indent=1)
    res = run_klt(["klt", "gen-compose", rp, "--format", "json"])
    res["netlist_plan"] = plan_digest
    json.dump(res, open(os.path.join(work, "compose.response.json"), "w"), indent=1)
    assert_plan_followed(cell, nets, res)
    gds = os.path.join(out, f"{cell}.gds")
    ly = kdb.Layout()
    ly.dbu = 0.001
    ly.read(gds)
    top = ly.cell(cell)
    reports = {b["id"]: b.get("generator_report") or b["cell"] for b in blocks}
    orient = {b["id"]: b.get("orientation", "none") for b in blocks}
    nwell_polys = overlay_nwell_merge(ly, top, nwell_merge_boxes)
    hbt = kdb.Region()
    for b in blocks:
        rep = b.get("generator_report")
        if rep and rep.get("generator") == "bjt_array":
            x0, y0, x1, y1 = bbox_um(rep, origins[b["id"]], orient[b["id"]])
            hbt += kdb.Box(int(round(x0 * DBU)), int(round(y0 * DBU)),
                           int(round(x1 * DBU)), int(round(y1 * DBU)))
    n_sub, n_well = assert_ties(ly, top, hbt if not hbt.is_empty() else None)
    if (n_sub, n_well) != tuple(expect_ties):
        raise AssertionError(f"{cell}: body ties (substrate, well) = {(n_sub, n_well)}, "
                             f"expected {tuple(expect_ties)}")
    if nwell_polys != expect_wells:
        raise AssertionError(f"{cell}: merged NWell has {nwell_polys} polygon(s), "
                             f"expected {expect_wells} (a split well floats a pfet body)")
    res["placement"] = {"blocks": assert_blocks_disjoint(
        cell, ly, top, {b["id"]: b["placed_cell_name"] for b in res["blocks"]}), "overlaps": 0}

    def pin_at(block, port):
        pos = composed_pin(block, port, reports, origins, orient[block])
        return pos["x"], pos["y"], pos["layer"]

    _, root_at = metal_components(ly, top)
    res["body_ties"] = {"substrate_ties": n_sub, "well_ties": n_well,
                        "merged_nwell_polygons": nwell_polys,
                        "hbt_blocks_excluded": sum(1 for b in blocks
                                                   if (b.get("generator_report") or {}).get("generator") == "bjt_array")}
    res["metal_connectivity"] = assert_nets_connected(cell, nets, pin_at, root_at)
    ly.write(gds)
    return req, res


def route_plan_summary(res):
    """Human-auditable digest of one compose_routed_cell response."""
    out = []
    for n in res.get("nets", []):
        legs = []
        for l in n.get("legs", []):
            ps = l.get("pins") or []
            a, b = (ps + [{}] * 2)[:2]
            legs.append(f"{a.get('block')}.{a.get('port')}-{b.get('block')}.{b.get('port')}"
                        f"{'=ok' if l.get('routed') else '=' + str(l.get('reason'))[:80]}")
        out.append({"net": n.get("net"), "status": n.get("status"),
                    "routed": n.get("routed"), "legs": legs})
    return out


def routed_cell_summary(cell, n_devices, nets, pins, res):
    """The plan.json / summary.json entry for one explicitly routed cell, from
    the plan (`nets`, `pins`) and the compose_routed_cell response (`res`)."""
    return {"cell": cell, "devices": n_devices, "explicit_route_plan": True,
            "planes": {n["net"]: n["layer_role"] for n in nets},
            "netlist_plan": res.get("netlist_plan"),
            "nets_routed": [n["net"] for n in res.get("nets", []) if n.get("routed")],
            "nets_unrouted": [{"net": n["net"], "status": n.get("status")}
                              for n in res.get("nets", []) if not n.get("routed")],
            "nets_pin_only": [n["net"] for n in nets if len(n["pins"]) < 2],
            "legs": route_plan_summary(res),
            "body_ties": res.get("body_ties"),
            "placement": res.get("placement"),
            "metal_connectivity": res.get("metal_connectivity"),
            "pins_labelled": [p["net"] for p in pins],
            "ports_without_pin": []}


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3) or not os.path.isdir(sys.argv[1]):
        sys.exit(f"usage: {sys.argv[0]} <record-dir> [pdk-root]")
    scrub_host_paths(sys.argv[1], sys.argv[2] if len(sys.argv) == 3 else None)


# ---- shared by tx/gen_tx_core.py and rx/gen_rx_cells.py (issue #127) ----
def parse(path):
    """Shared subckt parse. Each X-prefixed device line becomes call_nodes'
    {name, model, nodes, kv} (layout_common); a subckt is then {ports, devs}."""
    subs = parse_subckts(path)
    for sub in subs.values():
        sub["devs"] = [call_nodes(t) for t in sub["devs"] if t[0].startswith("X")]
    return subs


# Repository policy for segmenting rsil and rppd bodies, shared by TX and RX since #358.
MAX_RESISTOR_STRIPE_LENGTH_UM = 40.0


def gen_params(d, *, snap_resistor_length=False):
    kv, m = d["kv"], d["model"]
    if m in ("sg13_lv_nmos", "sg13_lv_pmos"):
        ng = int(kv.get("ng", 1))
        return "mos_array", {"w_um": um(kv["w"]) / ng, "l_um": um(kv["l"]), "fingers": ng, "rows": 1, "cols": 1,
                             "dummy": 0, "topology": "array", "gate_contact": True,
                             "flavor": "nfet" if m.endswith("nmos") else "pfet"}
    if m in ("rsil", "rppd"):
        total, w = um(kv["l"]), um(kv["w"])
        n = max(1, math.ceil(total / MAX_RESISTOR_STRIPE_LENGTH_UM))
        length = total / n
        if snap_resistor_length:
            # klt 0.9.0 snaps these bodies to 1 nm. The foundry requires 5 nm.
            length = snap_up_to_drawing_grid(length)
        return "res_array", {"length_um": length, "width_um": w, "num": n, "dummy": 0, "rows": n,
                             "series": n > 1, "snap": True,
                             # res_array has no rsil flavour on sg13g2 (generic/rhigh/rppd): rsil
                             # bodies are drawn as the generic poly flavour (tool gap, see PR).
                             "flavor": "rppd" if m == "rppd" else "generic"}
    if m == "cap_cmim":
        return "cap_array", {"plate_w_um": um(kv["w"]), "plate_h_um": um(kv["l"]), "num": 1}
    if m == "npn13G2":
        return "bjt_array", {"flavor": "npn13G2", "rows": 1, "cols": int(kv.get("Nx", 1)), "dummy": 0,
                             "topology": "array", "add_collector_ring": False}
    raise SystemExit(f"unsupported device model {m} ({d['name']})")


def klt_on_path(klt):
    """compose_routed_cell resolves "klt" from PATH; the regen script passes
    the repo venv binary explicitly, so put its directory first."""
    os.environ["PATH"] = os.path.dirname(os.path.abspath(klt)) + os.pathsep + os.environ["PATH"]


class Plan:
    """One routed cell under construction: its device blocks and placement."""

    def __init__(self, cell, spec, out):
        self.cell, self.spec = cell, spec
        self.work = os.path.join(out, cell)
        os.makedirs(self.work, exist_ok=True)
        self.reports, self.blocks, self.order, self.origins, self.orient = {}, [], [], {}, {}

    def dev(self, name, orient=None, north=(), south=(), *, snap_resistor_length=False):
        """`klt gen` device `name` of the subckt (an HBT with its bridges)."""
        d = next(d for d in self.spec["devs"] if d["name"] == name)
        gen, params = gen_params(d, snap_resistor_length=snap_resistor_length)
        gds = os.path.join(self.work, f"{name}.gds")
        rep = gen_part(gen, params, f"{self.cell}_{name}", gds)
        if gen == "bjt_array":
            hbt_terminal_bridges(gds, rep, int(d["kv"].get("Nx", 1)), north, south)
        self.reports[name] = rep
        if orient:
            self.orient[name] = orient
        self.blocks.append({"id": name, "generator_report": rep,
                            **({"orientation": orient} if orient else {})})
        self.order.append(name)
        return rep

    def place(self, name, x0, y0):
        """Put block `name`'s bbox lower-left corner at (x0, y0), um."""
        self.origins[name] = bbox_origin(self.reports[name], x0, y0, self.orient.get(name, "none"))

    def ties(self, well=True):
        """The cell's body-tie strap(s) (layout_common.default_tie_blocks)."""
        tie_blocks, tie_order = default_tie_blocks(self.work, self.cell, well)
        self.blocks += tie_blocks
        self.order += tie_order
        for b in tie_blocks:
            self.reports[b["id"]] = b["cell"]

    def well_tie(self, name):
        """One more well-tie strap `name` (TIE_VDD_<tag>): a second NWell's tie."""
        gds = os.path.join(self.work, f"{name.lower()}.gds")
        port = write_tie_block(gds, f"{self.cell}_{name.lower()}", "well", 1.5, 3.0, "vdd")
        self.blocks.append({"id": name, "cell": {"gds_path": gds, "cell_name": f"{self.cell}_{name.lower()}",
                                                 "ports": [port]}})
        self.order.append(name)
        self.reports[name] = self.blocks[-1]["cell"]

    def box(self, name):
        """Placed bbox (x0, y0, x1, y1) of block `name`, um."""
        return bbox_um(self.reports[name], self.origins[name], self.orient.get(name, "none"))

    def pin(self, name, port):
        """Composed [x, y] of a placed block's port, um."""
        p = composed_pin(name, port, self.reports, self.origins, self.orient.get(name, "none"))
        return [p["x"], p["y"]]

    def compose(self, nets, pins, nwell_boxes=(), **checks):
        """compose_routed_cell over this cell's blocks, the plan checked
        against the subckt first (assert_plan_is_netlist)."""
        _, res = compose_routed_cell(os.path.dirname(self.work), self.cell, "ihp-sg13g2",
                                     self.blocks, self.order, self.origins, nets, pins,
                                     list(nwell_boxes), subckt=self.spec, **checks)
        return res


P = lambda b, p: [b, p]


def hbt_row_emitter_nets(pl, qn, qt, qp, re, en, etn):
    """The two emitter nets of a placed differential row: pair HBT `qn`, tail
    HBT `qt`, pair HBT `qp` west to east, the tail resistor `re` below `qt`.

    `en`: each pair emitter leaves its block sideways, in a free corridor 2.4 um
    in from it, onto the near end of the tail's C bridge (metal2), and the
    bridge ties C_W to C_X (metal). `etn`: the tail's emitter drops 0.9 um west
    of `qt` to `re`.R0_A (metal2).
    """
    et_lane = round(pl.box(qt)[0] - 0.9, 3)
    e_w = round(pl.box(qn)[2] + 2.4, 3)
    e_e = round(pl.box(qp)[0] - 2.4, 3)
    enx, cqw, cqx, epw, etw = (pl.pin(b, p) for b, p in (
        (qn, "E_X"), (qt, "C_W"), (qt, "C_X"), (qp, "E_W"), (qt, "E_W")))
    re_a = pl.pin(re, "R0_A")
    return [
        {"net": en, "layer_role": "metal2",
         "pins": [P(qn, "E_X"), P(qt, "C_W"), P(qt, "C_X"), P(qp, "E_W")],
         "legs": [{"a": P(qn, "E_X"), "b": P(qt, "C_W"), "waypoints_um": [[e_w, enx[1]], [e_w, cqw[1]]]},
                  {"a": P(qt, "C_W"), "b": P(qt, "C_X"), "layer_role": "metal"},
                  {"a": P(qt, "C_X"), "b": P(qp, "E_W"), "waypoints_um": [[e_e, cqx[1]], [e_e, epw[1]]]}]},
        {"net": etn, "layer_role": "metal2", "pins": [P(qt, "E_W"), P(re, "R0_A")],
         "legs": [{"a": P(qt, "E_W"), "b": P(re, "R0_A"),
                   "waypoints_um": [[et_lane, etw[1]], [et_lane, re_a[1]]]}]}]
