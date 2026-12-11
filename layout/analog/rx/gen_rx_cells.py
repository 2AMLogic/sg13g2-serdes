#!/usr/bin/env python3
"""Generate the RX core analog cells (ctle, latch_cml, clk_buf_quad, lvl_cml2cmos).

Netlist-driven: devices and nets are read from design/rx/netlists/rx_top.spice.
Each device becomes a `klt gen` block (npn13G2 -> bjt_array, sg13_lv_* ->
mos_array, plain R -> res_array, cap_cmim -> cap_array). Each cell composes
from an explicit per-net route plan (issues #127 and #199). Each subckt port
is labelled on a device terminal carrying that net (`pins[]`).

Usage: gen_rx_cells.py OUTDIR      (needs `klt` + PDK on PATH/env: source scripts/env.sh)

Nothing here claims DRC, LVS, extraction or matching verification.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from layout_common import (parse_subckts, run_klt as run, um,
                           compose_routed_cell, default_tie_blocks, routed_cell_summary,
                           bbox_um, scrub_host_paths, call_nodes, klt_on_path, Plan, P, hbt_width,
                           gen_params)

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
NETLIST = os.path.join(REPO, "design/rx/netlists/rx_top.spice")
CELLS = ["ctle", "latch_cml", "clk_buf_quad", "lvl_cml2cmos"]
PDK = "ihp-sg13g2"
RESISTOR_REL_TOL = 0.0025


def kv(tokens):
    return {k: v for k, _, v in (x.partition("=") for x in tokens if "=" in x)}


def physical_resistor(t):
    """Translate an RX ideal R to one SG13G2 three-terminal straight stripe.

    In res_typ at 27 C the ends contribute 2*Rz/W. Both the SPICE
    wrapper and r3_cmc apply the width correction (see resistor-sizing.md).
    """
    name, a, b, value, *options = t
    try:
        target = float(value)
    except ValueError as e:
        raise ValueError(f"{name}: expected numeric ohms, got {value!r}") from e
    if not math.isfinite(target) or target <= 0 or options not in ([], ["m=1"]):
        raise ValueError(f"{name}: expected a positive finite resistance and m=1: {t}")
    if target < 200:
        model, width, sheet, delta_w, rz = "rsil", 0.50, 7.0, 0.020, 4.5
        # A 0.5 um stripe's two ends alone exceed the clock return's 5 ohms.
        if target < sheet * 0.5 / (width + delta_w) + 2 * rz / width:
            width = 3.0
    else:
        model, width, sheet, delta_w, rz = "rppd", 1.00, 260.0, 0.012, 35.0
    ends = 2 * rz / width
    ticks = round((target - ends) / sheet * (width + delta_w) * 200)
    length = ticks / 200
    realized = sheet * length / (width + delta_w) + ends
    if not 0.5 <= length <= 40 or abs(realized - target) > RESISTOR_REL_TOL * target:
        raise ValueError(
            f"{name}: {target} ohms outside single-stripe sizing range "
            f"or 0.25% tolerance ({model}, L={length}, W={width}, R={realized})"
        )
    return {"name": name, "model": model, "nodes": [a, b, "vss"], "kv": {"l": f"{length}u", "w": f"{width}u"}}


def finish_resistor(gds, report):
    """Enclose the klt 0.9.0 stripe and heads as required by the SG13G2 deck.

    Works around a klt gap (`res_array` heads, contacts and masks incomplete
    for the deck): klayout-tools#9799.
    """
    import klayout.db as kdb

    ly = kdb.Layout()
    ly.read(gds)
    top = ly.top_cell()
    body_layer = ly.layer(128, 0)
    (stripe,) = (cell for cell in ly.each_cell() if not cell.shapes(body_layer).is_empty())
    body = stripe.bbox_per_layer(body_layer)  # PolyRes spans the drawn L
    heads = stripe.bbox_per_layer(ly.layer(5, 0))  # both GatPoly end pads

    def db(um):
        return round(um / ly.dbu)

    def replace_mask(layer, box):
        shapes = stripe.shapes(layer)
        shapes.clear()
        shapes.insert(box)

    sal = ly.find_layer(28, 0)
    if sal is not None:  # unsilicided rppd
        # Sal.c/e: extend SalBlock across the width, with 0.20 um to each
        # contact along the length. Extend each head to retain Cnt.d's
        # 0.07 um of poly past the cut. Keep the Metal1 routing ports.
        replace_mask(sal, body.enlarged(0, db(0.20)))
        heads = heads.enlarged(db(0.01), 0)
        poly = stripe.shapes(ly.layer(5, 0))
        poly.clear()
        poly.insert(kdb.Box(heads.left, heads.bottom, body.left, heads.top))
        poly.insert(kdb.Box(body.right, heads.bottom, heads.right, heads.top))
        contacts = stripe.shapes(ly.layer(6, 0))
        contacts.clear()
        # Three 0.16 um cuts at 0.18 um spacing across each 1 um head.
        for x in (body.left - db(0.28), body.right + db(0.28)):
            for dy in (-0.34, 0, 0.34):
                y = body.center().y + db(dy)
                contacts.insert(kdb.Box(x - db(0.08), y - db(0.08), x + db(0.08), y + db(0.08)))
        replace_mask(ly.layer(14, 0), heads.enlarged(db(0.18)))  # pSD.n
    replace_mask(ly.layer(111, 0), heads.enlarged(db(0.18)))  # EXTBlock
    ly.write(gds)
    b = top.dbbox()
    report["bbox_um"] = dict(x0=b.left, y0=b.bottom, x1=b.right, y1=b.top)


class RxPlan(Plan):
    """Finish each RX stripe before the plan places or routes to its block."""

    def dev(self, name, **kwargs):
        rep = super().dev(name, **kwargs)
        if rep["generator"] == "res_array":
            finish_resistor(rep["gds_path"], rep)
        return rep


def device(t, gate_contact=False):
    """-> (name, gen, params, {terminal-net-map: [(port-suffix, net)]})"""
    n, rest = t[0], t[1:]
    if n.startswith(("XQ", "XS")):
        c, b, e = rest[0:3]
        nx = int(kv(rest).get("Nx", "1"))
        return n, "bjt_array", {"flavor": "npn13G2", "rows": 1, "cols": nx,
                                "topology": "array", "dummy": 0,
                                "add_collector_ring": False}, \
            [(f"Q{k}_{s}", net) for k in range(1, nx + 1)
             for s, net in (("C", c), ("B", b), ("E", e))]
    if n.startswith("XM"):
        d, g, s_, _b = rest[0:4]
        p = kv(rest)
        # The fourth (bulk) terminal has no mos_array port at klt 0.9.0: the
        # layout realises it through the body-tie straps (draw_tie_strap), so
        # LVS must show every nfet body on vss and every pfet body on vdd --
        # the routed build below asserts the ties, the record's klt lvs run
        # is the acceptance check.
        return n, "mos_array", {"rows": 1, "cols": 1, "dummy": 0,
                                "w_um": um(p["w"]), "l_um": um(p["l"]),
                                "gate_contact": gate_contact,
                                "flavor": "pfet" if "pmos" in rest[4] else "nfet"}, \
            [("U0_D", d), ("U0_G", g), ("U0_S", s_)]
    if n.startswith("XC"):
        a, b = rest[0:2]
        return n, "cap_array", {"num": 1, "plate_w_um": 10, "plate_h_um": 10}, \
            [("C0_TOP", a), ("C0_BOT", b)]
    if n.startswith("R"):
        gen, params = gen_params(physical_resistor(t))
        return n, gen, params, [("R0_A", rest[0]), ("R0_B", rest[1])]
    raise SystemExit(f"unsupported device: {' '.join(t)}")


# ---------------------------------------------------------------------------
# lvl_cml2cmos: the explicit per-net route plan (issue #199, first split of
# #127). Every net names its routing plane and the exact legs it is drawn as,
# steered through waypoints in free corridors -- nothing is left to
# gen-compose's automatic spanning-tree search (which routes 2 of 7 nets
# here, the upstream gap 2AMLogic/klayout-tools#1962 tracks).
#
# Floorplan: five columns, nfets in row A (y=0), pfets in row B (above the
# channel); the well-tie strap sits in row B's column-3 slot (XMnt has no
# row-B twin), the substrate-tie straps below row A. In-column
# vertical nets (x, z, op) are one lane in the gap beside their columns;
# row-spanning nets (tl, y) run a channel trunk; supplies straddle everything
# on their own planes (vdd metal3 above row B, vss metal2 below row A).
# Planes: metal2 = vss, x, y, z, op; metal3 = vdd, tl.
# ---------------------------------------------------------------------------
LVL_COLS = [("XMn1", "XMp1"), ("XMn2", "XMp2"), ("XMnt", "TIE_VDD"),
            ("XMni1", "XMpi1"), ("XMni2", "XMpi2")]
LVL_GAP, LVL_WEST, LVL_CHANNEL = 5.0, 8.0, 6.0


def build_lvl_routed(spec, out):
    cell = "lvl_cml2cmos"
    work = os.path.join(out, cell)
    os.makedirs(work, exist_ok=True)
    devs = [device(t, gate_contact=True) for t in spec["devs"]]
    reports, blocks, order = {}, [], []
    for name, gen, params, terms in devs:
        gds = os.path.join(work, f"{name}.gds")
        rep = run(["klt", "gen", gen, "--pdk", PDK, "--params", json.dumps(params),
                   "--cell-name", f"{cell}_{name}", "-o", gds, "--format", "json"])
        rep["gds_path"] = gds
        if gen == "res_array":
            finish_resistor(gds, rep)
        reports[name] = rep
        blocks.append({"id": name, "generator_report": rep})
        order.append(name)
    # tie straps: substrate ties under row A (into vss), well tie in
    # row B column 3 (into vdd; its NWell merges with the pfet wells below)
    tie_blocks, tie_order = default_tie_blocks(work, cell, extra_substrate_ties=("TIE_VSS_E",))
    blocks += tie_blocks
    order += tie_order

    # placement: columns of (row A nfet, row B pfet/tie), row-aligned bottoms
    col_x0, col_w, col_cx = {}, {}, {}
    x = LVL_WEST
    for ca, cb in LVL_COLS:
        ids = [i for i in (ca, cb) if i in reports or i.startswith("TIE")]
        w = max(reports[i]["bbox_um"]["x1"] - reports[i]["bbox_um"]["x0"]
                if i in reports else 1.5 for i in ids)
        col_x0[ca] = x
        col_w[ca] = w
        col_cx[ca] = x + w / 2
        x += w + LVL_GAP
    row_a_top = max(reports[n]["bbox_um"]["y1"] for ca, _ in LVL_COLS
                    for n in (ca,) if n in reports)
    y_b = round(row_a_top + LVL_CHANNEL, 1)
    origins = {}
    for ca, cb in LVL_COLS:
        if ca in reports:
            b = reports[ca]["bbox_um"]
            origins[ca] = {"x": round(col_x0[ca] - b["x0"], 3), "y": round(-b["y0"], 3)}
        if cb == "TIE_VDD":
            origins[cb] = {"x": round(col_x0[ca], 3), "y": round(y_b, 3)}
        elif cb in reports:
            b = reports[cb]["bbox_um"]
            origins[cb] = {"x": round(col_x0[ca] - b["x0"], 3), "y": round(y_b - b["y0"], 3)}
    origins["TIE_VSS"] = {"x": 0.5, "y": -6.5}
    origins["TIE_VSS_E"] = {"x": col_x0["XMni1"], "y": -6.5}
    row_b_top = max(bbox_um(reports[cb], origins[cb])[3] for _, cb in LVL_COLS if cb in reports)

    # free-corridor coordinates (um): channel trunks, supply rails, G jogs
    ch_y = round(row_a_top + 1.6, 1)      # metal2: y trunk
    ch_t = round(row_a_top + 2.6, 1)      # metal3: tl trunk
    jog = round(row_b_top + 1.0, 1)       # metal2: gate jogs above row B
    vdd_y = round(row_b_top + 2.0, 1)     # metal3: vdd trunk
    tl_low = -1.2                         # metal3: tl trunk below row A
    vss_y = -2.5                          # metal2: vss trunk below row A
    g = lambda i, dx: round((col_x0[LVL_COLS[i][0]] + col_w[LVL_COLS[i][0]]) + dx, 1)
    tl_w, vdd_w = round(LVL_WEST - 1.5, 1), round(LVL_WEST - 2.5, 1)
    tl_1, x_1, vdd_1 = g(0, 1.0), g(0, 2.0), g(0, 3.0)
    y_2, vss_2 = g(1, 1.0), g(1, 4.0)
    tl_3, vss_3, y_3, feed_3, vdd_3 = g(2, 0.8), g(2, 1.7), g(2, 2.6), g(2, 3.5), g(2, 4.2)
    z_4, vdd_4, vss_4 = g(3, 1.0), g(3, 2.0), g(3, 4.0)
    op_5 = g(4, 1.0)
    cx4 = round(col_cx[LVL_COLS[3][0]], 1)
    cx5 = round(col_cx[LVL_COLS[4][0]], 1)
    tie_w_cx = round(origins["TIE_VDD"]["x"] + 0.75, 1)
    tie_s_cx = round(origins["TIE_VSS"]["x"] + 0.75, 1)
    tie_e_cx = origins["TIE_VSS_E"]["x"] + 0.75
    P = lambda b, p: [b, p]
    nets = [
        {"net": "vdd", "layer_role": "metal3",
         "pins": [P("XMnt", "U0_G"), P("XMp1", "U0_S"), P("XMp2", "U0_S"),
                  P("XMpi1", "U0_S"), P("XMpi2", "U0_S"), P("TIE_VDD", "TAP")],
         "legs": [
             {"a": P("TIE_VDD", "TAP"), "b": P("XMp1", "U0_S"),
              "waypoints_um": [[tie_w_cx, vdd_y], [vdd_w, vdd_y]]},
             {"a": P("XMp2", "U0_S"), "b": P("XMp1", "U0_S"),
              "waypoints_um": [[vdd_1, vdd_y], [vdd_w, vdd_y]]},
             {"a": P("XMpi1", "U0_S"), "b": P("XMp1", "U0_S"),
              "waypoints_um": [[vdd_3, vdd_y], [vdd_w, vdd_y]]},
             {"a": P("XMpi2", "U0_S"), "b": P("XMp1", "U0_S"),
              "waypoints_um": [[vdd_4, vdd_y], [vdd_w, vdd_y]]},
             {"a": P("XMnt", "U0_G"), "b": P("TIE_VDD", "TAP"),
              "waypoints_um": [[feed_3, round(row_a_top + 1.0, 1)], [feed_3, vdd_y],
                               [tie_w_cx, vdd_y]]}]},
        {"net": "vss", "layer_role": "metal2",
         "pins": [P("XMnt", "U0_S"), P("XMni1", "U0_S"), P("XMni2", "U0_S"),
                  P("TIE_VSS", "TAP"), P("TIE_VSS_E", "TAP")],
         "legs": [
             {"a": P("TIE_VSS", "TAP"), "b": P("XMnt", "U0_S"),
              "waypoints_um": [[tie_s_cx, vss_y], [vss_2, vss_y]]},
             {"a": P("XMni1", "U0_S"), "b": P("XMnt", "U0_S"),
              "waypoints_um": [[vss_3, vss_y], [vss_2, vss_y]]},
             {"a": P("XMni2", "U0_S"), "b": P("XMnt", "U0_S"),
              "waypoints_um": [[vss_4, vss_y], [vss_2, vss_y]]},
             {"a": P("TIE_VSS_E", "TAP"), "b": P("XMni2", "U0_S"),
              "waypoints_um": [[tie_e_cx, vss_y], [vss_4, vss_y]]}]},
        {"net": "tl", "layer_role": "metal3",
         "pins": [P("XMn1", "U0_S"), P("XMn2", "U0_S"), P("XMnt", "U0_D")],
         "legs": [
             {"a": P("XMn1", "U0_S"), "b": P("XMnt", "U0_D"),
              "waypoints_um": [[tl_w, tl_low], [tl_3, tl_low]]},
             {"a": P("XMn2", "U0_S"), "b": P("XMn1", "U0_S"),
              "waypoints_um": [[tl_1, ch_t]]}]},
        {"net": "op", "layer_role": "metal2",
         "pins": [P("XMpi2", "U0_D"), P("XMni2", "U0_D")],
         "legs": [{"a": P("XMni2", "U0_D"), "b": P("XMpi2", "U0_D"),
                   "waypoints_um": [[op_5, ch_y]]}]},
        {"net": "x", "layer_role": "metal2",
         "pins": [P("XMn1", "U0_D"), P("XMp1", "U0_D"), P("XMp1", "U0_G"),
                  P("XMp2", "U0_G")],
         "legs": [
             {"a": P("XMn1", "U0_D"), "b": P("XMp1", "U0_D"),
              "waypoints_um": [[x_1, ch_y]]},
             {"a": P("XMp1", "U0_G"), "b": P("XMp1", "U0_D"),
              "waypoints_um": [[x_1, jog]]},
             {"a": P("XMp2", "U0_G"), "b": P("XMp1", "U0_D"),
              "waypoints_um": [[x_1, jog]]}]},
        {"net": "y", "layer_role": "metal2",
         "pins": [P("XMn2", "U0_D"), P("XMp2", "U0_D"), P("XMpi1", "U0_G"),
                  P("XMni1", "U0_G")],
         "legs": [
             {"a": P("XMn2", "U0_D"), "b": P("XMp2", "U0_D"),
              "waypoints_um": [[y_2, ch_y]]},
             {"a": P("XMni1", "U0_G"), "b": P("XMn2", "U0_D"),
              "waypoints_um": [[cx4, ch_y], [y_2, ch_y]]},
             {"a": P("XMpi1", "U0_G"), "b": P("XMn2", "U0_D"),
              "waypoints_um": [[y_3, jog], [y_3, ch_y], [y_2, ch_y]]}]},
        {"net": "z", "layer_role": "metal2",
         "pins": [P("XMpi1", "U0_D"), P("XMni1", "U0_D"), P("XMpi2", "U0_G"),
                  P("XMni2", "U0_G")],
         "legs": [
             {"a": P("XMni1", "U0_D"), "b": P("XMpi1", "U0_D"),
              "waypoints_um": [[z_4, ch_y]]},
             # the two col-5 gate pads sit on one free metal3 vertical east of
             # the column (vdd's XMpi2.S drop pad reaches x~34.3 at y~13, the
             # vdd trunk stops at the gap-4 lane west of it); the low metal3
             # corridor at y = row_a_top + 0.6 then reaches the z lane in
             # gap 4 clear of every metal2 net.
             {"a": P("XMpi2", "U0_G"), "b": P("XMni2", "U0_G"),
              "layer_role": "metal3",
              "waypoints_um": [[cx5 + 0.85, jog], [cx5 + 0.85, round(row_a_top + 0.6, 1)]]},
             {"a": P("XMni2", "U0_G"), "b": P("XMni1", "U0_D"),
              "layer_role": "metal3",
              "waypoints_um": [[cx5, round(row_a_top + 0.6, 1)],
                               [z_4, round(row_a_top + 0.6, 1)]]}]},
    ]
    pins = [{"net": n, "block": b, "port": p} for n, b, p in (
        ("ip", "XMn1", "U0_G"), ("in", "XMn2", "U0_G"),
        ("vdd", "TIE_VDD", "TAP"), ("vss", "TIE_VSS", "TAP"),
        ("op", "XMpi2", "U0_D"))]
    # one NWell bar through row B merges the tie strap's well with every pfet's;
    # x1 of the bar: east edge of the last pfet column's well (+ margin)
    nw_bar_y0 = round(y_b + 1.0, 1)
    last_x1 = max(bbox_um(reports[cb], origins[cb])[2] for _, cb in LVL_COLS if cb in reports)
    nwell_boxes = [[round(LVL_WEST - 1.0, 1), nw_bar_y0,
                    round(last_x1 + 0.3, 1), round(nw_bar_y0 + 1.0, 1)]]
    req, res = compose_routed_cell(out, cell, PDK, blocks, order, origins, nets, pins,
                                   nwell_boxes, expect_ties=(2, 1))
    return routed_cell_summary(cell, len(devs), nets, pins, res)


def plan_spec(spec):
    """The subckt as Plan wants it: {ports, devs: [{name, model, nodes, kv}]}.
    Plain resistors use the same physical model as the single-device path."""
    return {"ports": spec["ports"],
            "devs": [physical_resistor(t) if t[0].startswith("R")
                     else call_nodes(t) for t in spec["devs"]]}


LATCH_PITCH = 24.0     # um between the sampling row and the hold row of latch_cml


def build_latch_routed(spec, out):
    """Compose latch_cml from an explicit route plan (issue #127).

    Floorplan: two rows of three HBTs, south to north -- the sampling row
    (XQs1 outn side / XQts tail / XQs2) and the hold row (XQh1 / XQth / XQh2),
    each tail resistor below its tail, both centred on one x; the two load
    resistors RLn (mirror_x, its qn end west) and RLp above the rows, their vl
    ends facing. Rsl feeds vl from above. The substrate tie is below Rts. Planes:
    metal2 = qn / qp lanes beside the rows, the per-row emitter nets, the legs
    to each lane; metal3 = vl between the loads, vss (a vertical east of every
    tail resistor) and the hold pair's cross-coupling: XQh1.B (qp) rises on a
    west metal3 lane and crosses above the row to the qp lane, XQh2.B (qn)
    rises on an east metal3 lane and crosses on metal2 under it to the qn lane.
    Row by row it is predriver's plan: E of the near pair HBT onto the tail's C
    bridge, the tail's E down to its resistor. dp, dn, clkp, clkn are single
    base terminals labelled on their device port.
    """
    pl = RxPlan("latch_cml", plan_spec(spec), out)
    rows = [("XQs1", "XQts", "XQs2", "Rts", "es", "ets"), ("XQh1", "XQth", "XQh2", "Rth", "eh", "eth")]
    for qn, qt, qp, re, _, _ in rows:
        for q in (qn, qt, qp):
            pl.dev(q)
        pl.dev(re)
    pl.dev("RLn", orient="mirror_x")
    pl.dev("RLp")
    pl.dev("Rsl")
    pl.ties(well=False)
    xc, gap = 40.0, 6.0
    for k, (qn, qt, qp, re, _, _) in enumerate(rows):
        w = pl.reports[qn]["bbox_um"]["x1"]
        y = k * LATCH_PITCH
        x0 = xc - (3 * w + 2 * gap) / 2
        pl.place(qn, round(x0, 3), y)
        pl.place(qt, round(x0 + w + gap, 3), y)
        pl.place(qp, round(x0 + 2 * (w + gap), 3), y)
        h = pl.reports[re]["bbox_um"]["y1"]
        pl.place(re, round(pl.box(qt)[0] - 2.11, 3), round(y - 4.0 - h, 3))
    x_w, x_e = pl.box("XQs1")[0], pl.box("XQs2")[2]
    top = pl.box("XQh2")[3]
    rl_y = round(top + 12.0, 1)
    rl = pl.reports["RLp"]["bbox_um"]["x1"]
    pl.place("RLn", round(xc - 3.0 - rl, 3), rl_y)
    pl.place("RLp", round(xc + 3.0, 3), rl_y)
    pl.place("Rsl", xc - 3.0, rl_y + 3.0)
    x_v = round(xc + 18.5, 3)
    lane_n, lane_p = round(x_w - 3.0, 3), round(x_e + 3.0, 3)
    cross_w, cross_e = round(x_w - 1.5, 3), round(x_e + 1.5, 3)
    y_x2, y_x1 = round(top + 3.0, 1), round(top + 5.0, 1)    # qn crosses on metal2 under qp's metal3
    pl.origins["TIE_VSS"] = {"x": round(x_v - 0.75, 3), "y": round(pl.box("Rts")[1] - 8.0, 3)}
    bn, bp = pl.pin("RLn", "R0_B"), pl.pin("RLp", "R0_B")
    nets, qn_legs, qp_legs, vss_legs = [], [], [], []
    vss_pins = [P("TIE_VSS", "TAP")]
    for qn, qt, qp, re, en, etn in rows:
        et_lane = round(pl.box(qt)[0] - 0.9, 3)
        e_w = round(pl.box(qn)[2] + 2.4, 3)
        e_e = round(pl.box(qp)[0] - 2.4, 3)
        enx, cqw, cqx, epw, etw = (pl.pin(b, p) for b, p in (
            (qn, "E_X"), (qt, "C_W"), (qt, "C_X"), (qp, "E_W"), (qt, "E_W")))
        re_a, re_b = pl.pin(re, "R0_A"), pl.pin(re, "R0_B")
        nets += [
            {"net": en, "layer_role": "metal2",
             "pins": [P(qn, "E_X"), P(qt, "C_W"), P(qt, "C_X"), P(qp, "E_W")],
             "legs": [{"a": P(qn, "E_X"), "b": P(qt, "C_W"), "waypoints_um": [[e_w, enx[1]], [e_w, cqw[1]]]},
                      {"a": P(qt, "C_W"), "b": P(qt, "C_X"), "layer_role": "metal"},
                      {"a": P(qt, "C_X"), "b": P(qp, "E_W"), "waypoints_um": [[e_e, cqx[1]], [e_e, epw[1]]]}]},
            {"net": etn, "layer_role": "metal2", "pins": [P(qt, "E_W"), P(re, "R0_A")],
             "legs": [{"a": P(qt, "E_W"), "b": P(re, "R0_A"),
                       "waypoints_um": [[et_lane, etw[1]], [et_lane, re_a[1]]]}]}]
        cn, cp = pl.pin(qn, "C_W"), pl.pin(qp, "C_X")
        qn_legs.append({"a": P("RLn", "R0_B"), "b": P(qn, "C_W"),
                        "waypoints_um": [[lane_n, bn[1]], [lane_n, cn[1]]]})
        qp_legs.append({"a": P("RLp", "R0_B"), "b": P(qp, "C_X"),
                        "waypoints_um": [[lane_p, bp[1]], [lane_p, cp[1]]]})
        vss_pins.append(P(re, "R0_B"))
        vss_legs.append({"a": P("TIE_VSS", "TAP"), "b": P(re, "R0_B"), "waypoints_um": [[x_v, re_b[1]]]})
    # the hold pair's cross-coupling
    b1, b2, c2x, c1w = pl.pin("XQh1", "B_W"), pl.pin("XQh2", "B_X"), pl.pin("XQh2", "C_X"), pl.pin("XQh1", "C_W")
    qp_legs.append({"a": P("XQh1", "B_W"), "b": P("XQh2", "C_X"),
                    "waypoints_um": [[cross_w, b1[1], "metal3"], [cross_w, y_x1], [lane_p, y_x1, "metal2"], [lane_p, c2x[1]]]})
    qn_legs.append({"a": P("XQh2", "B_X"), "b": P("XQh1", "C_W"),
                    "waypoints_um": [[cross_e, b2[1], "metal3"], [cross_e, y_x2, "metal2"], [lane_n, y_x2]]})
    nets += [
        {"net": "qn", "layer_role": "metal2",
         "pins": [P("RLn", "R0_B")] + [P(r[0], "C_W") for r in rows] + [P("XQh2", "B_X")], "legs": qn_legs},
        {"net": "qp", "layer_role": "metal2",
         "pins": [P("RLp", "R0_B")] + [P(r[2], "C_X") for r in rows] + [P("XQh1", "B_W")], "legs": qp_legs},
        {"net": "vss", "layer_role": "metal3", "pins": vss_pins, "legs": vss_legs},
        {"net": "vl", "layer_role": "metal3", "pins": [P("RLp", "R0_A"), P("RLn", "R0_A"), P("Rsl", "R0_B")],
         "legs": [{"a": P("RLp", "R0_A"), "b": P("RLn", "R0_A")},
                  {"a": P("Rsl", "R0_B"), "b": P("RLp", "R0_A")}]},
        {"net": "vdd", "layer_role": "metal3", "pins": [P("Rsl", "R0_A")], "legs": []},
        {"net": "dp", "layer_role": "metal2", "pins": [P("XQs1", "B_W")], "legs": []},
        {"net": "dn", "layer_role": "metal2", "pins": [P("XQs2", "B_X")], "legs": []},
        {"net": "clkp", "layer_role": "metal2", "pins": [P("XQts", "B_W")], "legs": []},
        {"net": "clkn", "layer_role": "metal2", "pins": [P("XQth", "B_W")], "legs": []}]
    pins = [{"net": "dp", "block": "XQs1", "port": "B_W"}, {"net": "dn", "block": "XQs2", "port": "B_X"},
            {"net": "clkp", "block": "XQts", "port": "B_W"}, {"net": "clkn", "block": "XQth", "port": "B_W"},
            {"net": "qp", "block": "XQs2", "port": "C_X"}, {"net": "qn", "block": "XQs1", "port": "C_W"},
            {"net": "vdd", "block": "Rsl", "port": "R0_A"}, {"net": "vss", "block": "TIE_VSS", "port": "TAP"}]
    res = pl.compose(nets, pins, expect_ties=(1, 0), expect_wells=0)
    return routed_cell_summary("latch_cml", len(pl.spec["devs"]), nets, pins, res)


CLK_GAP = 6.0         # um between the two HBTs of one pair
CLK_PITCH = 14.0      # um between stage 1 and stage 2 of a chain
CLK_LANE = 2.4        # um from an HBT row's outer edge to its m lane
CLK_TAIL_DROP = 4.0   # um from a row's bottom to the top of its tail resistor
CLK_TAIL_A = 1.0      # the emitter drop passes this far east of the tail's A pad
CLK_VSS = 2.4         # um from a gap's centre to the vss vertical in it
CLK_LOAD_RISE = 4.0   # um from stage 2's top to the bottom of the outer loads
CLK_LOAD_TAP = 0.5    # um from a load's B pad to the vertical it joins
CLK_LOAD_STEP = 1.2   # um between the outer load row and the inner one
#: per chain: its letter in the device names, its two clock inputs and its
#: two outputs (netlist port names; assert_plan_is_netlist checks them).
CLK_CHAINS = (("i", "ck0", "ck180", "b180", "b0"), ("q", "ck90", "ck270", "b270", "b90"))


def build_clk_buf_routed(spec, out):
    """Compose clk_buf_quad from an explicit plan (issue #127).

    Floorplan: two chains, I at the west and Q a pure translation of it at
    the east; each is two rows of one differential pair (`XQa | XQb`), stage
    1 below stage 2 and both centred on one x; each tail resistor below the
    gap between its pair; the four loads above the rows, the outer pair
    (`RL*1a`, `RL*1b`) beside the m lanes and the inner pair (`RL*2a`,
    `RL*2b`) beside stage 2's collector verticals, the b side the mirror
    image of the a side. Planes: metal2 = the emitter nets (the pair's
    emitters joined across the gap, one drop to the tail), the m lanes (stage
    1's collectors up to stage 2's bases and to their loads) and the stage 2
    collectors (one node on the C bridge, up its north stub to the loads);
    metal3 = each stage's load-return trunk, vdd above the loads, and vss (a vertical
    in each chain's gap with one leg at every tail's vss pad). No two metal2
    nets cross, and neither metal3 run meets another. The clock inputs are
    single base terminals labelled on their device port; the outputs are
    labelled on stage 2's west / east collector port, vdd on a series return and vss
    on the tie strap.
    """
    pl = RxPlan("clk_buf_quad", plan_spec(spec), out)
    nd = {d["name"]: d["nodes"] for d in pl.spec["devs"]}
    w = hbt_width(2)
    for c, *_ in CLK_CHAINS:
        for s in (1, 2):
            qa, qb, rt, la, lb = (f"XQ{c}{s}a", f"XQ{c}{s}b", f"Rt{c}{s}", f"RL{c}{s}a", f"RL{c}{s}b")
            assert nd[qa][2] == nd[qb][2] == nd[rt][0] and nd[rt][1] == "vss", (qa, qb, rt)
            rs = f"Rs{c}{s}"
            assert nd[rs][:2] == ["vdd", nd[la][0]] and nd[lb][0] == nd[la][0], (rs, la, lb)
            assert nd[la][1] == nd[qa][0] and nd[lb][1] == nd[qb][0], (la, lb)
            if s == 2:
                assert nd[qa][1] == nd[f"XQ{c}1a"][0] and nd[qb][1] == nd[f"XQ{c}1b"][0], (qa, qb)
            stubs = (0,) if s == 2 else ()
            pl.dev(qa, north=stubs)
            pl.dev(qb, north=stubs)
            pl.dev(rt)
            pl.dev(rs)
            pl.dev(la)
            pl.dev(lb, orient="mirror_x")
    pl.ties(well=False)
    # The facing outer loads of the two chains need room on the same row.
    def block_width(name):
        box = pl.reports[name]["bbox_um"]
        return box["x1"] - box["x0"]

    chain_gap = block_width("RLi1b") + block_width("RLq1a") + 2 * (CLK_LANE + CLK_LOAD_TAP) + 1.0
    nets, vss_legs, vss_pins, vdd_legs, vdd_pins, pins = [], [], [P("TIE_VSS", "TAP")], [], [], []
    for ci, (c, ck_a, ck_b, out_a, out_b) in enumerate(CLK_CHAINS):
        X = round(ci * (2 * w + CLK_GAP + chain_gap), 3)
        xc = round(X + w + CLK_GAP / 2, 3)
        for s in (1, 2):
            qa, qb, rt = f"XQ{c}{s}a", f"XQ{c}{s}b", f"Rt{c}{s}"
            Y = (s - 1) * CLK_PITCH
            pl.place(qa, X, Y)
            pl.place(qb, round(X + w + CLK_GAP, 3), Y)
            r = pl.reports[rt]
            ra = next(p for p in r["ports"] if p["name"] == "R0_A")["x_um"] - r["bbox_um"]["x0"]
            rh = r["bbox_um"]["y1"] - r["bbox_um"]["y0"]
            pl.place(rt, round(xc - ra - CLK_TAIL_A, 3), round(Y - CLK_TAIL_DROP - rh, 3))
            e, t, b = pl.pin(qa, "E_X")[1], pl.pin(rt, "R0_A")[1], pl.pin(rt, "R0_B")[1]
            nets.append({"net": nd[qa][2], "layer_role": "metal2",
                         "pins": [P(qa, "E_X"), P(qb, "E_W"), P(rt, "R0_A")],
                         "legs": [{"a": P(qa, "E_X"), "b": P(qb, "E_W")},
                                  {"a": P(qa, "E_X"), "b": P(rt, "R0_A"),
                                   "waypoints_um": [[xc, e], [xc, t]]}]})
            vss_pins.append(P(rt, "R0_B"))
            vss_legs.append({"a": P("TIE_VSS", "TAP"), "b": P(rt, "R0_B"),
                             "waypoints_um": [[round(xc + CLK_VSS, 3), b]]})
        q1a, q1b = f"XQ{c}1a", f"XQ{c}1b"
        y1 = round(pl.box(f"XQ{c}2a")[3] + CLK_LOAD_RISE, 3)
        y2 = round(y1 + CLK_LOAD_STEP, 3)
        for sb, ln, c_end, b_end in (("a", round(X - CLK_LANE, 3), "C_W", "B_W"),
                                     ("b", round(X + 2 * w + CLK_GAP + CLK_LANE, 3), "C_X", "B_X")):
            q1, q2, rl1, rl2 = f"XQ{c}1{sb}", f"XQ{c}2{sb}", f"RL{c}1{sb}", f"RL{c}2{sb}"
            x_end = pl.pin(q2, "C_N0")[0]
            for rl, x, y in ((rl1, ln, y1), (rl2, x_end, y2)):
                left = x - CLK_LOAD_TAP - block_width(rl) if sb == "a" else x + CLK_LOAD_TAP
                pl.place(rl, round(left, 3), y)
            c1, b2, l1, l2 = pl.pin(q1, c_end), pl.pin(q2, b_end), pl.pin(rl1, "R0_B"), pl.pin(rl2, "R0_B")
            nets.append({"net": nd[q1][0], "layer_role": "metal2",
                         "pins": [P(q1, c_end), P(q2, b_end), P(rl1, "R0_B")],
                         "legs": [{"a": P(q1, c_end), "b": P(q2, b_end), "waypoints_um": [[ln, c1[1]], [ln, b2[1]]]},
                                  {"a": P(rl1, "R0_B"), "b": P(q1, c_end), "waypoints_um": [[ln, l1[1]], [ln, c1[1]]]}]})
            nets.append({"net": nd[q2][0], "layer_role": "metal2",
                         "pins": [P(q2, c_end), P(q2, "C_N0"), P(rl2, "R0_B")],
                         "legs": [{"a": P(q2, c_end), "b": P(q2, "C_N0"), "layer_role": "metal"},
                                  {"a": P(rl2, "R0_B"), "b": P(q2, "C_N0"), "waypoints_um": [[x_end, l2[1]]]}]})
            pins.append({"net": out_a if sb == "a" else out_b, "block": q2, "port": c_end})
        nets += [{"net": ck_a, "layer_role": "metal2", "pins": [P(q1a, "B_W")], "legs": []},
                 {"net": ck_b, "layer_role": "metal2", "pins": [P(q1b, "B_X")], "legs": []}]
        pins += [{"net": ck_a, "block": q1a, "port": "B_W"}, {"net": ck_b, "block": q1b, "port": "B_X"}]
        # Each stage has its own Metal3 trunk between the two load A pads.
        # Drop from the series resistor on Metal2 and change planes at that trunk.
        for s, offset in ((1, -4.0), (2, 2.0)):
            rs, la, lb = f"Rs{c}{s}", f"RL{c}{s}a", f"RL{c}{s}b"
            pl.place(rs, xc + offset, y2 + 3.0)
            bx = pl.pin(rs, "R0_B")[0]
            ay = pl.pin(la, "R0_A")[1]
            a, b, ret = P(la, "R0_A"), P(lb, "R0_A"), P(rs, "R0_B")
            nets.append({"net": nd[rs][1], "layer_role": "metal3", "pins": [a, b, ret],
                         "legs": [{"a": a, "b": b},
                                  {"a": ret, "b": a, "layer_role": "metal2",
                                   "waypoints_um": [[bx, ay, "metal3"]]}]})
            supply = P(rs, "R0_A")
            if vdd_pins:
                vdd_legs.append({"a": vdd_pins[-1], "b": supply})
            vdd_pins.append(supply)
    nets.append({"net": "vdd", "layer_role": "metal3", "pins": vdd_pins, "legs": vdd_legs})
    pl.origins["TIE_VSS"] = {"x": round(w + CLK_GAP / 2 + CLK_VSS - 0.75, 3),
                             "y": round(pl.box("Rti1")[1] - 8.0, 3)}
    nets.append({"net": "vss", "layer_role": "metal3", "pins": vss_pins, "legs": vss_legs})
    pins += [{"net": "vdd", "block": "Rsi1", "port": "R0_A"}, {"net": "vss", "block": "TIE_VSS", "port": "TAP"}]
    res = pl.compose(nets, pins, expect_ties=(1, 0), expect_wells=0)
    return routed_cell_summary("clk_buf_quad", len(pl.spec["devs"]), nets, pins, res)


def build_ctle_routed(spec, out):
    """Route the broadband pair and the three current-steering bits of the CTLE.

    The two halves face a central channel. Each HBT bridge reaches the channel
    horizontally on Metal2. A Metal3 track joins successive taps of each net.
    The east column is staggered so the two sides can reach both output tracks
    without crossing on Metal2. Each emitter resistor sits beside its HBT.
    """
    pl = RxPlan("ctle", plan_spec(spec), out)
    for dev in pl.spec["devs"]:
        if dev["model"] == "npn13G2" and dev["nodes"][3:] != ["vss"]:
            raise ValueError(f"ctle: {dev['name']} requires a vss substrate for the shared tie")
    pl.ties(well=False)
    pl.origins["TIE_VSS"] = {"x": -0.75, "y": -4.0}
    # A tap is a device pin and the path from it to the net's vertical track.
    tracks = {"vss": 0.0, "vdd": 1.0, "vcm": 1.0, "outn": -2.0, "outp": 2.0}
    taps = {}
    nets = []

    def tap(net, block, port, approach=()):
        y = approach[-1][1] if approach else pl.pin(block, port)[1]
        taps.setdefault(net, []).append((P(block, port), approach, y))

    tap("vss", "TIE_VSS", "TAP", [(0.0, 0.0)])
    for side, sign, stagger, qin, inp, hp, out_net, cross_net in (
        ("a", -1, 0.0, "XQ1", "inp", "hpp", "outn", "outp"),
        ("b",  1, 5.0, "XQ2", "inn", "hpn", "outp", "outn"),
    ):
        # All dimensions below are um. Leave room between the HBTs and tracks for the emitter resistors.
        def place_device(name, inner, y, reverse=False, align_a=False):
            mirror = (sign > 0) != reverse
            pl.dev(name, orient="mirror_x" if mirror else None)
            box = pl.reports[name]["bbox_um"]
            width = box["x1"] - box["x0"]
            x0 = inner if sign > 0 else -inner - width
            if align_a:
                port_a = next(p for p in pl.reports[name]["ports"] if p["name"] == "R0_A")
                y -= port_a["y_um"] - box["y0"]
            pl.place(name, round(x0, 3), round(y + stagger, 3))

        # Loads and common-mode returns. The A pad faces away from the
        # channel, so bring it around the end of its resistor one row lower.
        for resistor, y, a_net, b_net in ((f"RL{side}", -30.0, "vdd", out_net),
                                          (f"Rc{side}", -22.0, hp, "vcm")):
            place_device(resistor, 12.0, y)
            ax, ay = pl.pin(resistor, "R0_A")
            outer = ax + sign * 1.2
            tap(a_net, resistor, "R0_A", [(outer, ay), (outer, ay - 1.5)])
            tap(b_net, resistor, "R0_B")

        cap = f"XCc{side}"
        place_device(cap, 12.0, -17.0, reverse=True)
        cx, cy = pl.pin(cap, "C0_TOP")
        tap(inp, cap, "C0_TOP", [(cx, cy + 2.0)])
        tap(hp, cap, "C0_BOT")
        tracks.update({inp: sign * 6.0, hp: sign * 4.5})

        def emitter_resistor(q, r, net):
            # Align the resistor's A pad with the HBT emitter bridge. Its B
            # pad faces the channel and connects to the substrate return.
            ey = pl.pin(q, "E_X")[1]
            place_device(r, 7.0, ey - stagger, align_a=True)
            a, b = P(q, "E_X"), P(r, "R0_A")
            nets.append({"net": net, "layer_role": "metal2", "pins": [a, b],
                         "legs": [{"a": a, "b": b}]})
            tap("vss", r, "R0_B")

        # Broadband and fixed high-pass branches.
        for q, r, y, base, emitter in (
            (qin, f"Rt1{side}", 0.0, inp, "e1" if side == "a" else "e2"),
            (f"XQf{side}", f"Rf{side}", 12.0, hp, f"ef{side}"),
        ):
            place_device(q, 17.0, y)
            tap(out_net, q, "C_X")
            tap(base, q, "B_X")
            emitter_resistor(q, r, emitter)

        # One driver and its two steering switches per bit. Each local
        # collector track ends at the second switch and is reused one bit up.
        for bit in range(3):
            tag = f"{side}{bit}"
            y = 24.0 + 36.0 * bit
            q, local = f"XQ{tag}", f"c{tag}"
            tracks[local] = sign * 6.0
            place_device(q, 17.0, y)
            tap(local, q, "C_X")
            tap(hp, q, "B_X")
            emitter_resistor(q, f"R{tag}", f"e{tag}")
            for switch, dy, steering, collector in (
                (f"XSp{tag}", 12.0, f"c{bit}", out_net),
                (f"XSn{tag}", 24.0, f"c{bit}b", cross_net),
            ):
                tracks[steering] = 1.0
                place_device(switch, 17.0, y + dy)
                tap(collector, switch, "C_X")
                tap(steering, switch, "B_X")
                tap(local, switch, "E_X")

    # Walk each trunk in physical order. Between the two plane changes each
    # leg is vertical on Metal3; its two pin approaches run on Metal2.
    for net, contacts in taps.items():
        contacts.sort(key=lambda contact: contact[2])
        x = tracks[net]
        legs = []
        for (a, approach_a, ya), (b, approach_b, yb) in zip(contacts, contacts[1:]):
            legs.append({"a": a, "b": b,
                         "waypoints_um": [*approach_a, [x, ya, "metal3"],
                                          [x, yb, "metal2"], *reversed(approach_b)]})
        nets.append({"net": net, "layer_role": "metal2",
                     "pins": [pin for pin, _, _ in contacts], "legs": legs})
    pins = []
    for net in spec["ports"]:
        (block, port), _, _ = taps[net][0]
        pins.append({"net": net, "block": block, "port": port})
    res = pl.compose(nets, pins, expect_ties=(1, 0), expect_wells=0)
    return routed_cell_summary("ctle", len(pl.spec["devs"]), nets, pins, res)


def main():
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    spice = parse_subckts(NETLIST)
    klt_on_path(os.path.join(os.path.dirname(sys.executable), "klt"))
    routed = {"ctle": build_ctle_routed, "lvl_cml2cmos": build_lvl_routed, "latch_cml": build_latch_routed,
              "clk_buf_quad": build_clk_buf_routed}
    summary = [routed[c](spice[c], out) for c in CELLS]
    # one stream holding all four cells (shared PDK sub-cells are merged by name)
    import klayout.db as kdb
    ly = kdb.Layout()
    opt = kdb.LoadLayoutOptions()
    opt.cell_conflict_resolution = kdb.LoadLayoutOptions.CellConflictResolution.SkipNewCell
    for c in CELLS:
        ly.read(os.path.join(out, f"{c}.gds"), opt)
    ly.write(os.path.join(out, "rx_core.gds"))
    # records must not leak host paths: shared rewrite to ./, $PDK_ROOT and <repo>
    scrub_host_paths(out)
    json.dump(summary, open(os.path.join(out, "summary.json"), "w"), indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
