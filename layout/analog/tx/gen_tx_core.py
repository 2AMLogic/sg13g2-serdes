#!/usr/bin/env python3
"""Generate the TX core analog cells (issue #110, T1 item 2, analog column).

One GDS per subckt (cell name == subckt name, plus tx_core_lib.gds holding all six) from design/tx/netlists/tx_top.spice:
every device is a `klt gen` cell (mos_array / res_array / cap_array / bjt_array,
SG13G2). Every cell composes from an explicit per-net route plan (issue #199,
build_tx_lvl_routed; issue #127, build_ffe_en_routed, build_bias_routed,
build_predriver_routed, build_driver_ffe_routed, build_mux_routed). Each plan
cell's evidence lives in its record; a subckt port becomes a cell pin on a
device terminal, and no capacitance, parasitic or 5 GHz claim is made (#94).

usage: gen_tx_core.py <netlist> <out-dir> [--klt PATH]   (needs PDK/PDK_ROOT env)
"""
import json, math, os, subprocess, sys, tempfile
import klayout.db as db

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from layout_common import (write_tie_block, parse_subckts, call_nodes, run_klt, um, scrub_host_paths, composed_pin, bbox_um,
                           bbox_origin, default_tie_blocks, compose_routed_cell, routed_cell_summary,
                           hbt_terminal_bridges)

CELLS = ["bias", "ffe_en", "mux2to1_cml", "predriver", "driver_ffe", "tx_lvl_cml2cmos"]
GAP, ROW_W, PIN = 4.0, 120.0, 0.5
M2, M2_PIN, M2_LBL = (10, 0), (10, 2), (10, 25)


def parse(path):
    """Shared subckt parse. Each X-prefixed device line becomes call_nodes'
    {name, model, nodes, kv} (layout_common); a subckt is then {ports, devs}."""
    subs = parse_subckts(path)
    for sub in subs.values():
        sub["devs"] = [call_nodes(t) for t in sub["devs"] if t[0].startswith("X")]
    return subs


