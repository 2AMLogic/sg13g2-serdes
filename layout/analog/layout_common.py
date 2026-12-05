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
# ---------------------------------------------------------------------------
DBU = 1000                                    # dbu per um (klt sg13g2 deck)
L_ACTIV, L_CONT = (1, 0), (6, 0)
L_PSD, L_NSD, L_NWELL = (14, 0), (7, 0), (31, 0)
L_M1, L_M1_LBL = (8, 0), (8, 25)
# Curated-deck rule floors (klayout_tools.decks.sg13g2.DECK at klt 0.9.0),
# in um. The tie geometry is sized from these so `klt drc` sees legal shapes
# by construction rather than by luck.
R_CONT = 0.16              # cont.width.1: fixed square
R_CONT_S = 0.18
R_ACTIV_ENC_CONT = 0.07
R_NWELL_ENC_NACT = 0.24    # nwell.enclosing.nactiv.1 (well tie)


def _g(v):
    """um float snapped to the 10 nm manufacturing grid."""
    return round(round(v * DBU / 10.0) * 10) / DBU


def _d(v):
    """um -> on-grid dbu int."""
    return int(round(_g(v) * DBU))


def draw_tie_strap(ly, cell, kind, x0, y0, w, h, net, port_name):
    """Draw one body-tie strap into `cell` (a klayout.db layout, um coords).

    kind "sub": Activ + pSD + Cont + Metal1 -- a substrate tie; the caller
    must keep it outside every NWell (asserted later on the composed layout).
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
    cell.shapes(lay["psd" if kind == "sub" else "nsd"]).insert(act)
    if kind == "well":
        m = _g(R_NWELL_ENC_NACT + 0.01)
        cell.shapes(lay["nw"]).insert(act.enlarged(_d(m), _d(m)))
    # Contact centres, one grid step inside the 0.07 um Activ enclosure floor
    # on both ends, so the 10 nm snap can never shave the enclosure below it
    # (activ.enclosing.cont.1; the first scratch build stuck out 10 nm).
    m = R_ACTIV_ENC_CONT + 0.01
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


def default_tie_blocks(work, cell):
    """The two body-tie straps every routed cell carries, as gen-compose blocks.

    Writes tie_vdd.gds (well tie, 1.5 x 3.0 um, net vdd) and tie_vss.gds
    (substrate tie, 1.5 x 2.5 um, net vss) under `work`. -> (blocks, order):
    the two `blocks[].cell` entries and their ids, for the caller to extend
    its device blocks and placement order with.
    """
    vdd_gds, vss_gds = os.path.join(work, "tie_vdd.gds"), os.path.join(work, "tie_vss.gds")
    tie_vdd_port = write_tie_block(vdd_gds, f"{cell}_tie_vdd", "well", 1.5, 3.0, "vdd")
    tie_vss_port = write_tie_block(vss_gds, f"{cell}_tie_vss", "sub", 1.5, 2.5, "vss")
    blocks = [{"id": "TIE_VDD", "cell": {"gds_path": vdd_gds, "cell_name": f"{cell}_tie_vdd",
                                         "ports": [tie_vdd_port]}},
              {"id": "TIE_VSS", "cell": {"gds_path": vss_gds, "cell_name": f"{cell}_tie_vss",
                                         "ports": [tie_vss_port]}}]
    return blocks, ["TIE_VDD", "TIE_VSS"]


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


def assert_ties(ly, cell):
    """Assert the two tie invariants the whole body-tie scheme rests on.

    1. The substrate tie (pSD-marked Activ) lies outside every NWell: pSD
       inside a well is a pfet S/D diffusion, not a substrate tie, and it
       would short the rail it names into the well.
    2. The well tie (nSD-marked Activ) lies inside an NWell: nSD outside a
       well is an nfet S/D diffusion, not a well tie.
    Returns (n_sub_ties, n_well_ties) found, so a tie silently missing from
    the composed layout fails loudly too (0, 0 is always wrong here).
    """
    act, nw = _region(ly, cell, L_ACTIV), _region(ly, cell, L_NWELL)
    psd, nsd = _region(ly, cell, L_PSD), _region(ly, cell, L_NSD)
    sub, well = (psd & act) - nw, (nsd & act) & nw
    stray_sub, stray_well = (psd & act) & nw, (nsd & act) - nw
    if not stray_sub.is_empty():
        raise AssertionError(f"substrate tie overlaps NWell ({stray_sub.area()} dbu^2)")
    if not stray_well.is_empty():
        raise AssertionError(f"well tie outside every NWell ({stray_well.area()} dbu^2)")
    return sub.count(), well.count()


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
    """Composed-frame (x, y, width, direction) of a placed block's port (um).

    orientation is the block's gen-compose `orientation` (default "none"): the
    port's own position is flipped about the block's origin first."""
    rep, o = reports[block], origins[block]
    flip, turn = _ORIENT[orientation]
    for p in rep["ports"]:
        if p["name"] == port:
            x, y = flip(p["x_um"], p["y_um"])
            return {"x": round(o["x"] + x, 3), "y": round(o["y"] + y, 3),
                    "width": p.get("width_um", 0.2),
                    "dir": turn.get(p.get("direction_deg", 90))}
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


def um(v):
    """SPICE length -> micrometres. Suffix u (micro), n (nano), m (milli), or a
    bare number in metres (exponent form allowed). Anything else raises."""
    m = _UM.fullmatch(v)
    if not m:
        raise ValueError(f"unsupported SPICE length {v!r}")
    return float(m.group(1)) * _UM_SCALE[m.group(2)]


def parse_subckts(path):
    """-> {subckt: {"ports": [net, ...], "devs": [[token, ...], ...]}}.
    Comment (`*`) and continuation (`+`) lines are skipped; every other line
    inside a subckt is one device token list."""
    cells, cur = {}, None
    for line in open(path):
        t = line.split()
        if not t or t[0].startswith(("*", "+")):
            continue
        d = t[0].lower()
        if d == ".subckt":
            cur = {"ports": t[2:], "devs": []}
            cells[t[1]] = cur
        elif d == ".ends":
            cur = None
        elif cur is not None:
            cur["devs"].append(t)
    return cells


def run_klt(args, **kw):
    """Run a klt command, parse its JSON stdout. Exit 0 or 3 is OK, else exit."""
    r = subprocess.run(args, capture_output=True, text=True, **kw)
    if r.returncode not in (0, 3):
        sys.exit(f"{' '.join(args)} failed ({r.returncode}):\n{r.stderr}{r.stdout}")
    return json.loads(r.stdout)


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
# ---------------------------------------------------------------------------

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


def compose_routed_cell(out, cell, pdk, blocks, order, origins, nets, pins,
                        nwell_merge_boxes, default_route=None,
                        expect_ties=(1, 1), expect_wells=1):
    """Compose one cell from an explicit plan; return (request, response).

    blocks: [{id, generator_report | cell}] -- device blocks are `klt gen`
        reports; tie straps are `blocks[].cell` entries (write_tie_block).
    nets: [{net, layer_role, pins: [{block, port}], legs:
        [{a: [block, port], b: [block, port], waypoints_um: [[x, y], ...]}]}]
        -- every leg becomes one named gen-compose leg (from_pin/to_pin) with
        the given waypoints; legs are seeded before the automatic search.
    nwell_merge_boxes: [[x0, y0, x1, y1], ...] um boxes drawn into NWell after
        composition to merge the pfet wells and the well-tie strap into one
        region (a disjoint well would float its pfet bodies).
    expect_ties: (substrate ties, well ties) the cell must contain;
    expect_wells: merged NWell polygon count the cell must contain (one well).
    After gen-compose the NWell merge is applied and the tie / merged-well
    invariants are enforced -- a count other than the expected one raises
    BEFORE the composed GDS is rewritten, so a layout with a dropped tie or a
    split well is never published; the GDS is then rewritten in place.
    """
    import klayout.db as kdb
    work = os.path.join(out, cell)
    os.makedirs(work, exist_ok=True)
    conn = []
    for n in nets:
        e = {"net": n["net"],
             "pins": [{"block": b, "port": p} for b, p in n["pins"]],
             "layer_role": n["layer_role"]}
        if n.get("legs"):
            e["legs"] = [{"from_pin": {"block": lg["a"][0], "port": lg["a"][1]},
                          "to_pin": {"block": lg["b"][0], "port": lg["b"][1]},
                          **({"layer_role": lg["layer_role"]} if lg.get("layer_role") else {}),
                          **({"waypoints_um": [[round(x, 3) for x in w] for w in lg["waypoints_um"]]}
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
    json.dump(res, open(os.path.join(work, "compose.response.json"), "w"), indent=1)
    assert_plan_followed(cell, nets, res)
    gds = os.path.join(out, f"{cell}.gds")
    ly = kdb.Layout()
    ly.dbu = 0.001
    ly.read(gds)
    top = ly.cell(cell)
    nwell_polys = overlay_nwell_merge(ly, top, nwell_merge_boxes)
    n_sub, n_well = assert_ties(ly, top)
    if (n_sub, n_well) != tuple(expect_ties):
        raise AssertionError(f"{cell}: body ties (substrate, well) = {(n_sub, n_well)}, "
                             f"expected {tuple(expect_ties)}")
    if nwell_polys != expect_wells:
        raise AssertionError(f"{cell}: merged NWell has {nwell_polys} polygon(s), "
                             f"expected {expect_wells} (a split well floats a pfet body)")
    ly.write(gds)
    res["body_ties"] = {"substrate_ties": n_sub, "well_ties": n_well,
                        "merged_nwell_polygons": nwell_polys}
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
            "nets_routed": [n["net"] for n in res.get("nets", []) if n.get("routed")],
            "nets_unrouted": [{"net": n["net"], "status": n.get("status")}
                              for n in res.get("nets", []) if not n.get("routed")],
            "legs": route_plan_summary(res),
            "body_ties": res.get("body_ties"),
            "pins_labelled": [p["net"] for p in pins],
            "ports_without_pin": []}


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3) or not os.path.isdir(sys.argv[1]):
        sys.exit(f"usage: {sys.argv[0]} <record-dir> [pdk-root]")
    scrub_host_paths(sys.argv[1], sys.argv[2] if len(sys.argv) == 3 else None)
