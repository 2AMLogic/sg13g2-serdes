#!/usr/bin/env python3
"""npn13G2 terminal-landing probe (issue #127): can `klt gen-compose` draw a
planned leg onto a `klt gen bjt_array` (npn13G2) terminal at the pinned klt?

Usage: probe_hbt_landing.py OUTDIR MODE      (source scripts/env.sh first)
       probe_hbt_landing.py --summary RECDIR
MODE plain: every leg starts at the block's own Metal1 port (Q1_C, Q1_E, Q1_B).
MODE stubs: the generator extends the C and B pads east with Metal1 (ports
     C_X / B_X at the far end) and declares E_M2 on the emitter's own Metal2
     bar, so no leg lands beside that bar and none drops a via into the
     foundry cell's via array.

One block, three nets, one planned leg each (C, E and B to three resistors,
all on metal2, fanned out east without mutual crossings: C, the north
terminal, turns north at its TURN x; B, the south one, turns south there; E,
the middle one, runs straight past them before it turns). Writes the block
GDS, the compose request and response, the composed probe.gds and
drc.request.json into OUTDIR; regen.sh runs `klt drc` on it and --summary
digests the whole record. Claims nothing beyond what those reports say.
"""
import json, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from layout_common import run_klt, scrub_host_paths

PDK = "ihp-sg13g2"
M1, M2, V1 = (8, 0), (10, 0), (19, 0)
PORTS = {"C": "Q1_C", "E": "Q1_E", "B": "Q1_B"}
TARGET_Y = {"C": 12.5, "E": 8.5, "B": -4.0}
TURN_X = {"plain": {"C": 6.0, "E": 8.0, "B": 6.0}, "stubs": {"C": 8.0, "E": 12.0, "B": 8.0}}
STUBS = {"C": (4.0, 4.26, 6.3, 4.66), "B": (4.0, 2.0, 6.3, 2.38)}
STUB_PORTS = {"C": ("C_X", 6.0, 4.46, M1, 0.16), "B": ("B_X", 6.0, 2.19, M1, 0.16),
              "E": ("E_M2", 3.35, 3.325, M2, 1.0)}
RES_X = 40.0


def block_geometry(gds):
    """The npn13G2 block's own terminal geometry (um), read back from its GDS."""
    import klayout.db as kdb
    ly = kdb.Layout(); ly.read(gds); tc = ly.top_cell()
    out = {}
    for name, layer in (("Metal1", M1), ("Metal2", M2), ("Via1", V1)):
        reg = kdb.Region(kdb.RecursiveShapeIterator(ly, tc, ly.layer(*layer))).merged()
        out[name] = {"count": reg.count(), "boxes_um": [
            [round(v / 1000, 3) for v in (p.bbox().left, p.bbox().bottom, p.bbox().right, p.bbox().top)]
            for p in reg.each()]}
    return out