def gen_params(d):
    kv, m = d["kv"], d["model"]
    if m in ("sg13_lv_nmos", "sg13_lv_pmos"):
        ng = int(kv.get("ng", 1))
        return "mos_array", {"w_um": um(kv["w"]) / ng, "l_um": um(kv["l"]), "fingers": ng, "rows": 1, "cols": 1,
                             "dummy": 0, "topology": "array", "gate_contact": True,
                             "flavor": "nfet" if m.endswith("nmos") else "pfet"}
    if m in ("rsil", "rppd"):
        total, w = um(kv["l"]), um(kv["w"])
        n = max(1, math.ceil(total / 40.0))
        return "res_array", {"length_um": total / n, "width_um": w, "num": n, "dummy": 0, "rows": n,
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


# ---------------------------------------------------------------------------
# tx_lvl_cml2cmos: the explicit per-net route plan (issue #199, first split of
# #127), the same shape as RX's lvl_cml2cmos plan in rx/gen_rx_cells.py: every
# net names its routing plane and the exact legs it is drawn as, steered
# through waypoints in free corridors, so nothing depends on gen-compose's
# automatic spanning-tree assignment (upstream gap
# 2AMLogic/klayout-tools#1962).
#
# Floorplan: five columns -- row A (y=0) nfets XMNt, XMN1, XMN2, XMNb, XMN3;
# row B (above the channel) pfets XMP1, XMP2, XMP3 with the well-tie strap in
# c1's row-B slot; the substrate-tie strap below row A's west end; the rppd
# bias resistor spans the width above the vdd trunk (west end into vdd, east
# end dropping to the vbm plane). Planes: metal2 = vss, s, d1, o1, out;
# metal3 = vdd, vbm. Crossing structure: vbm's channel horizontal must cross
# the d1 and o1 row-spanning verticals (metal2), so it rides metal3; the
# resistor's east drop stays east of the vdd trunk's east end so the metal3
# vertical never crosses it.
# ---------------------------------------------------------------------------
TXL_COLS = [("XMNt", "TIE_VDD"), ("XMN1", "XMP1"), ("XMN2", "XMP2"),
            ("XMNb", None), ("XMN3", "XMP3")]
TXL_GAP, TXL_WEST, TXL_CHANNEL = 5.0, 8.0, 6.0


def klt_on_path(klt):
    """compose_routed_cell resolves "klt" from PATH; the regen script passes
    the repo venv binary explicitly, so put its directory first."""
    os.environ["PATH"] = os.path.dirname(os.path.abspath(klt)) + os.pathsep + os.environ["PATH"]


def build_tx_lvl_routed(subs, out, klt):
    """Compose tx_lvl_cml2cmos from the explicit plan (issue #199)."""
    klt_on_path(klt)
    cell = "tx_lvl_cml2cmos"
    spec = subs[cell]
    work = os.path.join(out, cell)
    os.makedirs(work, exist_ok=True)
    reports, blocks, order = {}, [], []
    for d in spec["devs"]:
        gen, params = gen_params(d)
        gds = os.path.join(work, f"{d['name']}.gds")
        rep = run_klt(["klt", "gen", gen, "--pdk", "ihp-sg13g2",
                       "--params", json.dumps(params),
                       "--cell-name", f"{cell}_{d['name']}", "-o", gds,
                       "--format", "json"])
        rep["gds_path"] = gds
        reports[d["name"]] = rep
        blocks.append({"id": d["name"], "generator_report": rep})
        order.append(d["name"])
    tie_blocks, tie_order = default_tie_blocks(work, cell)
    blocks += tie_blocks
    order += tie_order

    # placement: columns of (row A nfet, row B pfet/tie), row-aligned bottoms
    col_x0, col_w, col_cx = {}, {}, {}
    x = TXL_WEST
    for ca, cb in TXL_COLS:
        ids = [i for i in (ca, cb) if i in reports or (i or "").startswith("TIE")]
        w = max(reports[i]["bbox_um"]["x1"] - reports[i]["bbox_um"]["x0"]
                if i in reports else 1.5 for i in ids)
        col_x0[ca], col_w[ca], col_cx[ca] = x, w, x + w / 2
        x += w + TXL_GAP
    row_a_top = max(reports[ca]["bbox_um"]["y1"] for ca, _ in TXL_COLS)
    y_b = round(row_a_top + TXL_CHANNEL, 1)
    origins = {}
    for ca, cb in TXL_COLS:
        b = reports[ca]["bbox_um"]
        origins[ca] = {"x": round(col_x0[ca] - b["x0"], 3), "y": round(-b["y0"], 3)}
        if cb == "TIE_VDD":
            origins[cb] = {"x": round(col_x0[ca], 3), "y": round(y_b, 3)}
        elif cb in reports:
            b = reports[cb]["bbox_um"]
            # align the pfet's D/S pad x with the nfet's below: mos pads are
            # Metal2, and a 0.15 um offset (the pfet bbox's -0.15 origin)
            # makes the router's trunk face the device pad edge 0.04 um away
            # (metal2.space.1 on the first scratch build)
            nd = next(p["x_um"] for p in reports[ca]["ports"] if p["name"] == "U0_D")
            pd = next(p["x_um"] for p in reports[cb]["ports"] if p["name"] == "U0_D")
            origins[cb] = {"x": round(origins[ca]["x"] + (nd - pd), 3),
                           "y": round(y_b - b["y0"], 3)}
    origins["TIE_VSS"] = {"x": 0.5, "y": -6.5}
    row_b_top = max(bbox_um(reports[cb], origins[cb])[3] for _, cb in TXL_COLS if cb in reports)
    # the rppd body: above the vdd trunk, starting over column 3, so its east
    # pad clears the vdd trunk's east end (the vbm drop must not cross it)
    origins["XRbm"] = {"x": round(col_x0["XMN2"], 3), "y": round(row_b_top + 5.3, 1)}
    rb = bbox_um(reports["XRbm"], origins["XRbm"])
    res_x0, res_y0 = rb[0], rb[1]
    res_cy = round(res_y0 + 0.25, 2)

    # free-corridor coordinates (um)
    jog1 = round(row_b_top + 0.8, 1)     # metal2: d1 gate jog above row B
    jog2 = round(row_b_top + 1.6, 1)     # metal2: o1 gate jog above row B
    vdd_y = round(row_b_top + 2.8, 1)    # metal3: vdd trunk
    vss_y = -2.5                         # metal2: vss trunk below row A
    s_y = -1.4                           # metal2: s trunk below row A
    ch_o = 3.5                           # metal2: o1 low corridor over row A east
    vbm_y = round(row_a_top + 2.2, 1)    # metal3: vbm channel trunk
    out_mid = round(vbm_y - 2.0, 1)      # metal2: out vertical mid-height
    d1_mid = out_mid                     # metal2: d1 vertical mid-height
    g = lambda k, dx: round((col_x0[k] + col_w[k]) + dx, 1)
    vdd_w = 6.0
    pin_x = lambda b, p: round(composed_pin(b, p, reports, origins)["x"], 2)
    pin_y = lambda b, p: round(composed_pin(b, p, reports, origins)["y"], 2)
    tie_w_cx = round(origins["TIE_VDD"]["x"] + 0.75, 1)
    tie_s_cx = round(origins["TIE_VSS"]["x"] + 0.75, 1)
    vdd_3, vdd_5 = pin_x("XMP2", "U0_S"), pin_x("XMP3", "U0_S")
    vss_t = pin_x("XMNt", "U0_S")        # vss drops go straight down off each
    vss_b = pin_x("XMNb", "U0_S")        # S pad, then along the trunk: a drop
    vss_o = pin_x("XMN3", "U0_S")        # that first runs at pad level would
    s_1 = pin_x("XMNt", "U0_D")          # cross the neighbouring D pad
    s_2, s_3 = pin_x("XMN1", "U0_S"), pin_x("XMN2", "U0_S")
    # trunk lanes sit exactly on the pad centre they feed: an offset lane makes
    # the router tile a 0.02-0.06 um sliver next to its via landing (DRC
    # metal2/metal3.space.1 on the first scratch build)
    d1_2 = pin_x("XMP1", "U0_D")
    o_3 = pin_x("XMN2", "U0_D")
    o_5w, o_5g = g("XMN3", -0.9), pin_x("XMN3", "U0_G")
    v4 = g("XMNb", 0.55)
    b_drop = round(rb[2] + 0.3, 1)       # east of the vdd trunk's east end
    a_drop = round(col_x0["XMN2"] - 0.9, 1)
    g1_x = pin_x("XMNt", "U0_G")
    # the out lane cannot ride the D pad centre: there it runs 0.02 um from
    # XMN3.G's metal2 landing (net o1), and the router rejected the planned
    # leg. It leaves the XMN3.D pad horizontally to a lane 0.75 um east of the
    # pad centre, rises clear of both landings, and re-enters XMP3.D's pad.
    out_5 = round(pin_x("XMP3", "U0_D") + 0.75, 2)
    out_lo, out_hi = (pin_y("XMN3", "U0_D"), pin_y("XMP3", "U0_D"))
    P = lambda b, p: [b, p]
    nets = [
        {"net": "vdd", "layer_role": "metal3",
         "pins": [P("XMP1", "U0_S"), P("XMP2", "U0_S"), P("XMP3", "U0_S"),
                  P("XRbm", "R0_A"), P("TIE_VDD", "TAP")],
         "legs": [
             {"a": P("TIE_VDD", "TAP"), "b": P("XMP1", "U0_S"),
              "waypoints_um": [[tie_w_cx, vdd_y], [vdd_w, vdd_y]]},
             {"a": P("XMP2", "U0_S"), "b": P("XMP1", "U0_S"),
              "waypoints_um": [[vdd_3, vdd_y], [vdd_w, vdd_y]]},
             {"a": P("XMP3", "U0_S"), "b": P("XMP1", "U0_S"),
              "waypoints_um": [[vdd_5, vdd_y], [vdd_w, vdd_y]]},
             {"a": P("XRbm", "R0_A"), "b": P("XMP1", "U0_S"),
              "waypoints_um": [[a_drop, res_cy], [a_drop, vdd_y], [vdd_w, vdd_y]]}]},
        {"net": "vss", "layer_role": "metal2",
         "pins": [P("XMNt", "U0_S"), P("XMNb", "U0_S"), P("XMN3", "U0_S"),
                  P("TIE_VSS", "TAP")],
         "legs": [
             {"a": P("TIE_VSS", "TAP"), "b": P("XMNt", "U0_S"),
              "waypoints_um": [[tie_s_cx, vss_y], [vss_t, vss_y]]},
             {"a": P("XMNb", "U0_S"), "b": P("XMNt", "U0_S"),
              "waypoints_um": [[vss_b, vss_y], [vss_t, vss_y]]},
             {"a": P("XMN3", "U0_S"), "b": P("XMNt", "U0_S"),
              "waypoints_um": [[vss_o, vss_y], [vss_t, vss_y]]}]},
        {"net": "s", "layer_role": "metal2",
         "pins": [P("XMNt", "U0_D"), P("XMN1", "U0_S"), P("XMN2", "U0_S")],
         "legs": [
             {"a": P("XMN1", "U0_S"), "b": P("XMNt", "U0_D"),
              "waypoints_um": [[s_2, s_y], [s_1, s_y]]},
             {"a": P("XMN2", "U0_S"), "b": P("XMN1", "U0_S"),
              "waypoints_um": [[s_3, s_y], [s_2, s_y]]}]},
        {"net": "d1", "layer_role": "metal2",
         "pins": [P("XMN1", "U0_D"), P("XMP1", "U0_D"), P("XMP1", "U0_G"),
                  P("XMP2", "U0_G")],
         "legs": [
             {"a": P("XMN1", "U0_D"), "b": P("XMP1", "U0_D"),
              "waypoints_um": [[d1_2, d1_mid]]},
             {"a": P("XMP1", "U0_G"), "b": P("XMP1", "U0_D"),
              "waypoints_um": [[d1_2, jog1]]},
             {"a": P("XMP2", "U0_G"), "b": P("XMP1", "U0_D"),
              "waypoints_um": [[d1_2, jog1]]}]},
        {"net": "o1", "layer_role": "metal2",
         "pins": [P("XMN2", "U0_D"), P("XMP2", "U0_D"), P("XMN3", "U0_G"),
                  P("XMP3", "U0_G")],
         "legs": [
             {"a": P("XMN2", "U0_D"), "b": P("XMP2", "U0_D"),
              "waypoints_um": [[o_3, d1_mid]]},
             {"a": P("XMN3", "U0_G"), "b": P("XMP2", "U0_D"),
              "waypoints_um": [[o_5w, ch_o], [o_3, ch_o]]},
             {"a": P("XMP3", "U0_G"), "b": P("XMP2", "U0_D"),
              "waypoints_um": [[o_5g, jog2], [o_3, jog2]]}]},
        {"net": "vbm", "layer_role": "metal3",
         "pins": [P("XMNt", "U0_G"), P("XMNb", "U0_G"), P("XMNb", "U0_D"),
                  P("XRbm", "R0_B")],
         "legs": [
             {"a": P("XRbm", "R0_B"), "b": P("XMNt", "U0_G"),
              "waypoints_um": [[b_drop, res_cy], [b_drop, vbm_y], [g1_x, vbm_y]]},
             {"a": P("XMNb", "U0_G"), "b": P("XMNt", "U0_G"),
              "waypoints_um": [[v4, vbm_y], [g1_x, vbm_y]]},
             {"a": P("XMNb", "U0_D"), "b": P("XMNt", "U0_G"),
              "waypoints_um": [[v4, 0.9], [g1_x, vbm_y]]}]},
        {"net": "out", "layer_role": "metal2",
         "pins": [P("XMP3", "U0_D"), P("XMN3", "U0_D")],
         "legs": [{"a": P("XMN3", "U0_D"), "b": P("XMP3", "U0_D"),
                   "waypoints_um": [[out_5, out_lo], [out_5, out_hi]]}]},
        # the two gate inputs are cell ports on a single terminal: nothing to
        # route, declared so the plan lists every netlist net
        {"net": "inp", "layer_role": "metal2", "pins": [P("XMN1", "U0_G")], "legs": []},
        {"net": "inn", "layer_role": "metal2", "pins": [P("XMN2", "U0_G")], "legs": []},
    ]
    pins = [{"net": n, "block": b, "port": p} for n, b, p in (
        ("vdd", "TIE_VDD", "TAP"), ("vss", "TIE_VSS", "TAP"),
        ("inp", "XMN1", "U0_G"), ("inn", "XMN2", "U0_G"),
        ("out", "XMP3", "U0_D"))]
    nw_y0 = round(y_b + 1.0, 1)
    last_x1 = max(bbox_um(reports[cb], origins[cb])[2] for _, cb in TXL_COLS if cb in reports)
    nwell_boxes = [[round(TXL_WEST - 0.5, 1), nw_y0, round(last_x1 + 0.3, 1),
                    round(nw_y0 + 1.0, 1)]]
    req, res_ = compose_routed_cell(out, cell, "ihp-sg13g2", blocks, order, origins,
                                     nets, pins, nwell_boxes, subckt=spec)
    return routed_cell_summary(cell, len(spec["devs"]), nets, pins, res_)


# ---------------------------------------------------------------------------
# ffe_en: the explicit per-net route plan (issue #127). Three identical
# slices along x, each a pure translation of the last by one resistor pitch:
# the inverter column (nfet XMNi in row A at y=0, pfet XMPi above it with
# orientation mirror_y, so its gate pad faces the nfet's and `en` is one
# straight vertical), the enable pull-down XMNd east of it, and the slice's
# bias resistor XRb above the channel with both terminals on its west edge.
# The pfet wells merge into one NWell strip under the vdd trunk; the well-tie
# strap sits west of the first pfet, the substrate-tie strap below row A.
# Planes: metal2 = vss, en*, enb*, vbp*; metal3 = vdd, vbn. Each vbp lane
# (metal2) crosses both metal3 trunks on its way to its resistor's top-west
# terminal, and vbn rides metal3 so its stubs into the resistors' bottom-west
# terminals pass under those lanes.
# ---------------------------------------------------------------------------
FFE_SLICES = 3
FFE_GAP_R = 3.0        # um between two resistors
FFE_RES_X0 = 10.0      # west edge of the first resistor
FFE_RES_DX = 6.0       # a resistor's west edge east of its slice's inverter column
FFE_ND_DX = 2.3        # XMNd east of its inverter's nfet
FFE_LANE = 0.75        # a lane this far east of the D pad centre it leaves
FFE_WELL_GAP = 1.2     # inverter nfet to the pfet NWell above it
FFE_CH2 = 3.2          # pfet row to the resistor row


def build_ffe_en_routed(subs, out, klt):
    """Compose ffe_en from the explicit plan (issue #127)."""
    klt_on_path(klt)
    cell = "ffe_en"
    spec = subs[cell]
    work = os.path.join(out, cell)
    os.makedirs(work, exist_ok=True)
    reports, blocks, order, orient = {}, [], [], {}
    for d in spec["devs"]:
        gen, params = gen_params(d)
        gds = os.path.join(work, f"{d['name']}.gds")
        rep = run_klt(["klt", "gen", gen, "--params", json.dumps(params),
                       "--cell-name", f"{cell}_{d['name']}", "-o", gds, "--format", "json"])
        rep["gds_path"] = gds
        reports[d["name"]] = rep
        if d["model"] == "sg13_lv_pmos":
            # mos_array draws the gate pad at the device top: flipped, the
            # pfet's gate pad faces the nfet's below it
            orient[d["name"]] = "mirror_y"
        blocks.append({"id": d["name"], "generator_report": rep,
                       **({"orientation": "mirror_y"} if d["name"] in orient else {})})
        order.append(d["name"])
    tie_blocks, tie_order = default_tie_blocks(work, cell)
    blocks += tie_blocks
    order += tie_order

    # placement: slice i's inverter column at x_i, its pull-down east of it
    # and its resistor above the channel
    res_w = reports["XRb0"]["bbox_um"]["x1"] - reports["XRb0"]["bbox_um"]["x0"]
    # the flipped pfet's NWell starts FFE_WELL_GAP above the inverter nfet
    y_pf = round(reports["XMNi0"]["bbox_um"]["y1"] + FFE_WELL_GAP + reports["XMPi0"]["bbox_um"]["y1"], 3)
    pfet_top = round(y_pf - reports["XMPi0"]["bbox_um"]["y0"], 3)
    res_y0 = round(pfet_top + FFE_CH2, 1)
    origins, res_x = {}, {}
    for i in range(FFE_SLICES):
        res_x[i] = round(FFE_RES_X0 + i * (res_w + FFE_GAP_R), 3)
        x = round(res_x[i] - FFE_RES_DX, 3)
        origins[f"XRb{i}"] = {"x": res_x[i], "y": res_y0}
        origins[f"XMNi{i}"] = {"x": x, "y": 0.0}
        origins[f"XMPi{i}"] = {"x": x, "y": y_pf}
        origins[f"XMNd{i}"] = {"x": round(x + FFE_ND_DX, 3), "y": 0.0}
    x0 = origins["XMNi0"]["x"]
    origins["TIE_VSS"] = {"x": round(x0 - 3.5, 1), "y": -6.5}
    o = lambda b: orient.get(b, "none")
    pin = lambda b, p: [composed_pin(b, p, reports, origins, o(b))[k] for k in ("x", "y")]
    box = lambda b: bbox_um(reports[b], origins[b], o(b))
    # the NWell strip joins the three pfet wells and the well tie: clear of
    # every nfet below it, so it starts above row A's tallest device
    nw_y0 = round(max(box(b)[3] for b in origins if b.startswith(("XMNi", "XMNd"))) + 0.3, 1)
    origins["TIE_VDD"] = {"x": round(x0 - 3.0, 1), "y": round(nw_y0 - 0.8, 1)}
    nwell_boxes = [[round(origins["TIE_VDD"]["x"] - 0.25, 1), nw_y0,
                    round(box(f"XMPi{FFE_SLICES - 1}")[2] + 0.3, 1), round(pfet_top - 0.2, 1)]]

    # free-corridor coordinates (um)
    vss_y = -2.5                            # metal2: vss trunk below row A
    vdd_y = round(pfet_top + 1.0, 3)        # metal3: vdd trunk above the pfets
    vbn_y = round(res_y0 - 0.8, 1)          # metal3: vbn trunk below the resistors
    stub = 0.6                              # a vbn stub this far west of a resistor
    a_y, b_y = pin("XRb0", "R0_A")[1], pin("XRb0", "R7_B")[1]
    tie_w_cx = round(origins["TIE_VDD"]["x"] + 0.75, 1)
    tie_s_cx = round(origins["TIE_VSS"]["x"] + 0.75, 1)
    P = lambda b, p: [b, p]
    s_x = lambda i, b: pin(f"{b}{i}", "U0_S")[0]
    vss_legs = [{"a": P("TIE_VSS", "TAP"), "b": P("XMNi0", "U0_S"),
                 "waypoints_um": [[tie_s_cx, vss_y], [s_x(0, "XMNi"), vss_y]]}]
    for i in range(FFE_SLICES):
        # each S pad drops straight to the trunk, then runs along it
        vss_legs.append({"a": P(f"XMNd{i}", "U0_S"), "b": P(f"XMNi{i}", "U0_S"),
                         "waypoints_um": [[s_x(i, "XMNd"), vss_y], [s_x(i, "XMNi"), vss_y]]})
        if i:
            vss_legs.append({"a": P(f"XMNi{i}", "U0_S"), "b": P(f"XMNd{i - 1}", "U0_S"),
                             "waypoints_um": [[s_x(i, "XMNi"), vss_y], [s_x(i - 1, "XMNd"), vss_y]]})
    nets = [
        {"net": "vdd", "layer_role": "metal3",
         "pins": [P(f"XMPi{i}", "U0_S") for i in range(FFE_SLICES)] + [P("TIE_VDD", "TAP")],
         "legs": [{"a": P("TIE_VDD", "TAP"), "b": P("XMPi0", "U0_S"),
                   "waypoints_um": [[tie_w_cx, vdd_y], [s_x(0, "XMPi"), vdd_y]]}] +
                  [{"a": P(f"XMPi{i}", "U0_S"), "b": P("XMPi0", "U0_S"),
                    "waypoints_um": [[s_x(i, "XMPi"), vdd_y], [s_x(0, "XMPi"), vdd_y]]}
                   for i in range(1, FFE_SLICES)]},
        {"net": "vss", "layer_role": "metal2",
         "pins": [P(f"{b}{i}", "U0_S") for i in range(FFE_SLICES) for b in ("XMNi", "XMNd")]
                 + [P("TIE_VSS", "TAP")],
         "legs": vss_legs},
        {"net": "vbn", "layer_role": "metal3",
         "pins": [P(f"XRb{i}", "R0_A") for i in range(FFE_SLICES)],
         "legs": [{"a": P(f"XRb{i}", "R0_A"), "b": P(f"XRb{i - 1}", "R0_A"),
                   "waypoints_um": [[round(res_x[i] - stub, 3), a_y], [round(res_x[i] - stub, 3), vbn_y],
                                    [round(res_x[i - 1] - stub, 3), vbn_y], [round(res_x[i - 1] - stub, 3), a_y]]}
                  for i in range(1, FFE_SLICES)]},
    ]
    pins = [{"net": "vdd", "block": "TIE_VDD", "port": "TAP"}, {"net": "vss", "block": "TIE_VSS", "port": "TAP"},
            {"net": "vbn", "block": "XRb0", "port": "R0_A"}]
    for i in range(FFE_SLICES):
        ni, pi, nd, rb = (f"{b}{i}" for b in ("XMNi", "XMPi", "XMNd", "XRb"))
        d_n, d_p = pin(ni, "U0_D"), pin(pi, "U0_D")
        x_l = round(d_n[0] + FFE_LANE, 3)       # enb lane, between the inverter and XMNd
        jog = round(box(nd)[3] + 0.5, 1)        # enb over XMNd's gate pad
        x_v = round(pin(nd, "U0_D")[0] + FFE_LANE, 3)   # vbp lane, east of XMNd
        nets += [
            {"net": f"vbp{i}", "layer_role": "metal2", "pins": [P(nd, "U0_D"), P(rb, "R7_B")],
             "legs": [{"a": P(nd, "U0_D"), "b": P(rb, "R7_B"),
                       "waypoints_um": [[x_v, pin(nd, "U0_D")[1]], [x_v, b_y]]}]},
            {"net": f"en{i}", "layer_role": "metal2", "pins": [P(ni, "U0_G"), P(pi, "U0_G")],
             "legs": [{"a": P(ni, "U0_G"), "b": P(pi, "U0_G")}]},
            {"net": f"enb{i}", "layer_role": "metal2",
             "pins": [P(ni, "U0_D"), P(pi, "U0_D"), P(nd, "U0_G")],
             "legs": [{"a": P(ni, "U0_D"), "b": P(pi, "U0_D"), "waypoints_um": [[x_l, d_n[1]], [x_l, d_p[1]]]},
                      {"a": P(nd, "U0_G"), "b": P(ni, "U0_D"),
                       "waypoints_um": [[pin(nd, "U0_G")[0], jog], [x_l, jog], [x_l, d_n[1]]]}]},
        ]
        pins += [{"net": f"en{i}", "block": ni, "port": "U0_G"}, {"net": f"vbp{i}", "block": rb, "port": "R7_B"}]
    _, res_ = compose_routed_cell(out, cell, "ihp-sg13g2", blocks, order, origins,
                                   nets, pins, nwell_boxes, subckt=spec)
    summary = routed_cell_summary(cell, len(spec["devs"]), nets, pins, res_)
    summary["block_orientation"] = orient
    return summary


# ---------------------------------------------------------------------------
# The HBT cells (issue #127): bias, predriver, driver_ffe and mux2to1_cml.
# Every npn13G2 block goes through hbt_terminal_bridges before composition
# (a Metal1 bridge per C and B rail, a Metal2 bridge over the emitters, ports
# at the block's ends and the north / south stubs a plan asks for), and every
# net is an explicit plan as in the CMOS cells above. A leg leaves an HBT end
# the way its terminal sits: C (y 4.46) up, B (y 2.19) down, E (y 3.325)
# sideways -- so no leg crosses another terminal's landing; a leg that must
# cross a same-plane net names its own layer_role or a plane-changing waypoint.
# No engine at klt 0.9.0 extracts npn13G2, so an HBT cell has no LVS match to
# gate on: what stands in for it is the plan-is-the-netlist gate (Plan.compose
# -> assert_plan_is_netlist) followed by the leg and drawn-metal gates.
# ---------------------------------------------------------------------------
class Plan:
    """One routed cell under construction: its device blocks and placement."""

    def __init__(self, cell, spec, out):
        self.cell, self.spec = cell, spec
        self.work = os.path.join(out, cell)
        os.makedirs(self.work, exist_ok=True)
        self.reports, self.blocks, self.order, self.origins, self.orient = {}, [], [], {}, {}

    def dev(self, name, orient=None, north=(), south=()):
        """`klt gen` device `name` of the subckt (an HBT with its bridges)."""
        d = next(d for d in self.spec["devs"] if d["name"] == name)
        gen, params = gen_params(d)
        gds = os.path.join(self.work, f"{name}.gds")
        rep = run_klt(["klt", "gen", gen, "--pdk", "ihp-sg13g2", "--params", json.dumps(params),
                       "--cell-name", f"{self.cell}_{name}", "-o", gds, "--format", "json"])
        rep["gds_path"] = gds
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


def build_bias_routed(subs, out, klt):
    """Compose bias from the explicit plan (issue #127).

    Floorplan: the reference HBT XQref at the west, the vbn capacitor XCvbn
    east of it, the vdd resistor XRref above both (mirror_x, so its vbn end is
    its west one), the emitter resistor XRer below the capacitor (er at its
    west end), the substrate tie at the south-west. Planes: metal2 = vbn, er;
    metal3 = vss. The lanes: vbn comes down the west edge to XQref.C, whose
    bridge carries it to C_X and over the capacitor to C0_TOP; B_W loops to
    C_W west of the HBT; E_X drops east of the HBT to XRer.A; vss is a metal3
    trunk below XRer from the tie strap to XRer.B and up to C0_BOT.
    """
    klt_on_path(klt)
    pl = Plan("bias", subs["bias"], out)
    pl.dev("XQref")
    pl.dev("XCvbn")
    pl.dev("XRref", orient="mirror_x")
    pl.dev("XRer")
    pl.ties(well=False)
    pl.place("XQref", 0.0, 0.0)
    q = pl.box("XQref")
    pl.place("XCvbn", round(q[2] + 5.3, 3), q[1])
    pl.place("XRref", q[0], round(pl.box("XCvbn")[3] + 9.66, 3))
    pl.place("XRer", pl.box("XCvbn")[0], round(q[1] - 10.0, 3))
    pl.origins["TIE_VSS"] = {"x": -5.0, "y": -16.5}
    tap, top, bot = pl.pin("TIE_VSS", "TAP"), pl.pin("XCvbn", "C0_TOP"), pl.pin("XCvbn", "C0_BOT")
    c_w, c_x, b_w, e_x = (pl.pin("XQref", t) for t in ("C_W", "C_X", "B_W", "E_X"))
    ref_b, er_a, er_b = pl.pin("XRref", "R2_B"), pl.pin("XRer", "R0_A"), pl.pin("XRer", "R0_B")
    # free-corridor coordinates (um)
    vbn_lane = round(q[0] - 1.5, 3)              # metal2: vbn down the west edge
    loop_x = round(q[0] - 0.5, 3)                # metal2: the B_W -> C_W loop
    cap = pl.box("XCvbn")
    over_x = round(q[2] + 1.8, 3)                # metal2: vbn up east of XQref
    over_y = round(cap[3] + 1.7, 3)              # metal2: vbn over the capacitor to C0_TOP
    er_lane = round(q[2] + 4.0, 3)               # metal2: er down to XRer.A
    vss_lane = round(er_lane + 1.3, 3)           # metal3: vss up to C0_BOT
    vss_y = round(pl.box("XRer")[1] - 4.0, 1)    # metal3: vss trunk below XRer
    vss_e = round(pl.box("XRer")[2] + 1.4, 3)    # metal3: XRer.B's drop east of the resistor
    nets = [
        {"net": "vbn", "layer_role": "metal2",
         "pins": [P("XRref", "R2_B"), P("XQref", "C_W"), P("XQref", "C_X"), P("XQref", "B_W"),
                  P("XCvbn", "C0_TOP")],
         "legs": [
             {"a": P("XRref", "R2_B"), "b": P("XQref", "C_W"),
              "waypoints_um": [[vbn_lane, ref_b[1]], [vbn_lane, c_w[1]]]},
             {"a": P("XQref", "C_W"), "b": P("XQref", "C_X"), "layer_role": "metal"},
             {"a": P("XQref", "C_X"), "b": P("XCvbn", "C0_TOP"),
              "waypoints_um": [[over_x, c_x[1]], [over_x, over_y], [top[0], over_y]]},
             {"a": P("XQref", "B_W"), "b": P("XQref", "C_W"),
              "waypoints_um": [[loop_x, b_w[1]], [loop_x, c_w[1]]]}]},
        {"net": "er", "layer_role": "metal2", "pins": [P("XQref", "E_X"), P("XRer", "R0_A")],
         "legs": [{"a": P("XQref", "E_X"), "b": P("XRer", "R0_A"),
                   "waypoints_um": [[er_lane, e_x[1]], [er_lane, er_a[1]]]}]},
        {"net": "vss", "layer_role": "metal3",
         "pins": [P("TIE_VSS", "TAP"), P("XRer", "R0_B"), P("XCvbn", "C0_BOT")],
         "legs": [{"a": P("TIE_VSS", "TAP"), "b": P("XRer", "R0_B"),
                   "waypoints_um": [[tap[0], vss_y], [vss_e, vss_y], [vss_e, er_b[1]]]},
                  {"a": P("TIE_VSS", "TAP"), "b": P("XCvbn", "C0_BOT"),
                   "waypoints_um": [[tap[0], vss_y], [vss_lane, vss_y], [vss_lane, bot[1]]]}]},
        {"net": "vdd", "layer_role": "metal3", "pins": [P("XRref", "R0_A")], "legs": []},
    ]
    pins = [{"net": "vdd", "block": "XRref", "port": "R0_A"}, {"net": "vbn", "block": "XCvbn", "port": "C0_TOP"},
            {"net": "vss", "block": "TIE_VSS", "port": "TAP"}]
    res = pl.compose(nets, pins, expect_ties=(1, 0), expect_wells=0)
    return routed_cell_summary("bias", len(pl.spec["devs"]), nets, pins, res)


def build_predriver_routed(subs, out, klt):
    """Compose predriver from the explicit plan (issue #127).

    Floorplan: the input pair XQ1 (outn) and XQ2 (outp) with the tail XQt
    between them, one row; the tail resistor XRe below XQt; above, the loads
    XRL2 (outn, west) and XRL1 (outp, east, mirror_x so its pads face the
    cell edge) with the vdd resistor XRS between them; the substrate tie at
    the south-west. Planes: metal2 = vss, e, et, outn, outp; metal3 = vl.
    Lanes: each emitter leaves its block sideways and rises onto the tail's C
    bridge at the near end, the bridge itself tying C_W to C_X; et drops west
    of XQt to XRe.A and vss runs a trunk below it; each output climbs its own
    outer edge to its load's top pad; vl is a metal3 trunk under the resistor
    row from XRS.B up into both loads' bottom pad. The three base pins sit on
    south stubs: inp, inn and vbn.
    """
    klt_on_path(klt)
    pl = Plan("predriver", subs["predriver"], out)
    for q in ("XQ1", "XQt", "XQ2"):
        pl.dev(q, south=(1,))
    pl.dev("XRe")
    pl.dev("XRS")
    pl.dev("XRL1", orient="mirror_x")
    pl.dev("XRL2")
    pl.ties(well=False)
    # placement (um): HBT row at y = 0, 6 um between blocks
    x = 0.0
    for q in ("XQ1", "XQt", "XQ2"):
        pl.place(q, round(x, 3), 0.0)
        x = pl.box(q)[2] + 6.0
    q1, qt, q2 = pl.box("XQ1"), pl.box("XQt"), pl.box("XQ2")
    re_box = pl.reports["XRe"]["bbox_um"]
    pl.place("XRe", round((qt[0] + qt[2]) / 2 - re_box["x1"] / 2 + 3.0, 3), -12.0)
    y_res = 14.0                                   # bottom of the load row
    out_lane = 1.5                                 # an output lane this far outside its HBT
    outp_lane, outn_lane = round(q2[2] + out_lane, 3), round(q1[0] - out_lane, 3)
    pl.place("XRL2", round(outn_lane + 2.5, 3), y_res)
    rl1 = pl.reports["XRL1"]["bbox_um"]
    pl.place("XRL1", round(outp_lane - 2.5 - (rl1["x1"] - rl1["x0"]), 3), y_res)
    pl.place("XRS", round(pl.box("XRL2")[2] + 3.9, 3), round(y_res + 4.2, 3))
    pl.origins["TIE_VSS"] = {"x": -6.5, "y": -18.75}
    tap = pl.pin("TIE_VSS", "TAP")
    c1w, e1x, cxw, cxx, c2x, e2w, etw = (pl.pin(b, p) for b, p in (
        ("XQ1", "C_W"), ("XQ1", "E_X"), ("XQt", "C_W"), ("XQt", "C_X"), ("XQ2", "C_X"),
        ("XQ2", "E_W"), ("XQt", "E_W")))
    re_a, re_b, rs_b = pl.pin("XRe", "R0_A"), pl.pin("XRe", "R0_B"), pl.pin("XRS", "R0_B")
    ln_a, ln_b, lp_a, lp_b = (pl.pin(b, p) for b, p in (
        ("XRL2", "R0_A"), ("XRL2", "R1_B"), ("XRL1", "R0_A"), ("XRL1", "R1_B")))
    # free-corridor coordinates (um)
    e_w_lane = round(q1[2] + 2.4, 3)        # metal2: XQ1.E_X rises onto XQt.C_W here
    e_e_lane = round(q2[0] - 2.4, 3)        # metal2: XQt.C_X drops onto XQ2.E_W here
    et_lane = round(qt[0] - 0.9, 3)         # metal2: et down west of XQt
    vss_y = round(pl.box("XRe")[1] - 4.0, 1)  # metal2: vss trunk below XRe
    vss_e = round(pl.box("XRe")[2] + 1.4, 3)  # metal2: XRe.B's drop east of the resistor
    vl_y = round(y_res - 1.5, 3)            # metal3: vl trunk under the load row
    vl_w, vl_e = round(ln_a[0] - 1.5, 3), round(lp_a[0] + 1.2, 3)   # metal3: into the loads' bottom pads
    vl_drop = round(rs_b[0] + 1.4, 3)       # metal3: XRS.B's drop east of the resistor
    nets = [
        {"net": "e", "layer_role": "metal2",
         "pins": [P("XQ1", "E_X"), P("XQt", "C_W"), P("XQt", "C_X"), P("XQ2", "E_W")],
         "legs": [{"a": P("XQ1", "E_X"), "b": P("XQt", "C_W"),
                   "waypoints_um": [[e_w_lane, e1x[1]], [e_w_lane, cxw[1]]]},
                  {"a": P("XQt", "C_W"), "b": P("XQt", "C_X"), "layer_role": "metal"},
                  {"a": P("XQt", "C_X"), "b": P("XQ2", "E_W"),
                   "waypoints_um": [[e_e_lane, cxx[1]], [e_e_lane, e2w[1]]]}]},
        {"net": "et", "layer_role": "metal2", "pins": [P("XQt", "E_W"), P("XRe", "R0_A")],
         "legs": [{"a": P("XQt", "E_W"), "b": P("XRe", "R0_A"),
                   "waypoints_um": [[et_lane, etw[1]], [et_lane, re_a[1]]]}]},
        {"net": "vss", "layer_role": "metal2", "pins": [P("TIE_VSS", "TAP"), P("XRe", "R0_B")],
         "legs": [{"a": P("TIE_VSS", "TAP"), "b": P("XRe", "R0_B"),
                   "waypoints_um": [[tap[0], vss_y], [vss_e, vss_y], [vss_e, re_b[1]]]}]},
        {"net": "outn", "layer_role": "metal2", "pins": [P("XQ1", "C_W"), P("XRL2", "R1_B")],
         "legs": [{"a": P("XQ1", "C_W"), "b": P("XRL2", "R1_B"),
                   "waypoints_um": [[outn_lane, c1w[1]], [outn_lane, ln_b[1]]]}]},
        {"net": "outp", "layer_role": "metal2", "pins": [P("XQ2", "C_X"), P("XRL1", "R1_B")],
         "legs": [{"a": P("XQ2", "C_X"), "b": P("XRL1", "R1_B"),
                   "waypoints_um": [[outp_lane, c2x[1]], [outp_lane, lp_b[1]]]}]},
        {"net": "vl", "layer_role": "metal3",
         "pins": [P("XRS", "R0_B"), P("XRL2", "R0_A"), P("XRL1", "R0_A")],
         "legs": [{"a": P("XRS", "R0_B"), "b": P("XRL2", "R0_A"),
                   "waypoints_um": [[vl_drop, rs_b[1]], [vl_drop, vl_y], [vl_w, vl_y], [vl_w, ln_a[1]]]},
                  {"a": P("XRS", "R0_B"), "b": P("XRL1", "R0_A"),
                   "waypoints_um": [[vl_drop, rs_b[1]], [vl_drop, vl_y], [vl_e, vl_y], [vl_e, lp_a[1]]]}]},
        {"net": "vdd", "layer_role": "metal3", "pins": [P("XRS", "R0_A")], "legs": []},
        {"net": "inp", "layer_role": "metal2", "pins": [P("XQ1", "B_S1")], "legs": []},
        {"net": "inn", "layer_role": "metal2", "pins": [P("XQ2", "B_S1")], "legs": []},
        {"net": "vbn", "layer_role": "metal2", "pins": [P("XQt", "B_S1")], "legs": []},
    ]
    pins = [{"net": "inp", "block": "XQ1", "port": "B_S1"}, {"net": "inn", "block": "XQ2", "port": "B_S1"},
            {"net": "vbn", "block": "XQt", "port": "B_S1"}, {"net": "outp", "block": "XQ2", "port": "C_X"},
            {"net": "outn", "block": "XQ1", "port": "C_W"}, {"net": "vdd", "block": "XRS", "port": "R0_A"},
            {"net": "vss", "block": "TIE_VSS", "port": "TAP"}]
    res = pl.compose(nets, pins, expect_ties=(1, 0), expect_wells=0)
    return routed_cell_summary("predriver", len(pl.spec["devs"]), nets, pins, res)


def build_driver_ffe_routed(subs, out, klt):
    """Compose driver_ffe from the explicit plan (issue #127).

    Floorplan: four predriver-style rows stacked south to north -- the main
    pair (XQM1 outn / XQTM / XQM2 outp) and the three FFE taps (XQPkb outn /
    XQTPk / XQPka outp), every row centred on one x -- each tail resistor
    below its tail HBT, the two load resistors XRT2 (outn, mirror_x so its B
    end faces west) and XRT1 (outp) above the rows, their vdd ends facing, the
    substrate tie below the main row's resistor. Planes: metal2 = the output
    lanes (outn west of the rows, outp east), the per-row emitter nets and
    the leg to each output; metal3 = vdd between the loads, the pip / pin
    lanes next to the output lanes (each tap's base leg joins its lane after
    leaving its block, so no metal2 output leg runs into it) and vss, a
    vertical east of every tail resistor with one leg at each resistor's B.
    Row by row it is predriver's plan: E of the near pair HBT onto the tail's
    C bridge, the tail's E down to its resistor.
    """
    klt_on_path(klt)
    pl = Plan("driver_ffe", subs["driver_ffe"], out)
    rows = [("XQM1", "XQTM", "XQM2", "XREM", "R0_B", "m"), ("XQP0b", "XQTP0", "XQP0a", "XREP0", "R1_B", "p0"),
            ("XQP1b", "XQTP1", "XQP1a", "XREP1", "R1_B", "p1"), ("XQP2b", "XQTP2", "XQP2a", "XREP2", "R1_B", "p2")]
    for qn, qt, qp, re, _, _ in rows:
        for q in (qn, qt, qp):
            pl.dev(q)
        pl.dev(re)
    pl.dev("XRT2", orient="mirror_x")
    pl.dev("XRT1")
    pl.ties(well=False)
    xc, pitch, gap = 107.4, 24.0, 6.0
    for k, (qn, qt, qp, re, _, _) in enumerate(rows):
        w = pl.reports[qn]["bbox_um"]["x1"]
        y = k * pitch
        x0 = xc - (3 * w + 2 * gap) / 2
        pl.place(qn, round(x0, 3), y)
        pl.place(qt, round(x0 + w + gap, 3), y)
        pl.place(qp, round(x0 + 2 * (w + gap), 3), y)
        h = pl.reports[re]["bbox_um"]["y1"]
        pl.place(re, round(pl.box(qt)[0] - 2.11, 3), round(y - 4.0 - h, 3))
    x_w, x_e = pl.box("XQM1")[0], pl.box("XQM2")[2]
    rt_y = round(pl.box("XQP2a")[3] + 12.0, 1)
    rt = pl.reports["XRT1"]["bbox_um"]["x1"]
    pl.place("XRT2", round(xc - 3.0 - rt, 3), rt_y)
    pl.place("XRT1", round(xc + 3.0, 3), rt_y)
    x_v = round(xc + 18.5, 3)
    lane_n, lane_pn, lane_pp, lane_p = (round(x_w - 3.0, 3), round(x_w - 1.5, 3),
                                        round(x_e + 1.5, 3), round(x_e + 3.0, 3))
    pl.origins["TIE_VSS"] = {"x": round(x_v - 0.75, 3), "y": round(pl.box("XREM")[1] - 8.0, 3)}
    b2, b1 = pl.pin("XRT2", "R2_B"), pl.pin("XRT1", "R2_B")
    nets, outn_legs, outp_legs, vss_legs = [], [], [], []
    vss_pins = [P("TIE_VSS", "TAP")]
    for qn, qt, qp, re, reb, tag in rows:
        et_lane = round(pl.box(qt)[0] - 0.9, 3)
        e_w = round(pl.box(qn)[2] + 2.4, 3)
        e_e = round(pl.box(qp)[0] - 2.4, 3)
        enx, cqw, cqx, epw, etw = (pl.pin(b, p) for b, p in (
            (qn, "E_X"), (qt, "C_W"), (qt, "C_X"), (qp, "E_W"), (qt, "E_W")))
        re_a, re_b = pl.pin(re, "R0_A"), pl.pin(re, reb)
        en, etn = ("em", "etm") if tag == "m" else (f"e{tag}", f"et{tag}")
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
        outn_legs.append({"a": P("XRT2", "R2_B"), "b": P(qn, "C_W"),
                          "waypoints_um": [[lane_n, b2[1]], [lane_n, cn[1]]]})
        outp_legs.append({"a": P("XRT1", "R2_B"), "b": P(qp, "C_X"),
                          "waypoints_um": [[lane_p, b1[1]], [lane_p, cp[1]]]})
        vss_pins.append(P(re, reb))
        vss_legs.append({"a": P("TIE_VSS", "TAP"), "b": P(re, reb), "waypoints_um": [[x_v, re_b[1]]]})
    nets += [
        {"net": "outn", "layer_role": "metal2", "pins": [P("XRT2", "R2_B")] + [P(r[0], "C_W") for r in rows],
         "legs": outn_legs},
        {"net": "outp", "layer_role": "metal2", "pins": [P("XRT1", "R2_B")] + [P(r[2], "C_X") for r in rows],
         "legs": outp_legs},
        {"net": "vss", "layer_role": "metal3", "pins": vss_pins, "legs": vss_legs},
        {"net": "vdd", "layer_role": "metal3", "pins": [P("XRT1", "R0_A"), P("XRT2", "R0_A")],
         "legs": [{"a": P("XRT1", "R0_A"), "b": P("XRT2", "R0_A")}]}]
    # the taps' base nets: one metal3 lane each, joined from every tap's own base port
    for net, port, lane, side in (("pin", "B_W", lane_pn, 0), ("pip", "B_X", lane_pp, 2)):
        blocks = [r[side] for r in rows[1:]]
        ys = [pl.pin(b, port)[1] for b in blocks]
        legs = [{"a": P(b, port), "b": P(blocks[0], port),
                 "waypoints_um": [[lane, ys[i], "metal3"], [lane, ys[0], "metal2"]]} for i, b in enumerate(blocks) if i]
        nets.append({"net": net, "layer_role": "metal2", "pins": [P(b, port) for b in blocks], "legs": legs})
    nets += [{"net": "inp", "layer_role": "metal2", "pins": [P("XQM1", "B_W")], "legs": []},
             {"net": "inn", "layer_role": "metal2", "pins": [P("XQM2", "B_X")], "legs": []},
             {"net": "vbn", "layer_role": "metal2", "pins": [P("XQTM", "B_W")], "legs": []}]
    nets += [{"net": f"vbp{k}", "layer_role": "metal2", "pins": [P(f"XQTP{k}", "B_W")], "legs": []}
             for k in range(3)]
    pins = [{"net": "inp", "block": "XQM1", "port": "B_W"}, {"net": "inn", "block": "XQM2", "port": "B_X"},
            {"net": "pip", "block": "XQP0a", "port": "B_X"}, {"net": "pin", "block": "XQP0b", "port": "B_W"},
            {"net": "vbn", "block": "XQTM", "port": "B_W"}, {"net": "outp", "block": "XQM2", "port": "C_X"},
            {"net": "outn", "block": "XQM1", "port": "C_W"}, {"net": "vdd", "block": "XRT1", "port": "R0_A"},
            {"net": "vss", "block": "TIE_VSS", "port": "TAP"}]
    pins += [{"net": f"vbp{k}", "block": f"XQTP{k}", "port": "B_W"} for k in range(3)]
    res = pl.compose(nets, pins, expect_ties=(1, 0), expect_wells=0)
    return routed_cell_summary("driver_ffe", len(pl.spec["devs"]), nets, pins, res)


MUX_PITCH = 32.0       # um between the two halves of mux2to1_cml (b below a)


def build_mux_routed(subs, out, klt):
    """Compose mux2to1_cml from the explicit plan (issue #127).

    Two self-contained halves, `a` (ck, da) and `b` (ckn, db) -- the same plan,
    b MUX_PITCH below a -- joined by the shared nets outn, outp, vdd and vss.
    One half, left to right: the coupling capacitor XCc (mirrored, its bottom
    plate east), the inverter XMN1 / XMP1 (pfet mirrored above the nfet, gates
    joined, drains on a lane), the inverter XMN2 / XMP2, the NWell strip with
    its tie, then the HBT row XQ1 (outn) | XMT (the tail nfet) | XQ2 (outp)
    with the tail resistor XRs (mirror_y: its vss end low) east of it; the
    feedback resistor XRf runs above the pfets, its mid end onto the inverter
    drain lane and its nc end back to the capacitor on a Metal3 run over it.
    Planes: metal2 = the vertical lanes (mid, sq, ea, outn, outp, vss between
    halves); metal3 = the long runs (vdd trunk and its lane between halves,
    vss trunk, sa, nc). One NWell per half (two ties: TIE_VDD, TIE_VDD_B).
    """
    klt_on_path(klt)
    pl = Plan("mux2to1_cml", subs["mux2to1_cml"], out)
    for s in "ab":
        pl.dev(f"XCc{s}", orient="mirror_x")
        pl.dev(f"XRf{s}")
        for n in ("XMP1", "XMN1", "XMP2", "XMN2", "XMT"):
            pl.dev(f"{n}{s}", orient="mirror_y" if n.startswith("XMP") else None)
        pl.dev(f"XQ{s}1")
        pl.dev(f"XQ{s}2")
        pl.dev(f"XRs{s}", orient="mirror_y")
    for n in ("XRLn", "XRLp", "XRSm"):
        pl.dev(n, orient="mirror_x")
    pl.ties(well=True)
    pl.well_tie("TIE_VDD_B")
    rep = pl.reports
    n1h, n2h = rep["XMN1a"]["bbox_um"]["y1"], rep["XMN2a"]["bbox_um"]["y1"]
    y_pf = round(n2h + 1.2 + rep["XMP1a"]["bbox_um"]["y1"], 3)       # a mirrored pfet's origin y
    pfet_top = round(y_pf + 0.15, 3)
    nw_y0 = round(n2h + 0.3, 2)
    y_v = round(pfet_top + 1.0, 3)                                    # metal3: the vdd trunk
    y_r = round(y_v + 3.2, 3)                                         # the feedback resistor row
    y_n = round(y_r + 2.5, 3)                                         # metal3: the nc run over it
    x_cap, x_n1, x_n2, x_hbt = 0.0, 12.0, 18.5, 32.0
    gap_h = 6.0
    ctx = {}
    nets, pins = [], []
    vss_pins_a = []
    for k, s in enumerate("ab"):
        dy = -k * MUX_PITCH
        o = pl.origins
        # --- placement -----------------------------------------------------
        pl.place(f"XCc{s}", x_cap, dy)
        o[f"XMN1{s}"] = {"x": x_n1, "y": dy}
        o[f"XMP1{s}"] = {"x": x_n1, "y": round(dy + y_pf, 3)}
        o[f"XMN2{s}"] = {"x": x_n2, "y": dy}
        o[f"XMP2{s}"] = {"x": round(x_n2 - 0.67, 3), "y": round(dy + y_pf, 3)}
        pl.place(f"XQ{s}1", x_hbt, dy)
        q1 = pl.box(f"XQ{s}1")
        pl.place(f"XMT{s}", round(q1[2] + gap_h, 3), dy)
        mt = pl.box(f"XMT{s}")
        pl.place(f"XQ{s}2", round(mt[2] + gap_h, 3), dy)
        q2 = pl.box(f"XQ{s}2")
        pl.place(f"XRs{s}", round(q2[2] + 6.5, 3), round(dy - 6.5, 3))
        rs = pl.box(f"XRs{s}")
        pl.place(f"XRf{s}", 15.2, round(dy + y_r, 3))
        tie = "TIE_VDD" if s == "a" else "TIE_VDD_B"
        o[tie] = {"x": 23.3, "y": round(dy + nw_y0 - 0.8, 2)}
        if s == "a":
            o["TIE_VSS"] = {"x": -3.25, "y": -7.5}
        ctx[s] = dict(dy=dy, q1=q1, mt=mt, q2=q2, rs=rs, tie=tie)
    # the load group below half b: XRLn (outn, B end west) and XRLp (outp, B end west) side by side
    # with the outp lane between them, XRSm (vdd -> vlm) east of both
    y_l = round(-MUX_PITCH - 40.0, 3)
    lane_n = round(x_hbt - 2.0, 3)
    lane_p = round(ctx["a"]["q2"][2] + 1.5, 3)
    pl.place("XRLn", round(lane_n + 1.5, 3), y_l)
    pl.place("XRLp", round(lane_p + 2.0, 3), y_l)
    pl.place("XRSm", round(pl.box("XRLp")[2] + 4.0, 3), y_l)
    x_e = round(pl.box("XRSm")[2] + 4.0, 3)            # metal3: the vdd lane between halves and loads
    tapv = pl.pin("TIE_VSS", "TAP")
    nwell_boxes = []
    outn_legs, outp_legs, vdd_legs, vss_legs = [], [], [], []
    vdd_pins, vss_pins = [], [["TIE_VSS", "TAP"]]
    for s in "ab":
        c = ctx[s]
        dy, q1, mt, q2, rs, tie = c["dy"], c["q1"], c["mt"], c["q2"], c["rs"], c["tie"]
        p = lambda b, port: pl.pin(b, port)
        cc, rf = f"XCc{s}", f"XRf{s}"
        mp1, mn1, mp2, mn2 = (f"{n}{s}" for n in ("XMP1", "XMN1", "XMP2", "XMN2"))
        t, r_s, qa, qb = f"XMT{s}", f"XRs{s}", f"XQ{s}1", f"XQ{s}2"
        yv, yr, yn = round(dy + y_v, 3), round(dy + y_r, 3), round(dy + y_n, 3)
        nwell_boxes.append([round(pl.origins[mp1]["x"] - 0.15 - 0.3, 2), round(dy + nw_y0, 2),
                            round(pl.origins[tie]["x"] + 1.5 + 0.3, 2), round(dy + pfet_top - 0.2, 2)])
        # --- nc{s}: cap bottom plate, the inverter-1 gates, the feedback resistor's B end
        g_n, g_p = p(mn1, "U0_G"), p(mp1, "U0_G")
        bot = p(cc, "C0_BOT")
        x_n = 10.0
        rfb = p(rf, "R0_B")
        x_be = round(rfb[0] + 1.5, 3)
        nets.append({"net": f"nc{s}", "layer_role": "metal2",
                     "pins": [P(cc, "C0_BOT"), P(rf, "R0_B"), P(mp1, "U0_G"), P(mn1, "U0_G")],
                     "legs": [{"a": P(mn1, "U0_G"), "b": P(mp1, "U0_G")},
                              {"a": P(cc, "C0_BOT"), "b": P(mn1, "U0_G"), "waypoints_um": [[g_n[0], bot[1]]]},
                              {"a": P(rf, "R0_B"), "b": P(cc, "C0_BOT"), "layer_role": "metal3",
                               "waypoints_um": [[x_be, rfb[1]], [x_be, yn], [x_n, yn], [x_n, bot[1]]]}]})
        # --- mid{s}: inverter-1 drains, inverter-2 gates, the feedback resistor's A end
        d1n, d1p, g2n = p(mn1, "U0_D"), p(mp1, "U0_D"), p(mn2, "U0_G")
        x_l1 = round(d1n[0] + 0.75, 3)
        y_g = round(dy + n2h + 0.64, 3)
        rfa = p(rf, "R0_A")
        nets.append({"net": f"mid{s}", "layer_role": "metal2",
                     "pins": [P(mn1, "U0_D"), P(mp1, "U0_D"), P(mn2, "U0_G"), P(mp2, "U0_G"), P(rf, "R0_A")],
                     "legs": [{"a": P(mn1, "U0_D"), "b": P(mp1, "U0_D"), "waypoints_um": [[x_l1, d1n[1]], [x_l1, d1p[1]]]},
                              {"a": P(mn2, "U0_G"), "b": P(mp2, "U0_G")},
                              {"a": P(mn2, "U0_G"), "b": P(mn1, "U0_D"),
                               "waypoints_um": [[g2n[0], y_g], [x_l1, y_g], [x_l1, d1n[1]]]},
                              {"a": P(rf, "R0_A"), "b": P(mp1, "U0_D"),
                               "waypoints_um": [[x_l1, rfa[1]], [x_l1, d1p[1]]]}]})
        # --- sq{s}: inverter-2 drains to the tail gate
        d2n, d2p, gt = p(mn2, "U0_D"), p(mp2, "U0_D"), p(t, "U0_G")
        x_l2 = round(d2p[0] + 0.9, 3)
        y_s = round(dy + 9.5, 3)
        nets.append({"net": f"sq{s}", "layer_role": "metal2",
                     "pins": [P(mn2, "U0_D"), P(mp2, "U0_D"), P(t, "U0_G")],
                     "legs": [{"a": P(mn2, "U0_D"), "b": P(mp2, "U0_D"), "waypoints_um": [[x_l2, d2n[1]], [x_l2, d2p[1]]]},
                              {"a": P(t, "U0_G"), "b": P(mn2, "U0_D"),
                               "waypoints_um": [[gt[0], y_s, "metal3"], [x_l2, y_s, "metal2"], [x_l2, d2n[1]]]}]})
        # --- e{s}: the pair's emitters and the tail drain
        e1, e2, dt = p(qa, "E_X"), p(qb, "E_W"), p(t, "U0_D")
        lane_w, lane_e = round(q1[2] + 2.4, 3), round(mt[2] + 1.5, 3)
        nets.append({"net": f"e{s}", "layer_role": "metal2",
                     "pins": [P(qa, "E_X"), P(t, "U0_D"), P(qb, "E_W")],
                     "legs": [{"a": P(qa, "E_X"), "b": P(t, "U0_D"), "waypoints_um": [[lane_w, e1[1]], [lane_w, dt[1]]]},
                              {"a": P(qb, "E_W"), "b": P(t, "U0_D"), "waypoints_um": [[lane_e, e2[1]], [lane_e, dt[1]]]}]})
        # --- s{s}: the tail source to the tail resistor's A end (metal3, over the outp lane)
        st, ra = p(t, "U0_S"), p(r_s, "R0_A")
        y_sa = round(dy - 1.2, 3)
        x_ra = round(rs[0] - 1.5, 3)
        nets.append({"net": f"s{s}", "layer_role": "metal3", "pins": [P(t, "U0_S"), P(r_s, "R0_A")],
                     "legs": [{"a": P(t, "U0_S"), "b": P(r_s, "R0_A"),
                               "waypoints_um": [[round(mt[0] - 1.0, 3), st[1]], [round(mt[0] - 1.0, 3), y_sa],
                                                [x_ra, y_sa], [x_ra, ra[1]]]}]})
        # --- shared nets: collect this half's legs
        qc = [p(qa, "C_W"), p(qb, "C_X")]
        outn_legs.append((qa, "C_W", round(q1[0] - 2.0, 3)))
        outp_legs.append((qb, "C_X", round(q2[2] + 1.5, 3)))
        tp = p(tie, "TAP")
        s1, s2 = p(mp1, "U0_S"), p(mp2, "U0_S")
        vdd_pins += [P(mp1, "U0_S"), P(mp2, "U0_S"), P(tie, "TAP")]
        vdd_legs += [{"a": P(tie, "TAP"), "b": P(mp1, "U0_S"), "layer_role": "metal2",
                      "waypoints_um": [[tp[0], yv, "metal3"], [s1[0], yv]]},
                     {"a": P(mp2, "U0_S"), "b": P(mp1, "U0_S"), "waypoints_um": [[s2[0], yv], [s1[0], yv]]}]
        if s == "b":
            ta = p("TIE_VDD", "TAP")
            vdd_legs.append({"a": P("TIE_VDD_B", "TAP"), "b": P("TIE_VDD", "TAP"), "layer_role": "metal2",
                             "waypoints_um": [[tp[0], yv, "metal3"], [x_e, yv], [x_e, round(y_v, 3)],
                                              [ta[0], round(y_v, 3), "metal2"]]})
        # vss: each source drops to the metal3 trunk, which runs to the vertical at the tie
        y_t = round(dy - 2.5, 3)
        rsb = p(r_s, "R1_B")
        for b in (mn1, mn2):
            sp = p(b, "U0_S")
            vss_pins.append(P(b, "U0_S"))
            vss_legs.append({"a": P(b, "U0_S"), "b": P("TIE_VSS", "TAP"), "layer_role": "metal3",
                             "waypoints_um": [[sp[0], y_t], [tapv[0], y_t, "metal3"]]})
        vss_pins.append(P(r_s, "R1_B"))
        vss_legs.append({"a": P(r_s, "R1_B"), "b": P("TIE_VSS", "TAP"), "layer_role": "metal3",
                         "waypoints_um": [[tapv[0], rsb[1]]]})
    # the loads: outn / outp enter their lanes at the B ends, vlm joins the A ends, XRSm feeds it from vdd
    outn_legs.append(("XRLn", "R2_B", lane_n))
    outp_legs.append(("XRLp", "R2_B", lane_p))
    la, lb, lm = pl.pin("XRLn", "R0_A"), pl.pin("XRLp", "R0_A"), pl.pin("XRSm", "R0_B")
    y_vl = round(y_l - 2.5, 3)
    x_vn, x_vp = round(la[0] + 2.5, 3), round(lb[0] + 2.5, 3)
    nets.append({"net": "vlm", "layer_role": "metal3", "pins": [P("XRLn", "R0_A"), P("XRLp", "R0_A"), P("XRSm", "R0_B")],
                 "legs": [{"a": P("XRLn", "R0_A"), "b": P("XRLp", "R0_A"),
                           "waypoints_um": [[x_vn, la[1]], [x_vn, y_vl], [x_vp, y_vl], [x_vp, lb[1]]]},
                          {"a": P("XRSm", "R0_B"), "b": P("XRLp", "R0_A")}]})
    sa_ = pl.pin("XRSm", "R0_A")
    tap_a = pl.pin("TIE_VDD", "TAP")
    vdd_pins.append(P("XRSm", "R0_A"))
    vdd_legs.append({"a": P("XRSm", "R0_A"), "b": P("TIE_VDD", "TAP"), "layer_role": "metal3",
                     "waypoints_um": [[x_e, sa_[1]], [x_e, y_v], [tap_a[0], y_v, "metal2"]]})
    # outn / outp: one metal2 lane each past both halves and down to the loads
    for net, legs, ref in (("outn", outn_legs, "C_W"), ("outp", outp_legs, "C_X")):
        (b0, port0, lane) = legs[0]
        lanes = []
        for (b, port, ln) in legs[1:]:
            lanes.append({"a": P(b, port), "b": P(b0, port0),
                          "waypoints_um": [[ln, pl.pin(b, port)[1]], [ln, pl.pin(b0, port0)[1]]]})
        nets.append({"net": net, "layer_role": "metal2", "pins": [P(b, pt) for b, pt, _ in legs], "legs": lanes})
    nets.append({"net": "vdd", "layer_role": "metal3", "pins": vdd_pins, "legs": vdd_legs})
    nets.append({"net": "vss", "layer_role": "metal3", "pins": vss_pins, "legs": vss_legs})
    # single-terminal nets: the cell's input ports
    singles = [("ckp", "XCca", "C0_TOP"), ("ckn", "XCcb", "C0_TOP"), ("dap", "XQa1", "B_W"), ("dan", "XQa2", "B_X"),
               ("dbp", "XQb1", "B_W"), ("dbn", "XQb2", "B_X")]
    for net, b, port in singles:
        nets.append({"net": net, "layer_role": "metal2", "pins": [P(b, port)], "legs": []})
    pins = [{"net": net, "block": b, "port": port} for net, b, port in singles]
    pins += [{"net": "outn", "block": "XQa1", "port": "C_W"}, {"net": "outp", "block": "XQa2", "port": "C_X"},
             {"net": "vdd", "block": "TIE_VDD", "port": "TAP"}, {"net": "vss", "block": "TIE_VSS", "port": "TAP"}]
    res = pl.compose(nets, pins, nwell_boxes=nwell_boxes, expect_ties=(1, 2), expect_wells=2)
    return routed_cell_summary("mux2to1_cml", len(pl.spec["devs"]), nets, pins, res)


def main():
    net, out = sys.argv[1], sys.argv[2]
    klt = sys.argv[sys.argv.index("--klt") + 1] if "--klt" in sys.argv else "klt"
    subs = parse(net); os.makedirs(out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="txcore-")
    summary = {}
    routed = {"tx_lvl_cml2cmos": build_tx_lvl_routed, "ffe_en": build_ffe_en_routed,
              "bias": build_bias_routed, "predriver": build_predriver_routed,
              "driver_ffe": build_driver_ffe_routed, "mux2to1_cml": build_mux_routed}
    for cell in CELLS:
        if cell in routed:
            # issues #199 / #127: these cells compose from an explicit per-net
            # route plan; the rest keep the shelf-pack + boundary-pin path.
            summary[cell] = routed[cell](subs, out, klt)
            continue
        s, ly = subs[cell], db.Layout(); ly.dbu = 0.001
        top = ly.create_cell(cell)
        x = y = rowh = 0.0; placed = []
        for d in s["devs"]:
            gen, p = gen_params(d)
            g = os.path.join(tmp, f"{cell}_{d['name']}.gds")
            r = subprocess.run([klt, "gen", gen, "--params", json.dumps(p), "--cell-name", f"{cell}_{d['name']}",
                                "-o", g, "--format", "json"], capture_output=True, text=True)
            if r.returncode:
                raise SystemExit(f"klt gen failed for {cell}/{d['name']}: {r.stderr or r.stdout}")
            bb = json.loads(r.stdout)["bbox_um"]
            w, h = bb["x1"] - bb["x0"], bb["y1"] - bb["y0"]
            if x and x + w > ROW_W:
                x, y, rowh = 0.0, y + rowh + GAP, 0.0
            sub = db.Layout(); sub.read(g)
            sc = ly.create_cell(f"{cell}_{d['name']}"); sc.copy_tree(sub.top_cell())
            top.insert(db.CellInstArray(sc.cell_index(), db.Trans(round((x - bb["x0"]) * 1000), round((y - bb["y0"]) * 1000))))
            placed.append({"device": d["name"], "model": d["model"], "generator": gen, "params": p,
                           "origin_um": [round(x, 3), round(y, 3)], "size_um": [round(w, 3), round(h, 3)]})
            x += w + GAP; rowh = max(rowh, h)
        bbox = top.bbox(); l2 = [ly.layer(*M2), ly.layer(*M2_PIN), ly.layer(*M2_LBL)]
        W, H = bbox.width(), bbox.height(); n = len(s["ports"]); pitch = max(1000, W // max(n, 1))
        pins = []
        for i, port in enumerate(s["ports"]):   # pins along the bottom boundary edge
            px = bbox.left + i * pitch; py = bbox.bottom - round(PIN * 1000)
            r = db.Box(px, py, px + round(PIN * 1000), py + round(PIN * 1000))
            top.shapes(l2[0]).insert(r); top.shapes(l2[1]).insert(r)
            top.shapes(l2[2]).insert(db.Text(port, r.center().x, r.center().y))
            pins.append({"port": port, "layer": "Metal2 10/0 pin 10/2 label 10/25", "x_um": r.center().x / 1000, "y_um": r.center().y / 1000})
        ly.write(os.path.join(out, f"{cell}.gds"))
        summary[cell] = {"devices": placed, "pins": pins, "bbox_um": [bbox.left / 1000, bbox.bottom / 1000, bbox.right / 1000, bbox.top / 1000]}
    # Library stream holding all six cells: the single input for `klt signoff --attest 2`
    # (klt 0.9.0 attests only the last of several --input streams).
    lib, opt = db.Layout(), db.LoadLayoutOptions()
    opt.cell_conflict_resolution = db.LoadLayoutOptions.CellConflictResolution.RenameCell
    for cell in CELLS:
        lib.read(os.path.join(out, f"{cell}.gds"), opt)
    lib.write(os.path.join(out, "tx_core_lib.gds"))
    # records must not leak host paths: shared rewrite to ./, $PDK_ROOT and <repo>
    scrub_host_paths(out)
    json.dump(summary, open(os.path.join(out, "plan.json"), "w"), indent=2, sort_keys=True)


if __name__ == "__main__":
    main()