def run(out, mode):
    os.makedirs(out, exist_ok=True)
    gds = os.path.join(out, "q.gds")
    q = run_klt(["klt", "gen", "bjt_array", "--pdk", PDK, "--params", json.dumps(
        {"flavor": "npn13G2", "rows": 1, "cols": 1, "topology": "array", "dummy": 0,
         "add_collector_ring": False}), "--cell-name", "probe_Q", "-o", gds, "--format", "json"])
    geometry = block_geometry(gds)
    q["gds_path"] = gds
    if mode == "stubs":
        import klayout.db as kdb
        ly = kdb.Layout(); ly.read(gds); m1 = ly.layer(*M1)
        for box in STUBS.values():
            ly.top_cell().shapes(m1).insert(kdb.Box(*[round(v * 1000) for v in box]))
        ly.write(gds)
        q["ports"] = [{"name": n, "x_um": x, "y_um": y, "width_um": w, "direction_deg": 90,
                       "layer": {"layer": l[0], "datatype": l[1]}}
                      for n, x, y, l, w in STUB_PORTS.values()]
        geometry["stubs_drawn_Metal1_um"] = list(STUBS.values())
    origin = {"x": -q["bbox_um"]["x0"], "y": -q["bbox_um"]["y0"]}
    blocks = [{"id": "Q", "generator_report": q}]
    origins = {"Q": origin}
    conn = []
    for t in ("C", "E", "B"):
        rid = f"R{t}"
        rg = os.path.join(out, f"{rid}.gds")
        r = run_klt(["klt", "gen", "res_array", "--pdk", PDK, "--params", json.dumps(
            {"num": 1, "dummy": 0, "width_um": 2.0, "length_um": 5.0, "snap": True}),
            "--cell-name", f"probe_{rid}", "-o", rg, "--format", "json"])
        r["gds_path"] = rg
        blocks.append({"id": rid, "generator_report": r})
        pad = next(p for p in r["ports"] if p["name"] == "R0_A")
        origins[rid] = {"x": RES_X, "y": round(TARGET_Y[t] - pad["y_um"], 3)}
        name = STUB_PORTS[t][0] if mode == "stubs" else PORTS[t]
        y = round(next(p["y_um"] for p in q["ports"] if p["name"] == name) + origin["y"], 3)
        conn.append({"net": f"n_{t}", "layer_role": "metal2",
                     "pins": [{"block": "Q", "port": name}, {"block": rid, "port": "R0_A"}],
                     "legs": [{"from_pin": {"block": "Q", "port": name},
                               "to_pin": {"block": rid, "port": "R0_A"},
                               "waypoints_um": [[TURN_X[mode][t], y], [TURN_X[mode][t], TARGET_Y[t]],
                                                [round(RES_X + pad["x_um"] - 2.0, 2), TARGET_Y[t]]]}]})
    req = {"schema": "klt.gen_compose.request/1", "pdk": {"variant": PDK}, "blocks": blocks,
           "placement": {"strategy": "explicit", "order": [b["id"] for b in blocks],
                         "origins_um": origins},
           "connectivity": conn, "routing": {"layer_role": "metal2", "width_um": 0.2},
           "options": {"cell_name": "probe", "output": os.path.join(out, "probe.gds")}}
    rp = os.path.join(out, "compose.request.json")
    json.dump(req, open(rp, "w"), indent=1)
    res = run_klt(["klt", "gen-compose", rp, "--format", "json"])
    json.dump(res, open(os.path.join(out, "compose.response.json"), "w"), indent=1)
    json.dump({"schema": "klt.drc.request/1", "deck": "sg13g2", "engine": "curated",
               "file": "probe.gds", "top": "probe"}, open(os.path.join(out, "drc.request.json"), "w"), indent=1)
    json.dump(geometry, open(os.path.join(out, "block_geometry.json"), "w"), indent=1)
    scrub_host_paths(out)


def summary(rec):
    """Digest of one record: per mode the planned legs as the router drew or
    rejected them, the DRC verdict and the provenance of both reports."""
    out = {"probe": "npn13G2 terminal landing, one block Nx=1, legs C/E/B -> resistors on metal2",
           "modes": {}}
    for mode in ("plain", "stubs"):
        d = os.path.join(rec, mode)
        res = json.load(open(os.path.join(d, "compose.response.json")))
        drc = json.load(open(os.path.join(d, "drc.report.json")))
        rules = {}
        for v in drc.get("violations", []):
            key = f"{v.get('rule')} [{v.get('source_cell')}]"
            rules[key] = rules.get(key, 0) + 1
        legs = []
        for n in res.get("nets", []):
            for lg in n.get("legs", []):
                a, b = [(p["block"], p["port"]) for p in lg.get("pins", [])][:2]
                legs.append({"net": n.get("net"), "from": list(a), "to": list(b),
                             "routed": bool(lg.get("routed")),
                             "reason": (str(lg.get("reason"))[:400] if lg.get("reason") else None)})
        p = drc.get("provenance", {})
        out["modes"][mode] = {
            "legs": legs,
            "unrouted_nets": res.get("unrouted_nets"),
            "drc": {"status": drc.get("status"), "violation_count": drc.get("violation_count"),
                    "by_rule_and_source_cell": rules},
            "provenance": {k: p.get(k) for k in ("klt_version", "klt_git_commit", "klayout_version",
                                                 "klayout_version_mismatch")},
            "deck_content_hash": (p.get("deck") or {}).get("content_hash"),
            "layout_content_hash": (p.get("input") or {}).get("content_hash")}
    out["block_geometry_um"] = json.load(open(os.path.join(rec, "plain", "block_geometry.json")))
    json.dump(out, open(os.path.join(rec, "summary.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--summary":
        summary(os.path.abspath(sys.argv[2]))
    elif len(sys.argv) == 3 and sys.argv[2] in ("plain", "stubs"):
        run(os.path.abspath(sys.argv[1]), sys.argv[2])
    else:
        sys.exit(__doc__)
