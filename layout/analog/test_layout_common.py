#!/usr/bin/env python3
"""Validation tests for layout_common.scrub_host_paths (issue #289),
layout_common.assert_plan_followed (the explicit route-plan gate, issue #127),
assert_plan_is_netlist (the plan is the netlist), the placement gate
(assert_blocks_disjoint) and the drawn-metal connectivity gates
(assert_nets_connected, metal_components; issue #127).

    python3 -I layout/analog/test_layout_common.py

The RX, TX and pad generators all hand their output tree to that one rewrite,
so the rewrite tests run it on a throwaway output tree inside a scratch
checkout (layout_common.REPO is swapped for the scratch root): no committed
record is touched. The route-plan tests replay committed compose requests and
responses read-only and perturb them in memory only. The connectivity gates
read geometry through the few klayout.db calls metal_components makes, so they
run here over a stand-in of rectangles; the tests that need klayout.db itself
(the HBT bridges, the tie straps) run wherever it imports and say SKIP elsewhere.
"""
import ast
import json
import os
import pathlib
import runpy
import subprocess
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import layout_common as lc

try:
    import klayout.db as kdb
except ImportError:                                  # CI's harness runs on a bare python3
    kdb = None

HERE = pathlib.Path(__file__).resolve().parent
GENERATORS = ["rx/gen_rx_cells.py", "tx/gen_tx_core.py", "pads/gen_pad_cells.py"]
PR_GDS = "ihp-sg13g2/libs.ref/sg13g2_pr/gds/sg13g2_pr.gds"
NETLIST = "design/tx/netlists/tx_top.spice"
CACHE = ".cache/pdk/other-pdk/x.gds"             # a checkout path that no PDK_ROOT covers
RELEASE = ".cache/pdk/IHP-Open-PDK-0.3.0"        # where scripts/setup-env.sh puts the PDK
OUT_REL = "layout/analog/pads/records/2038-01-19-abc1234"
ENV = object()                                   # pdk_root=ENV: called without it, so $PDK_ROOT is read


def needs_klayout(fn):
    """Run `fn` only where klayout.db imports (the repo venv: source scripts/env.sh);
    say so otherwise instead of passing silently."""
    def run():
        if kdb is None:
            print(f"SKIP {fn.__name__}: klayout.db is not importable (source scripts/env.sh)")
            return
        fn()
    run.__name__, run.__doc__ = fn.__name__, fn.__doc__
    return run


def nested_text(gds, netlist, cache):
    """A JSON report in a format of the generators' own: indent 3, key order
    unsorted, no final newline."""
    return f'{{\n   "gds": "{gds}",\n   "netlist": "{netlist}",\n   "cache": "{cache}"\n}}'


def rewrite(tmp, pdk="checkout/" + RELEASE, out="checkout/" + OUT_REL, pdk_root="pdk", env=None):
    """Build the scratch tree, run the shared rewrite on it, check what every
    scenario must hold, and -> (compose request dict, nested report text).

    Scratch layout: <tmp>/checkout is the checkout and <tmp>/elsewhere a path
    no root covers; pdk and out locate the PDK the record cites and the output
    tree, relative to <tmp>. pdk_root is what the rewrite is told ("pdk": the
    cited PDK; "pdk/": the same with a trailing slash; ENV: called without it)
    and env the $PDK_ROOT exported for the call (None: unset; "pdk": the
    cited PDK).
    """
    scrub = lc.scrub_host_paths
    tmp, repo = pathlib.Path(tmp), pathlib.Path(tmp) / "checkout"
    pdk, out, elsewhere = tmp / pdk, tmp / out, tmp / "elsewhere/x.gds"
    cache = str(repo / CACHE)
    req_path = out / "pad_esd/compose.request.json"
    req_path.parent.mkdir(parents=True)
    with open(req_path, "w") as f:
        json.dump({"schema": "klt.gen_compose.request/1", "netlist": str(repo / NETLIST),
                   "blocks": [{"id": "Rsp", "generator_report": {"gds_path": str(out / "pad_esd/Rsp.gds")}},
                              {"id": "DHp", "cell": {"gds_path": str(pdk / PR_GDS), "cell_name": "diodevdd_2kv"}}],
                   "notes": [cache, str(elsewhere)],
                   "options": {"cell_name": "pad_esd", "output": str(out / "pad_esd.gds")}}, f, indent=1)
    nested_path = out / "pad_esd/deep/klt.report.json"
    nested_path.parent.mkdir(parents=True)
    nested_path.write_text(nested_text(pdk / PR_GDS, repo / NETLIST, cache))
    # records that must come back byte-identical: a binary and a text record
    # carrying the same host paths, and a JSON report with CRLF line endings
    # and no host path, so that only its formatting is at stake
    untouched = {out / "pad_esd.gds": b"\x00\x06\x00\x02" + str(out).encode() + b"\x00\x00",
                 out / "pad_esd/notes.txt": f"netlist {repo / NETLIST}\npdk {pdk / PR_GDS}\n".encode(),
                 out / "pad_esd/crlf.report.json": b'{\r\n   "gds": "libs.ref/x.gds"\r\n}'}
    for path, data in untouched.items():
        path.write_bytes(data)

    saved_env = os.environ.get("PDK_ROOT")
    if env is None:
        os.environ.pop("PDK_ROOT", None)
    else:
        os.environ["PDK_ROOT"] = "" if env == "" else str(pdk)
    saved_repo, lc.REPO = lc.REPO, str(repo)
    try:
        root = {ENV: None, "pdk": str(pdk), "pdk/": str(pdk) + "/"}.get(pdk_root, pdk_root)
        if root is None:
            scrub(str(out))
        else:
            scrub(str(out), root)
    finally:
        lc.REPO = saved_repo
        if saved_env is None:
            os.environ.pop("PDK_ROOT", None)
        else:
            os.environ["PDK_ROOT"] = saved_env

    for path, data in untouched.items():
        assert path.read_bytes() == data, f"{path.name} is not byte-identical"
    text = nested_path.read_text()
    assert text.startswith('{\n   "gds": "') and not text.endswith("\n"), f"nested JSON reformatted: {text!r}"
    return json.loads(req_path.read_text()), text


def assert_pad_convention(tmp, req, nested):
    """What a set PDK_ROOT yields, wherever the PDK lives and wherever the
    output tree sits: ./ for the output dir, $PDK_ROOT for the PDK, <repo>
    for the rest of the checkout, nothing for a path no root covers."""
    assert req["options"]["output"] == "./pad_esd.gds"
    assert req["blocks"][0]["generator_report"]["gds_path"] == "./pad_esd/Rsp.gds"
    assert req["blocks"][1]["cell"]["gds_path"] == "$PDK_ROOT/" + PR_GDS
    assert req["netlist"] == "<repo>/" + NETLIST
    assert req["notes"] == ["<repo>/" + CACHE, str(pathlib.Path(tmp) / "elsewhere/x.gds")]
    assert nested == nested_text("$PDK_ROOT/" + PR_GDS, "<repo>/" + NETLIST, "<repo>/" + CACHE)


def test_pdk_inside_the_checkout():
    """The worker layout (scripts/setup-env.sh): PDK_ROOT sits under the
    checkout, so it has to be rewritten before the checkout root."""
    with tempfile.TemporaryDirectory() as tmp:
        assert_pad_convention(tmp, *rewrite(tmp))


def test_external_pdk():
    with tempfile.TemporaryDirectory() as tmp:
        assert_pad_convention(tmp, *rewrite(tmp, pdk="ext-pdk"))


def test_output_dir_takes_precedence_over_pdk_root_and_checkout():
    """A path under all three roots (the output tree inside the PDK root)
    belongs to the output dir."""
    with tempfile.TemporaryDirectory() as tmp:
        assert_pad_convention(tmp, *rewrite(tmp, out="checkout/" + RELEASE + "/out"))


def test_unset_pdk_root():
    """No $PDK_ROOT exported: only the output dir and the checkout are rewritten."""
    with tempfile.TemporaryDirectory() as tmp:
        ext = pathlib.Path(tmp) / "ext-pdk"
        req, nested = rewrite(tmp, pdk="ext-pdk", pdk_root=ENV, env=None)
        assert req["options"]["output"] == "./pad_esd.gds"
        assert req["netlist"] == "<repo>/" + NETLIST
        assert req["blocks"][1]["cell"]["gds_path"] == str(ext / PR_GDS)
        assert nested == nested_text(ext / PR_GDS, "<repo>/" + NETLIST, "<repo>/" + CACHE)


def test_empty_pdk_root_is_ignored():
    """PDK_ROOT="" is not a root: an empty pattern puts $PDK_ROOT between every character."""
    with tempfile.TemporaryDirectory() as tmp:
        req, nested = rewrite(tmp, pdk="ext-pdk", pdk_root="", env="")
        assert "$PDK_ROOT" not in json.dumps(req) + nested
        assert req["options"]["output"] == "./pad_esd.gds"
        assert req["blocks"][1]["cell"]["gds_path"] == str(pathlib.Path(tmp) / "ext-pdk" / PR_GDS)


def test_pdk_root_is_read_from_the_environment():
    """The generators call scrub_host_paths(out) alone."""
    with tempfile.TemporaryDirectory() as tmp:
        req, _ = rewrite(tmp, pdk_root=ENV, env="pdk")
        assert req["blocks"][1]["cell"]["gds_path"] == "$PDK_ROOT/" + PR_GDS


def test_trailing_slash_on_the_pdk_root():
    """`export PDK_ROOT=/x/pdk/` must not give "$PDK_ROOTihp-sg13g2/..."."""
    with tempfile.TemporaryDirectory() as tmp:
        req, _ = rewrite(tmp, pdk_root="pdk/")
        assert req["blocks"][1]["cell"]["gds_path"] == "$PDK_ROOT/" + PR_GDS


def test_relative_pdk_root():
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"PDK_ROOT": "."}):
        # klt reports an absolute source_gds. The pad generator builds its own lib_block.
        pad = runpy.run_path(str(HERE / "pads/gen_pad_cells.py"))
        block = pad["lib_block"]("DHp", "diodevdd_2kv", [])
        record = pathlib.Path(tmp) / "compose.request.json"
        data = {"dbu_um": 0.001, "note": "v0.9.0", "output": "./pad.gds",
                "source_gds": str(pathlib.Path.cwd() / PR_GDS), "blocks": [block]}
        record.write_text(json.dumps(data))
        lc.scrub_host_paths(tmp)
        data["source_gds"] = block["cell"]["gds_path"] = "$PDK_ROOT/" + PR_GDS
        assert json.loads(record.read_text()) == data


def test_root_boundaries():
    with tempfile.TemporaryDirectory() as tmp:
        repo, pdk, out = (tmp + "/" + name for name in ("checkout", "pdk", "out"))
        os.mkdir(out)
        record = pathlib.Path(out) / "paths.json"
        siblings = [pdk + "-old/cell.gds", out + "-backup/rx.gds", repo + "2/design",
                    "/unrelated" + pdk + "/cell.gds"]
        record.write_text(json.dumps([out, pdk, repo, *siblings]))
        with patch.object(lc, "REPO", repo):
            lc.scrub_host_paths(out, pdk)
        assert json.loads(record.read_text()) == [".", "$PDK_ROOT", "<repo>", *siblings]


def test_json_escaped_roots_and_diagnostics():
    with tempfile.TemporaryDirectory() as tmp:
        pdk = tmp + '/fondería "A"'
        out = tmp + "/résultats🧪"
        os.mkdir(out)
        record = pathlib.Path(out) / "report.json"

        def report(source_root, output_root):
            data = {pdk: [source_root + "/cell.gds", output_root + "/cell.gds"],
                    "note": f"read from {source_root}/cell.gds; output {output_root}/cell.gds"}
            # Exercise both generator-default Unicode escapes and alternate legal
            # spellings in the path suffix. Keep the original key and CRLF layout.
            return (json.dumps(data, indent=3).replace("cell.gds", r"\u0063ell.gds")
                    .replace("/", r"\/").replace("\n", "\r\n").encode())

        record.write_bytes(report(pdk, out))
        lc.scrub_host_paths(out, pdk)
        assert record.read_bytes() == report("$PDK_ROOT", ".")


def test_filesystem_root_as_pdk():
    with tempfile.TemporaryDirectory() as tmp:
        record = pathlib.Path(tmp) / "paths.json"
        record.write_text(json.dumps([tmp, "/", "/cells/gds", "0.001"]))
        lc.scrub_host_paths(tmp, "/")
        assert json.loads(record.read_text()) == [".", "$PDK_ROOT", "$PDK_ROOT/cells/gds", "0.001"]


PORT_M2 = {"layer": 10, "datatype": 0}                  # a mos_array port's plane
PFET = {"bbox_um": {"x0": -0.15, "y0": -0.15, "x1": 1.24, "y1": 2.07},
        "ports": [{"name": "U0_G", "x_um": 0.545, "y_um": 1.71, "width_um": 0.42, "direction_deg": 90, "layer": PORT_M2},
                  {"name": "U0_D", "x_um": 0.88, "y_um": 0.5, "width_um": 1.0, "direction_deg": 0, "layer": PORT_M2}]}


def test_snap_up_to_drawing_grid():
    for coordinate, expected in ((36.552, 36.555), (134.323, 134.325),
                                 (0.035, 0.035), (0.035001, 0.04),
                                 (-1.003, -1.0), (-1.0, -1.0)):
        snapped = lc.snap_up_to_drawing_grid(coordinate)
        assert snapped == expected
        assert snapped >= coordinate
        assert lc.snap_up_to_drawing_grid(snapped) == snapped


def test_resistor_segments_on_drawing_grid():
    for length, segments, drawn_length in (("285.7u", 8, 35.715), ("9.143u", 1, 9.145)):
        device = {"model": "rsil", "kv": {"l": length, "w": "2u"}}
        generator, params = lc.gen_params(device, snap_resistor_length=True)
        assert generator == "res_array"
        assert params["length_um"] == drawn_length
        assert params["width_um"] == 2.0
        assert params["num"] == segments
        assert lc.gen_params(device)[1]["length_um"] == lc.um(length) / segments


def test_oriented_pin_and_bbox():
    """A block the plan mirrors or rotates (gen-compose `blocks[].orientation`)
    has its ports and bbox flipped about its own local origin before the
    placement origin translates them; the port keeps facing out of the block.
    The pfet is `klt gen mos_array`'s own report (w=1u, l=0.13u)."""
    reports, origins = {"XMP": PFET}, {"XMP": {"x": 4.0, "y": 4.69}}
    pin = lambda o: lc.composed_pin("XMP", "U0_G", reports, origins, o)
    box = lambda o: lc.bbox_um(PFET, origins["XMP"], o)
    gate = {"x": 4.545, "y": 6.4, "width": 0.42, "dir": 90, "layer": (10, 0)}
    assert pin("none") == gate
    assert box("none") == (3.85, 4.54, 5.24, 6.76)
    assert pin("mirror_y") == {**gate, "y": 2.98, "dir": 270}
    assert box("mirror_y") == (3.85, 2.62, 5.24, 4.84)
    assert lc.composed_pin("XMP", "U0_D", reports, origins, "mirror_x")["dir"] == 180
    assert box("mirror_x") == (2.76, 4.54, 4.15, 6.76)
    assert pin("rotate_180") == {**gate, "x": 3.455, "y": 2.98, "dir": 270}
    assert box("rotate_180") == (2.76, 2.62, 4.15, 4.84)
    assert lc.composed_pin("XMP", "U0_G", reports, origins) == pin("none")
    assert lc.bbox_um(PFET, origins["XMP"]) == box("none")
    try:
        lc.composed_pin("XMP", "U0_B", reports, origins)
    except KeyError as error:
        assert str(error) == "'XMP.U0_B'", error
    else:
        raise AssertionError("composed_pin invented a port")


def test_bbox_origin_is_bbox_um_inverted():
    """A plan that thinks in placed edges places a block through bbox_origin:
    for every orientation, bbox_um(rep, bbox_origin(rep, x0, y0, o), o) has
    (x0, y0) as its lower-left corner."""
    assert lc.bbox_origin(PFET, 0.0, 0.0) == {"x": 0.15, "y": 0.15}
    for o in ("none", "mirror_x", "mirror_y", "rotate_180"):
        at = lc.bbox_origin(PFET, 3.0, -2.0, o)
        assert lc.bbox_um(PFET, at, o)[:2] == (3.0, -2.0), o
    # mirror_x hangs the block off the other side of its origin: the west
    # pad (0.21 um from the origin) of a mirrored resistor is its east one
    res = {"bbox_um": {"x0": 0.0, "y0": 0.0, "x1": 38.94, "y1": 12.8},
           "ports": [{"name": "R0_A", "x_um": 0.21, "y_um": 2.0, "direction_deg": 180, "layer": PORT_M2},
                     {"name": "R2_B", "x_um": 38.73, "y_um": 10.8, "direction_deg": 0, "layer": PORT_M2}]}
    at = lc.bbox_origin(res, 10.0, 20.0, "mirror_x")
    assert at == {"x": 48.94, "y": 20.0}
    a, b = (lc.composed_pin("res", p, {"res": res}, {"res": at}, "mirror_x") for p in ("R0_A", "R2_B"))
    assert (a["x"], a["dir"], b["x"], b["dir"]) == (48.73, 0, 10.21, 180)


def test_repo_is_the_checkout_root():
    """The TX defect was a wrong number of parents: two give layout/, which
    holds no design/ netlist to rewrite."""
    repo = pathlib.Path(lc.REPO)
    assert (repo / "layout/analog/layout_common.py").is_file(), repo
    assert (repo / "design/tx/netlists/tx_top.spice").is_file(), repo


def test_every_generator_calls_the_shared_rewrite():
    """No generator keeps a private rewrite: each calls scrub_host_paths, and
    neither placeholder appears as a string outside layout_common."""
    for rel in GENERATORS:
        tree = ast.parse((HERE / rel).read_text(), rel)
        called = any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                     and n.func.id == "scrub_host_paths" for n in ast.walk(tree))
        assert called, f"{rel} does not call scrub_host_paths"
        private = [n.value for n in ast.walk(tree)
                   if isinstance(n, ast.Constant) and n.value in ("<repo>", "$PDK_ROOT")]
        assert not private, f"{rel} rewrites host paths itself: {private}"


ROUTE_PLAN_RECORDS = [("tx", "tx_lvl_cml2cmos", "2026-11-23-4e3c174"),
                      ("tx", "ffe_en", "2026-12-05-d39b1a3"),
                      ("rx", "lvl_cml2cmos", "2026-11-23-9f3e17c"),
                      ("tx", "bias", "2026-12-08-be27689"),
                      ("tx", "predriver", "2026-12-08-be27689"),
                      ("rx", "clk_buf_quad", "2026-12-10-t062418-3d7836c"),
                      ("rx", "ctle", "2026-12-10-t084117-60a81a4")]


def committed_plan(part, cell, record):
    """(nets, response) of a committed record, `nets` in the generator's own
    shape: every connectivity entry's legs as {a: [block, port], b: [...]}."""
    rec = HERE / part / "records" / record / cell
    req = json.loads((rec / "compose.request.json").read_text())
    res = json.loads((rec / "compose.response.json").read_text())
    nets = [{"net": c["net"],
             "legs": [{"a": [lg["from_pin"]["block"], lg["from_pin"]["port"]],
                       "b": [lg["to_pin"]["block"], lg["to_pin"]["port"]]}
                      for lg in c.get("legs", [])]}
            for c in req["connectivity"] if c.get("legs")]
    return nets, res


#: (cell, record, assert_plan_is_netlist digest) of every committed TX record
#: a routed cell's plan is read back from.
NETLIST_PLAN_RECORDS = [("tx_lvl_cml2cmos", "2026-12-05-d39b1a3", {"devices": 9, "terminals": 26, "nets": 9, "ports": 5}),
                        ("ffe_en", "2026-12-05-d39b1a3", {"devices": 12, "terminals": 33, "nets": 12, "ports": 9}),
                        ("bias", "2026-12-08-be27689", {"devices": 4, "terminals": 9, "nets": 4, "ports": 3}),
                        ("predriver", "2026-12-08-be27689", {"devices": 7, "terminals": 17, "nets": 10, "ports": 7})]


#: (cell, record, assert_plan_is_netlist digest) of every committed RX record
#: an HBT cell's plan is read back from.
RX_NETLIST_PLAN_RECORDS = [("latch_cml", "2026-12-11-t073802-437fd65", {"devices": 11, "terminals": 28, "nets": 13, "ports": 8}),
                           ("clk_buf_quad", "2026-12-11-t073802-437fd65", {"devices": 24, "terminals": 56, "nets": 22, "ports": 10}),
                           ("ctle", "2026-12-10-t084117-60a81a4", {"devices": 38, "terminals": 98, "nets": 31, "ports": 13})]


def committed_full_plan(part, cell, record):
    """(subckt, nets, pins) of a committed record, the way compose_routed_cell
    saw the plan: the request's connectivity, plus -- from `pins` -- the
    single-terminal nets it does not send to gen-compose; and the subckt as
    design/<part>/netlists/<cell>.spice states it, an X line through
    call_nodes and a plain R line (the RX netlists) as model "R" with its two
    nodes, the way both generators hand it to the gate."""
    rec = HERE / part / "records" / record / cell
    req = json.loads((rec / "compose.request.json").read_text())
    nets = [{"net": c["net"], "pins": [[p["block"], p["port"]] for p in c["pins"]],
             "legs": [{"a": [lg["from_pin"]["block"], lg["from_pin"]["port"]],
                       "b": [lg["to_pin"]["block"], lg["to_pin"]["port"]]}
                      for lg in c.get("legs", [])]}
            for c in req["connectivity"]]
    routed = {n["net"] for n in nets}
    nets += [{"net": p["net"], "pins": [[p["block"], p["port"]]], "legs": []}
             for p in req["pins"] if p["net"] not in routed]
    sub = lc.parse_subckts(str(HERE.parent.parent / "design" / part / "netlists" / f"{cell}.spice"))[cell]
    devs = [lc.call_nodes(t) if t[0].startswith("X") else {"name": t[0], "model": "R", "nodes": t[1:3], "kv": {}}
            for t in sub["devs"]]
    return {"ports": sub["ports"], "devs": devs}, nets, req["pins"]


def expect_plan_defect(cell, nets, res, *fragments):
    try:
        lc.assert_plan_followed(cell, nets, res)
    except AssertionError as error:
        message = str(error)
    else:
        raise AssertionError(f"{cell}: the route plan gate passed a perturbed response")
    assert message.startswith(f"{cell}: explicit route plan not followed: "), message
    for fragment in fragments:
        assert fragment in message, (fragment, message)
    return message


def test_plan_gate_accepts_the_committed_records():
    """Every committed record draws exactly its plan: each planned leg is in
    the response and nothing else is."""
    for part, cell, record in ROUTE_PLAN_RECORDS:
        nets, res = committed_plan(part, cell, record)
        planned = sum(len(n["legs"]) for n in nets)
        assert planned > 0, (cell, "a record without legs verifies nothing")
        lc.assert_plan_followed(cell, nets, res)


def test_plan_gate_names_a_planned_leg_missing_from_the_response():
    """A planned leg the router never returns is a connection not drawn, while
    the net may still report `routed`. The committed record passes as
    committed and fails naming the leg once that leg is cut from the response
    in memory -- first and last leg of each record."""
    for part, cell, record in ROUTE_PLAN_RECORDS:
        nets, res = committed_plan(part, cell, record)
        legs = [lg for n in res["nets"] for lg in n["legs"]]
        for drop in (legs[0], legs[-1]):
            net = next(n["net"] for n in res["nets"] if drop in n["legs"])
            (ab, ap), (bb, bp) = sorted((p["block"], p["port"]) for p in drop["pins"])
            cut = json.loads(json.dumps(res))
            next(n for n in cut["nets"] if n["net"] == net)["legs"].remove(drop)
            expect_plan_defect(cell, nets, cut, f"{net}: {ab}.{ap}-{bb}.{bp} planned but not drawn")


def test_plan_gate_fails_when_no_planned_leg_is_reported():
    """An empty, legless or missing net list is not a pass: every planned leg
    is then a connection not drawn."""
    nets, res = committed_plan(*ROUTE_PLAN_RECORDS[0])
    n_planned = sum(len(n["legs"]) for n in nets)
    for gutted in ({"nets": []}, {"nets": [{"net": n["net"]} for n in res["nets"]]}, {}):
        message = expect_plan_defect(ROUTE_PLAN_RECORDS[0][1], nets, gutted)
        assert message.count("planned but not drawn") == n_planned, message


def test_plan_gate_still_rejects_unrouted_and_substituted_legs():
    """Nets left to the automatic search keep the unrouted-leg rejection, and
    a routed leg that is not a planned pair is still the router's substitute."""
    P = lambda b, p: {"block": b, "port": p}
    leg = lambda a, b, **kw: {"pins": [P(*a), P(*b)], "routed": True, **kw}
    nets = [{"net": "n1", "legs": [{"a": ["A", "S"], "b": ["B", "S"]}, {"a": ["C", "S"], "b": ["B", "S"]}]}]
    good = {"nets": [{"net": "n1", "legs": [leg(("A", "S"), ("B", "S")), leg(("B", "S"), ("C", "S"))]},
                     {"net": "auto", "legs": [leg(("D", "G"), ("E", "G"))]}]}
    unrouted = {"nets": good["nets"] + [{"net": "auto2", "legs": [leg(("F", "G"), ("G", "G"), routed=False, reason="blocked")]}]}
    substitute = {"nets": [{"net": "n1", "legs": [leg(("A", "S"), ("B", "S")), leg(("A", "S"), ("C", "S"))]}]}
    before = json.dumps([nets, good, unrouted, substitute], sort_keys=True)
    lc.assert_plan_followed("c", nets, good)
    expect_plan_defect("c", nets, unrouted, "auto2: F.G-G.G rejected (blocked)")
    expect_plan_defect("c", nets, substitute, "n1: A.S-C.S not in the plan (router substitute)",
                       "n1: B.S-C.S planned but not drawn")
    assert json.dumps([nets, good, unrouted, substitute], sort_keys=True) == before, "the gate must not edit its inputs"


def test_cli_normalizes_record_dir_idempotently():
    """Direct CLI invocation (used by scripts/lvs-regen.sh and HBT captures)
    normalizes a record directory in place and is byte-identical on a second pass."""
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp) / "rec"
        pdk = pathlib.Path(tmp) / "pdk"
        out.mkdir()
        report = out / "extract.report.json"
        report.write_text(json.dumps({
            "netlist_path": str(out / "bare.extract.spice"),
            "file": str(pdk / PR_GDS),
        }, indent=2) + "\n")
        cmd = [sys.executable, "-I", str(HERE / "layout_common.py"), str(out), str(pdk)]
        r1 = subprocess.run(cmd, capture_output=True, text=True)
        assert r1.returncode == 0, r1.stderr
        assert json.loads(report.read_text()) == {
            "netlist_path": "./bare.extract.spice",
            "file": "$PDK_ROOT/" + PR_GDS,
        }
        first_bytes = report.read_bytes()
        r2 = subprocess.run(cmd, capture_output=True, text=True)
        assert r2.returncode == 0, r2.stderr
        assert report.read_bytes() == first_bytes
        bad = subprocess.run([sys.executable, "-I", str(HERE / "layout_common.py"),
                              str(pathlib.Path(tmp) / "missing")],
                             capture_output=True, text=True)
        assert bad.returncode != 0


def expect_refusal(fn, prefix, *fragments):
    try:
        fn()
    except AssertionError as error:
        message = str(error)
    else:
        raise AssertionError(f"the gate accepted what it must refuse: {fragments}")
    assert message.startswith(prefix), message
    for fragment in fragments:
        assert fragment in message, (fragment, message)
    return message


# bias, as design/tx/netlists/bias.spice states it and build_bias_routed plans
# it: the smallest HBT cell, one of every device kind an HBT cell is made of.
BIAS = {"ports": ["vdd", "vss", "vbn"],
        "devs": [{"name": "XRref", "model": "rsil", "nodes": ["vdd", "vbn", "vss"]},
                 {"name": "XQref", "model": "npn13G2", "nodes": ["vbn", "vbn", "er", "vss"]},
                 {"name": "XRer", "model": "rsil", "nodes": ["er", "vss", "vss"]},
                 {"name": "XCvbn", "model": "cap_cmim", "nodes": ["vbn", "vss"]}]}
BIAS_NETS = [{"net": "vdd", "pins": [["XRref", "R0_A"]]},
             {"net": "vbn", "pins": [["XRref", "R2_B"], ["XQref", "C_W"], ["XQref", "C_X"],
                                     ["XQref", "B_W"], ["XCvbn", "C0_TOP"]]},
             {"net": "er", "pins": [["XQref", "E_X"], ["XRer", "R0_A"]]},
             {"net": "vss", "pins": [["TIE_VSS", "TAP"], ["XRer", "R0_B"], ["XCvbn", "C0_BOT"]]}]
BIAS_PINS = [{"net": "vdd", "block": "XRref", "port": "R0_A"},
             {"net": "vbn", "block": "XCvbn", "port": "C0_TOP"},
             {"net": "vss", "block": "TIE_VSS", "port": "TAP"}]
NOT_NETLIST = "bias: the route plan is not the netlist: "


def bias_plan(nets=BIAS_NETS, pins=BIAS_PINS, devs=None, ports=None):
    nets, pins = json.loads(json.dumps([nets, pins]))
    return (lambda: lc.assert_plan_is_netlist(
        "bias", BIAS["ports"] if ports is None else ports,
        json.loads(json.dumps(BIAS["devs"])) if devs is None else devs, nets, pins), nets, pins)


def test_port_terminal():
    for model, port, terminal in (("rsil", "R0_A", "A"), ("rsil", "R7_B", "B"), ("rppd", "R1_B", "B"),
                                  ("cap_cmim", "C0_TOP", "TOP"), ("cap_cmim", "C0_BOT", "BOT"),
                                  ("sg13_lv_nmos", "U0_G", "G"), ("sg13_lv_pmos", "U0_S", "S"),
                                  ("npn13G2", "C_W", "C"), ("npn13G2", "E_X", "E"), ("npn13G2", "B_S1", "B"),
                                  ("npn13G2", "C_N0", "C")):
        assert lc.port_terminal(model, port) == terminal, (model, port)


def test_plan_is_netlist_accepts_the_bias_plan():
    gate, nets, pins = bias_plan()
    before = json.dumps([nets, pins])
    # 3 HBT terminals, 2 per resistor, 2 on the capacitor; body and substrate nodes have no port
    assert gate() == {"devices": 4, "terminals": 9, "nets": 4, "ports": 3}
    assert json.dumps([nets, pins]) == before, "the gate must not edit its inputs"


def test_plan_is_netlist_accepts_the_committed_records():
    """Every committed TX routed cell's request is its netlist, terminal by
    terminal, read back from the record and design/tx/netlists/<cell>.spice."""
    for cell, record, digest in NETLIST_PLAN_RECORDS:
        subckt, nets, pins = committed_full_plan("tx", cell, record)
        assert lc.assert_plan_is_netlist(cell, **subckt, nets=nets, pins=pins) == digest, cell
        # the cell pins the plan declares are the subckt's ports, once each
        assert sorted(p["net"] for p in pins) == sorted(subckt["ports"]), cell


def test_plan_is_netlist_accepts_the_rx_hbt_cells():
    """The committed RX HBT cells too, whose resistors are plain R lines:
    each request is its netlist, terminal by terminal."""
    for cell, record, digest in RX_NETLIST_PLAN_RECORDS:
        subckt, nets, pins = committed_full_plan("rx", cell, record)
        assert lc.assert_plan_is_netlist(cell, **subckt, nets=nets, pins=pins) == digest, cell
        assert sorted(p["net"] for p in pins) == sorted(subckt["ports"]), cell


def test_plan_is_netlist_refuses_a_pin_on_the_wrong_net():
    """The defect the gate exists for: both other gates pass a plan whose pin
    sits on the wrong net, because the metal is drawn to the plan."""
    # XQref's emitter wired to vbn instead of er: a base-emitter short
    gate, _, _ = bias_plan(nets=[{"net": "vdd", "pins": [["XRref", "R0_A"]]},
                                 {"net": "vbn", "pins": [["XRref", "R2_B"], ["XQref", "E_X"], ["XCvbn", "C0_TOP"]]},
                                 {"net": "er", "pins": [["XRer", "R0_A"]]},
                                 {"net": "vss", "pins": [["TIE_VSS", "TAP"], ["XRer", "R0_B"], ["XCvbn", "C0_BOT"]]}])
    expect_refusal(gate, NOT_NETLIST, "XQref.C is on vbn in the netlist and no plan pin lands on it",
                   "XQref.E is planned on vbn, the netlist has it on er")
    # the emitter resistor's near end lifted off er onto the rail
    gate, _, _ = bias_plan(nets=[{"net": "vdd", "pins": [["XRref", "R0_A"], ["XRer", "R0_A"]]},
                                 BIAS_NETS[1], {"net": "er", "pins": [["XQref", "E_X"]]}, BIAS_NETS[3]])
    expect_refusal(gate, NOT_NETLIST, "XRer.A is planned on vdd, the netlist has it on er")
    # one pin claimed by two nets
    gate, _, _ = bias_plan(nets=BIAS_NETS[:2] + [{"net": "er", "pins": [["XQref", "E_X"], ["XRer", "R0_A"], ["XRref", "R2_B"]]},
                                                 BIAS_NETS[3]])
    expect_refusal(gate, NOT_NETLIST, "XRref.R2_B is planned on both vbn and er",
                   "XRref.B is planned on er, the netlist has it on vbn")


def test_plan_is_netlist_refuses_a_device_a_net_or_a_pin_left_out():
    # a device the plan never places: its nets would shrink to what is placed
    gate, _, _ = bias_plan(nets=[BIAS_NETS[0], BIAS_NETS[1], {"net": "er", "pins": [["XQref", "E_X"]]},
                                 {"net": "vss", "pins": [["TIE_VSS", "TAP"], ["XCvbn", "C0_BOT"]]}])
    expect_refusal(gate, NOT_NETLIST, "XRer is in the netlist and the plan places none of it",
                   "XRer.A is on er in the netlist and no plan pin lands on it",
                   "XRer.B is on vss in the netlist and no plan pin lands on it")
    # a net renamed in the plan, a netlist net nobody pinned
    gate, _, _ = bias_plan(nets=[BIAS_NETS[0], BIAS_NETS[1], {"net": "emit", "pins": BIAS_NETS[2]["pins"]}, BIAS_NETS[3]])
    expect_refusal(gate, NOT_NETLIST, "emit is planned but is not a netlist net",
                   "er is a netlist net with no plan pin")
    # a port with no cell pin, and a cell pin on a net that is no port
    gate, _, _ = bias_plan(pins=BIAS_PINS[:2])
    expect_refusal(gate, NOT_NETLIST, "port vss has no cell pin")
    gate, _, _ = bias_plan(pins=BIAS_PINS + [{"net": "er", "block": "XQref", "port": "E_X"}])
    expect_refusal(gate, NOT_NETLIST, "XQref.E_X is a cell pin for er, a net that is not a subckt port")
    # a cell pin anchored on a pin planned for another net
    gate, _, _ = bias_plan(pins=[BIAS_PINS[0], {"net": "vbn", "block": "XRer", "port": "R0_A"}, BIAS_PINS[2]])
    expect_refusal(gate, NOT_NETLIST, "cell pin vbn sits on XRer.R0_A, planned on er")
    # a port that is no terminal of its device model
    gate, _, _ = bias_plan(nets=[{"net": "vdd", "pins": [["XRref", "R0_A"]]},
                                 {"net": "vbn", "pins": [["XRref", "R2_B"], ["XQref", "C_W"], ["XQref", "C_X"],
                                                         ["XQref", "B_W"], ["XQref", "K_W"], ["XCvbn", "C0_TOP"]]},
                                 BIAS_NETS[2], BIAS_NETS[3]])
    expect_refusal(gate, NOT_NETLIST, "XQref.K_W is no terminal of a npn13G2")
    # a device model nobody mapped: refused, never skipped
    gate, _, _ = bias_plan(devs=BIAS["devs"] + [{"name": "XD", "model": "dantenna", "nodes": ["vss", "vss"]}])
    try:
        gate()
    except ValueError as error:
        assert str(error) == "XD: no terminal order for device model 'dantenna'", error
    else:
        raise AssertionError("an unmapped device model was not refused")


def test_plan_is_netlist_refuses_a_tie_off_its_rail():
    """The substrate strap is what puts every nfet body on vss and the well
    strap every pfet body on vdd; off its rail it ties the bodies to a signal."""
    gate, _, _ = bias_plan(nets=[{"net": "vdd", "pins": [["XRref", "R0_A"], ["TIE_VSS", "TAP"]]},
                                 BIAS_NETS[1], BIAS_NETS[2],
                                 {"net": "vss", "pins": [["XRer", "R0_B"], ["XCvbn", "C0_BOT"]]}])
    expect_refusal(gate, NOT_NETLIST, "TIE_VSS is neither a netlist device nor a tie tapping its own rail")
    gate, _, _ = bias_plan(nets=[BIAS_NETS[0], BIAS_NETS[1], BIAS_NETS[2],
                                 {"net": "vss", "pins": [["TAP_VSS", "TAP"], ["XRer", "R0_B"], ["XCvbn", "C0_BOT"]]}])
    expect_refusal(gate, NOT_NETLIST, "TAP_VSS is neither a netlist device nor a tie tapping its own rail")


#: (partition, record, cells) of committed routed cells whose GDS the
#: placement gate reads back.
PLACEMENT_RECORDS = [("tx", "2026-12-10-t021848-478e969",
                      ("bias", "driver_ffe", "ffe_en", "mux2to1_cml", "predriver", "tx_lvl_cml2cmos")),
                     ("rx", "2026-12-10-9b43288", ("latch_cml", "lvl_cml2cmos")),
                     ("rx", "2026-12-10-t062418-3d7836c", ("clk_buf_quad",)),
                     ("rx", "2026-12-10-t084117-60a81a4", ("ctle",))]


def committed_layout(part, record, cell):
    """(layout, top cell, block id -> placed cell name) of a committed routed
    cell: its GDS with the placement its compose response reports."""
    rec = HERE / part / "records" / record
    res = json.loads((rec / cell / "compose.response.json").read_text())
    ly = kdb.Layout()
    ly.read(str(rec / f"{cell}.gds"))
    return ly, ly.cell(cell), {b["id"]: b["placed_cell_name"] for b in res["blocks"]}


@needs_klayout
def test_placement_gate_accepts_the_committed_records():
    """No two blocks of a committed routed cell overlap on any drawing layer,
    and the gate counts every block of the record."""
    for part, record, cells in PLACEMENT_RECORDS:
        for cell in cells:
            ly, top, placed = committed_layout(part, record, cell)
            assert lc.assert_blocks_disjoint(cell, ly, top, placed) == len(placed), cell


@needs_klayout
def test_placement_gate_refuses_overlapping_blocks():
    """Two device bodies drawn over each other are refused on every drawing
    layer they share, whatever the net; blocks that only abut pass; pins and
    labels are not geometry; a block whose placed cell is missing, or an
    instance that is not one plain placement, is refused."""
    def layout(b_origin):
        ly = kdb.Layout()
        ly.dbu = 0.001
        top = ly.create_cell("c")
        placed = {}
        for name, origin, layers in (("A", (0, 0), ((8, 0), (128, 0))), ("B", b_origin, ((8, 0), (128, 0))),
                                     ("C", (500, 500), ((8, 25), (10, 2)))):
            if origin is None:
                continue
            cell = ly.create_cell(f"{name}__c")
            for layer in layers:
                cell.shapes(ly.layer(*layer)).insert(kdb.Box(0, 0, 1000, 400))
            top.insert(kdb.CellInstArray(cell.cell_index(), kdb.Trans(*origin)))
            placed[name] = cell.name
        return ly, top, placed
    gate = lambda ly, top, placed: lc.assert_blocks_disjoint("c", ly, top, placed)
    ly, top, placed = layout((500, 0))
    expect_refusal(lambda: gate(ly, top, placed), "c: placed blocks overlap: ",
                   "A and B overlap on 8/0 over 0.200 um^2", "A and B overlap on 128/0 over 0.200 um^2")
    ly, top, placed = layout((1000, 0))
    assert gate(ly, top, placed) == 3, "abutting blocks and a label or pin over a block are no overlap"
    ly, top, placed = layout(None)
    expect_refusal(lambda: gate(ly, top, placed | {"B": "B__c"}), "c: no placed cell ['B__c'] in the composed GDS")
    ly, top, placed = layout((500, 0))
    for inst in list(top.each_inst()):
        top.erase(inst)
    top.insert(kdb.CellInstArray(ly.cell("A__c").cell_index(), kdb.Trans(0, 0), kdb.Vector(2000, 0), kdb.Vector(0, 500), 2, 2))
    expect_refusal(lambda: gate(ly, top, {"A": "A__c"}), "c: a placed block is not one plain instance (cell index ")


@needs_klayout
def test_placement_gate_refuses_two_resistor_bodies_drawn_over_each_other():
    """The defect the gate exists for, on the committed cell: one load of the
    Q chain where a draft put it, 1.02 um over a load of the I chain. Their
    pads do not touch, so only the bodies overlap, on layers that carry no
    rule in the curated deck; the gate names the block pair and the layers."""
    ly, top, placed = committed_layout("rx", "2026-12-10-t062418-3d7836c", "clk_buf_quad")
    assert lc.assert_blocks_disjoint("clk_buf_quad", ly, top, placed) == 21
    insts = {i.cell_index: i for i in top.each_inst()}
    over = ly.cell(placed["RLq1a"]).cell_index()
    disp = insts[ly.cell(placed["RLi1b"]).cell_index()].trans.disp
    top.erase(insts[over])
    top.insert(kdb.CellInstArray(over, kdb.Trans(disp.x - 1820, disp.y)))
    message = expect_refusal(lambda: lc.assert_blocks_disjoint("clk_buf_quad", ly, top, placed),
                             "clk_buf_quad: placed blocks overlap: ",
                             "RLi1b and RLq1a overlap on 24/0 over 0.412 um^2",
                             "RLi1b and RLq1a overlap on 111/0 over 0.412 um^2",
                             "RLi1b and RLq1a overlap on 128/0 over 0.412 um^2")
    assert [m.split(" on ")[1].split(" ")[0] for m in message.split("; ")] == ["24/0", "111/0", "128/0"], message


M1, M2, VIA1 = (8, 0), (10, 0), (19, 0)


class Rect(tuple):
    """klayout.db.Box stand-in: (x0, y0, x1, y1) in dbu, built from the tuple
    or from the four bounds the way Box takes them."""
    def __new__(cls, *args):
        return super().__new__(cls, args[0] if len(args) == 1 else args)


def _overlaps(a, b):
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


class RectKDB:
    """The slice of klayout.db metal_components reads geometry through, over
    rectangles: a layout is {cell: {(layer, datatype): [Rect, ...]}}, every
    conductor is one rectangle and the caller hands them in already merged
    (so a same-layer short, which klayout merges into one polygon before the
    gate sees it, is not modelled here)."""
    Box = Rect

    def __init__(self, shapes):
        self.shapes = shapes

    def layer(self, layer, datatype):
        return (layer, datatype)

    class RecursiveShapeIterator:
        def __init__(self, ly, cell, layer):
            self.rects = ly.shapes[cell][layer]

    class Region:
        def __init__(self, arg=()):
            if isinstance(arg, Rect):
                self.rects = [arg]
            elif isinstance(arg, (RectKDB.RecursiveShapeIterator, RectKDB.Region)):
                self.rects = list(arg.rects)
            else:
                self.rects = list(arg)

        def merged(self):
            return self

        def count(self):
            return len(self.rects)

        def each(self):
            return iter(self.rects)

        def overlapping(self, other):
            return RectKDB.Region([r for r in self.rects if any(_overlaps(r, s) for s in other.rects)])


def rect_kdb(cuts):
    """Two metal1 pads (x 0..1 and 2..3 um) with a metal2 bar over both and a
    third pad (x 5..6 um) aside: one net if the pads reach the bar, else none."""
    shapes = {"c": {M1: [Rect((0, 0, 1000, 1000)), Rect((2000, 0, 3000, 1000)), Rect((5000, 0, 6000, 1000))],
                    M2: [Rect((0, 0, 3000, 1000))], VIA1: list(cuts)}}
    return RectKDB(shapes)


def metal_roots(cuts):
    kdb = rect_kdb(cuts)
    fake = type(sys)("klayout")
    fake.db = RectKDB
    with patch.dict(sys.modules, {"klayout": fake, "klayout.db": RectKDB}):
        return lc.metal_components(kdb, "c", metals=(M1, M2), vias=(VIA1,))


def test_metal_components_joins_through_a_via_and_never_by_overlap_alone():
    """The drawn-metal evidence rests on this: two wires that only cross in
    XY stay two components, and a via cut joins exactly the conductors it
    sits on."""
    cut_w, cut_e = Rect((400, 400, 600, 600)), Rect((2400, 400, 2600, 600))
    n, at = metal_roots([])
    assert n == 4
    assert len({at(M1, 0.5, 0.5), at(M1, 2.5, 0.5), at(M1, 5.5, 0.5), at(M2, 1.5, 0.5)}) == 4
    assert at(M1, 0.5, 0.5) != at(M2, 0.5, 0.5), "a via-less overlap joined two planes"
    n, at = metal_roots([cut_w])
    assert n == 4
    assert at(M1, 0.5, 0.5) == at(M2, 2.5, 0.5) != at(M1, 2.5, 0.5)
    n, at = metal_roots([cut_w, cut_e])
    assert at(M1, 0.5, 0.5) == at(M1, 2.5, 0.5) != at(M1, 5.5, 0.5)
    assert at(M2, 5.5, 0.5) is None
    assert at(M1, 4.0, 4.0) is None, "bare substrate is no component"
    assert at(M1, -0.5, 0.5) is None
    assert at(VIA1, 0.5, 0.5) is None, "a via layer is no conductor"
    assert at((30, 0), 0.5, 0.5) is None, "a plane outside the stack is no conductor"


def test_nets_connected_gate_refuses_an_open_a_short_and_a_pin_off_the_metal():
    """pin_at / root_at as metal_components yields them, over a synthetic
    component map: (block, port) -> component, None where no metal sits."""
    P = lambda b, p: [b, p]
    metal = {("A", "1"): 0, ("A", "2"): 0, ("B", "1"): 1, ("C", "1"): 2}
    pin_at = lambda b, p: (b, p, M1)
    root_at = lambda layer, b, p: metal.get((b, p)) if layer == M1 else None
    gate = lambda nets: lc.assert_nets_connected("c", nets, pin_at, root_at)
    ok = [{"net": "n1", "pins": [P("A", "1"), P("A", "2")]}, {"net": "n2", "pins": [P("B", "1")]},
          {"net": "n3", "pins": [P("C", "1")]}]
    before = json.dumps(ok)
    assert gate(ok) == {"nets": 3, "pins": 4, "components": 3}
    assert json.dumps(ok) == before, "the gate must not edit its inputs"
    open_ = [ok[0], {"net": "n2", "pins": [P("B", "1"), P("C", "1")]}]
    expect_refusal(lambda: gate(open_), "c: drawn metal does not match the net list: ",
                   "n2: its 2 pins lie on 2 metal components")
    short = [ok[0], {"net": "n2", "pins": [P("B", "1"), P("A", "2")]}]
    expect_refusal(lambda: gate(short), "c: drawn metal does not match the net list: ",
                   "n2 is shorted to n1 at A.2")
    off = [ok[0], {"net": "n4", "pins": [P("D", "1")]}]
    expect_refusal(lambda: gate(off), "c: drawn metal does not match the net list: ",
                   "n4: D.1 sits on no (8, 0) polygon")


def test_probe_gate_binds_the_probe_set_to_the_pad_netlists():
    """Check probe coverage in both directions on the real pad netlists (#368)."""
    for rel, sub, want in (("design/tx/netlists/pad_esd.spice", "pad_esd",
                            {"vdd", "vss", "cp", "cn", "padp", "padn"}),
                           ("design/rx/netlists/rx_term_pad.spice", "rx_term_pad",
                            {"padp", "padn", "vcm", "vdd", "vss", "inp", "inn"})):
        s = lc.parse_subckts(str(HERE.parent.parent / rel))[sub]
        nets = lc.subckt_nets(s["ports"], s["devs"])
        assert nets == want, (sub, nets ^ want)
        probes = [{"net": n, "pins": [("M1", (0, 0))]} for n in sorted(nets)]
        assert lc.assert_probes_are_netlist(sub, nets, probes) == \
            {"netlist_nets": len(nets), "probed_nets": len(nets)}
        expect_refusal(lambda: lc.assert_probes_are_netlist(sub, nets, probes[1:]),
                       f"{sub}: connectivity probes are not the netlist:",
                       f"{probes[0]['net']} is a netlist net with no probe")
        expect_refusal(lambda: lc.assert_probes_are_netlist(sub, nets, [{**probes[0], "pins": []}] + probes[1:]),
                       f"{sub}: connectivity probes are not the netlist:",
                       f"{probes[0]['net']} is a netlist net with no probe")
        expect_refusal(lambda: lc.assert_probes_are_netlist(sub, nets, probes + [{"net": "ghost", "pins": [("M1", (0, 0))]}]),
                       f"{sub}: connectivity probes are not the netlist:",
                       "ghost is probed but is not a netlist net")


def test_probe_gate_rejects_unprobed_nodes_on_spice_continuations():
    """Run edited copies of both pad netlists through the generator's net parser."""
    netlist_nets = runpy.run_path(str(HERE / "pads/gen_pad_cells.py"))["netlist_nets"]
    cases = (
        ("tx", "pad_esd", "XDh0 vdd padp vss diodevdd_2kv m=1",
         "XDh0 vdd padp\n+ guard_tx diodevdd_2kv\n+ m=1", "guard_tx"),
        ("rx", "rx_term_pad", "Rtp padp vcm 50 m=1",
         "Rtp padp\n+ guard_rx 50 m=1", "guard_rx"),
    )
    with tempfile.TemporaryDirectory() as tmp:
        for part, cell, original, continued, missing in cases:
            path = HERE.parent.parent / "design" / part / "netlists" / f"{cell}.spice"
            nets = netlist_nets(path, cell)
            probes = [{"net": net, "pins": [("M1", (0, 0))]} for net in sorted(nets)]
            text = path.read_text()
            assert text.count(original) == 1, (path, original)
            fixture = pathlib.Path(tmp) / path.name
            fixture.write_text(text.replace(original, continued))
            changed_nets = netlist_nets(fixture, cell)
            expect_refusal(lambda: lc.assert_probes_are_netlist(cell, changed_nets, probes),
                           f"{cell}: connectivity probes are not the netlist:",
                           f"{missing} is a netlist net with no probe")


def test_probe_gate_checks_inductor_terminals_and_refuses_unknown_devices():
    netlist_nets = runpy.run_path(str(HERE / "pads/gen_pad_cells.py"))["netlist_nets"]
    with tempfile.TemporaryDirectory() as tmp:
        for part, cell in (("tx", "pad_esd"), ("rx", "rx_term_pad")):
            path = HERE.parent.parent / "design" / part / "netlists" / f"{cell}.spice"
            nets = netlist_nets(path, cell)
            probes = [{"net": net, "pins": [("M1", (0, 0))]} for net in sorted(nets)]
            text = path.read_text()
            assert text.count(".ends") == 1, path
            fixture = pathlib.Path(tmp) / path.name
            missing = f"guard_{part}"
            fixture.write_text(text.replace(".ends", f"Lwire padp {missing} L=1n\n.ends"))
            changed_nets = netlist_nets(fixture, cell)
            expect_refusal(lambda: lc.assert_probes_are_netlist(cell, changed_nets, probes),
                           f"{cell}: connectivity probes are not the netlist:",
                           f"{missing} is a netlist net with no probe")

            fixture.write_text(text.replace(".ends", f"Vguard padp {missing} DC 0\n.ends"))
            try:
                netlist_nets(fixture, cell)
            except ValueError as error:
                assert "unsupported SPICE statement 'Vguard'" in str(error), error
            else:
                raise AssertionError(f"{cell}: unsupported Vguard source passed net parsing")


def test_probe_gate_accepts_inline_spice_comments_and_node_case():
    netlist_nets = runpy.run_path(str(HERE / "pads/gen_pad_cells.py"))["netlist_nets"]
    cases = (("tx", "pad_esd", "XDh0"), ("rx", "rx_term_pad", "XDesd_pu"))
    with tempfile.TemporaryDirectory() as tmp:
        for part, cell, clamp in cases:
            path = HERE.parent.parent / "design" / part / "netlists" / f"{cell}.spice"
            nets = netlist_nets(path, cell)
            probes = [{"net": net, "pins": [("M1", (0, 0))]} for net in sorted(nets)]
            text = path.read_text()
            original = f"{clamp} vdd padp vss diodevdd_2kv m=1"
            assert text.count(original) == 1, (path, original)
            fixture = pathlib.Path(tmp) / path.name
            fixture.write_text(text.replace(original, f"{clamp} vdd PADP $ clamp\n"
                                                      "+ vss diodevdd_2kv m=1\t$ continued"))
            assert lc.assert_probes_are_netlist(cell, netlist_nets(fixture, cell), probes) == {
                "netlist_nets": len(nets), "probed_nets": len(probes),
            }


def test_pad_netlist_rejects_nested_subckts_that_can_hide_unprobed_nets():
    netlist_nets = runpy.run_path(str(HERE / "pads/gen_pad_cells.py"))["netlist_nets"]
    with tempfile.TemporaryDirectory() as tmp:
        for part, cell in (("tx", "pad_esd"), ("rx", "rx_term_pad")):
            path = HERE.parent.parent / "design" / part / "netlists" / f"{cell}.spice"
            text = path.read_text()
            assert text.count(".ends") == 1, path
            fixture = pathlib.Path(tmp) / path.name
            fixture.write_text(text.replace(".ends", ".subckt local_link a b\n"
                                            "Rlink a b 1k\n.ends local_link\n"
                                            f"Xtap padp guard_{part} local_link\n"
                                            f"Rguard guard_{part} vss 1k\n.ends"))
            try:
                netlist_nets(fixture, cell)
            except ValueError as error:
                assert f"nested SPICE subcircuit 'local_link' inside '{cell}'" in str(error), error
            else:
                raise AssertionError(f"{cell}: nested subcircuit hid guard_{part}")


def test_pad_netlist_rejects_duplicate_subckts_that_hide_an_unprobed_net():
    netlist_nets = runpy.run_path(str(HERE / "pads/gen_pad_cells.py"))["netlist_nets"]
    with tempfile.TemporaryDirectory() as tmp:
        for part, cell in (("tx", "pad_esd"), ("rx", "rx_term_pad")):
            path = HERE.parent.parent / "design" / part / "netlists" / f"{cell}.spice"
            original = path.read_text()
            guard = f"guard_{part}"
            first = original.replace(".ends", f"Rguard1 padp {guard} 1k\nRguard2 {guard} vss 1k\n.ends")
            fixture = pathlib.Path(tmp) / path.name
            fixture.write_text(first)
            assert guard in netlist_nets(fixture, cell)
            for first_name, second_name in ((cell, cell), (cell.upper(), cell), (cell, cell.upper())):
                fixture.write_text(first.replace(f".subckt {cell} ", f".subckt {first_name} ")
                                   + "\n" + original.replace(f".subckt {cell} ", f".subckt {second_name} "))
                try:
                    netlist_nets(fixture, cell)
                except ValueError as error:
                    assert f"duplicate SPICE subcircuit {second_name!r}" in str(error), error
                else:
                    raise AssertionError(f"{cell}: accepted duplicate definitions with {guard} only in the first")


@needs_klayout
def test_pad_connectivity_checks_case_equivalent_probes_as_one_net():
    pads = runpy.run_path(str(HERE / "pads/gen_pad_cells.py"))
    check_pad_cell = pads["check_pad_cell"]
    record = HERE / "pads/records/2026-12-11-t040844-b2863e7"
    with tempfile.TemporaryDirectory() as tmp:
        for cell, diode_y in (("pad_esd", 15.0), ("rx_term_pad", 30.0)):
            ly = kdb.Layout()
            ly.read(str(record / f"{cell}.gds"))
            top = ly.cell(cell)
            gds = str(pathlib.Path(tmp) / f"{cell}.gds")
            top.shapes(ly.layer(*M1)).insert(kdb.DBox(200, 200, 201, 201))
            ly.write(gds)
            names = [inst.cell.name for inst in top.each_inst()]
            blocks = [{"id": name.split("__", 1)[0], "placed_cell_name": name} for name in names]
            diode = pads["diode_points"](0.0, diode_y)
            probes = {"vdd": [], "vss": [], "padp": [(M2, *diode["pad_h"])]}
            netlist_nets = set(probes)
            split = {**probes, "PADP": [(M1, 200.5, 200.5)]}
            expect_refusal(lambda: check_pad_cell(gds, cell, split, blocks, netlist_nets),
                           f"{cell}: drawn metal does not match the net list:",
                           "padp: its 2 pins lie on 2 metal components")

            joined = {**probes, "PADP": [(M2, *diode["pad_l"])]}
            connectivity = check_pad_cell(gds, cell, joined, blocks, netlist_nets)["metal_connectivity"]
            assert connectivity["nets"]["padp"] == 2 and "PADP" not in connectivity["nets"]
            assert connectivity["components"] == 3


def test_parse_subckts_preserves_ports_and_tokens_on_continuation_lines():
    with tempfile.TemporaryDirectory() as tmp:
        fixture = pathlib.Path(tmp) / "continued.spice"
        fixture.write_text(".subckt cell a\n  +b\n+ c\nX1 a b\n+ c model\n+ m=1\n.ends\n")
        assert lc.parse_subckts(fixture) == {
            "cell": {"ports": ["a", "b", "c"], "devs": [["X1", "a", "b", "c", "model", "m=1"]]},
        }


@needs_klayout
def test_hbt_terminal_bridges_tie_every_column_and_refuse_another_block():
    """`klt gen bjt_array` (npn13G2) with hbt_terminal_bridges, at the pin: the
    bridges are one chain per terminal across every column's foundry pad, the
    emitter bars one Metal2 polygon, the ports as documented; and the same
    pads erased or another bbox claimed is refused."""
    import shutil
    if not shutil.which("klt"):
        print("SKIP test_hbt_terminal_bridges_tie_every_column_and_refuse_another_block: no klt on PATH (source scripts/env.sh)")
        return
    gen = lambda cols, gds, name: lc.run_klt(["klt", "gen", "bjt_array", "--pdk", "ihp-sg13g2", "--params",
                                              json.dumps({"flavor": "npn13G2", "rows": 1, "cols": cols, "dummy": 0,
                                                          "topology": "array", "add_collector_ring": False}),
                                              "--cell-name", name, "-o", gds, "--format", "json"])
    with tempfile.TemporaryDirectory() as tmp:
        gds = f"{tmp}/q.gds"
        rep = lc.hbt_terminal_bridges(gds, gen(4, gds, "q"), 4, north=(0, 2), south=(1,))
        assert [p["name"] for p in rep["ports"]] == ["C_W", "C_X", "E_W", "E_X", "B_W", "B_X", "C_N0", "C_N2", "B_S1"]
        assert rep["hbt_bridges"]["ports"] == [p["name"] for p in rep["ports"]]
        ly = kdb.Layout()
        ly.read(gds)
        top = ly.top_cell()
        region = lambda layer: kdb.Region(kdb.RecursiveShapeIterator(ly, top, ly.layer(*layer))).merged()
        m1, m2 = region(lc.L_M1), region(lc.L_M2)
        # one Metal2 polygon: the bridge over every emitter bar, the bars hanging below it
        assert m2.count() == 1 and m2.bbox() == kdb.Box(400, 2545, 32400, 4100)
        # Metal1: the C bridge with its two north stubs, the B bridge with its south stub, four emitter pads
        boxes = sorted(p.bbox().to_s() for p in m1.each())
        assert boxes == sorted(["(3000,2545;3700,4100)", "(11700,2545;12400,4100)", "(20400,2545;21100,4100)",
                                "(29100,2545;29800,4100)", "(400,-1200;32400,2390)", "(400,4260;32400,8310)"]), boxes
        um = lambda *v: kdb.Box(*(int(round(x * 1000)) for x in v))
        for box in ((2.425, 4.34, 4.275, 4.58), (2.375, 2.07, 4.325, 2.31)):   # the foundry C and B pads
            chains = [m1.interacting(kdb.Region(um(box[0] + lc.HBT_PITCH * k, box[1], box[2] + lc.HBT_PITCH * k, box[3])))
                      for k in range(4)]
            assert all(c.count() == 1 for c in chains), "a column's pad is not on one bridge"
            assert len({c.bbox().to_s() for c in chains}) == 1, "a column's pad is off the bridge"
        by_name = {p["name"]: p for p in rep["ports"]}
        for t, layer in (("C", lc.L_M1), ("E", lc.L_M2), ("B", lc.L_M1)):
            assert by_name[f"{t}_W"]["layer"] == {"layer": layer[0], "datatype": layer[1]}, t
        assert (by_name["C_N0"]["x_um"], by_name["C_N0"]["y_um"], by_name["C_N0"]["direction_deg"]) == (7.7, 8.11, 90)
        assert (by_name["B_S1"]["x_um"], by_name["B_S1"]["y_um"], by_name["B_S1"]["direction_deg"]) == (16.4, -1.0, 270)
        # a gap outside the block, a bbox that is not the pattern, a block without its pads
        try:
            lc.hbt_terminal_bridges(gds, gen(4, gds, "q"), 4, north=(3,))
        except ValueError as error:
            assert str(error) == "hbt_terminal_bridges: gap 3 outside a 4-column block", error
        else:
            raise AssertionError("a stub outside the block was drawn")
        rep = gen(4, gds, "q")
        rep["bbox_um"]["y1"] = 7.0
        expect_refusal(lambda: lc.hbt_terminal_bridges(gds, rep, 4), "hbt_terminal_bridges: block bbox ",
                       "is not the 4-column npn13G2 pattern [0, 0, 32.8, 7.11]")
        rep = gen(4, gds, "q")
        ly = kdb.Layout()
        ly.read(gds)
        ly.delete_layer(ly.layer(*lc.L_M1))
        ly.write(gds)
        expect_refusal(lambda: lc.hbt_terminal_bridges(gds, rep, 4), "hbt_terminal_bridges: column 1 has no C pad at ")


@needs_klayout
def test_routed_pfet_diffusions_have_implants_and_tied_wells():
    """Inspect the saved leaves, including the mux's two distinct NWell tubs."""
    for side, cells in (("tx", ("ffe_en", "mux2to1_cml", "tx_lvl_cml2cmos")), ("rx", ("lvl_cml2cmos",))):
        record = max((HERE / side / "records").iterdir())
        spice = lc.parse(HERE.parents[1] / "design" / side / "netlists" / f"{side}_top.spice")
        for name in cells:
            ly = kdb.Layout()
            ly.read(str(record / f"{name}.gds"))
            top = ly.cell(name)
            implants = lc._region(ly, top, lc.L_PSD)
            wells = lc._region(ly, top, lc.L_NWELL)
            taps = lc._region(ly, top, lc.L_NSD) & lc._region(ly, top, lc.L_ACTIV)
            tied_wells = wells.overlapping(taps)
            parts = {inst.cell.name.split("__", 1)[0]: inst for inst in top.each_inst()}
            for dev in spice[name]["devs"]:
                if dev["model"] != "sg13_lv_pmos":
                    continue
                inst = parts[dev["name"]]
                active = lc._region(ly, inst.cell, lc.L_ACTIV).transformed(inst.trans)
                assert not active.is_empty()
                gate = active & lc._region(ly, inst.cell, lc.L_POLY).transformed(inst.trans)
                assert gate.count() == int(dev["kv"].get("ng", 1)), (name, dev["name"], "fingers")
                assert (active.sized(round(0.18 / ly.dbu)) - implants).is_empty(), (name, dev["name"], "pSD.c")
                assert (gate.sized(round(0.30 / ly.dbu)) - implants).is_empty(), (name, dev["name"], "pSD.i")
                assert (active.sized(round(0.31 / ly.dbu)) - tied_wells).is_empty(), (name, dev["name"], "NWell")


@needs_klayout
def test_tie_straps_without_a_well_and_the_hbt_exclusion():
    """An HBT-only cell carries the substrate strap alone, and the tie count
    stays "straps drawn" with a foundry HBT's own full-cell pSD excluded --
    while an HBT inside a well is still refused."""
    with tempfile.TemporaryDirectory() as tmp:
        blocks, order = lc.default_tie_blocks(tmp, "c", well=False)
        assert [b["id"] for b in blocks] == order == ["TIE_VSS"]
        assert all(b["cell"]["gds_path"].endswith("tie_vss.gds") for b in blocks)
        blocks, order = lc.default_tie_blocks(tmp, "c")
        assert [b["id"] for b in blocks] == order == ["TIE_VDD", "TIE_VSS"]
    ly = kdb.Layout()
    ly.dbu = 0.001
    cell = ly.create_cell("c")
    lc.draw_tie_strap(ly, cell, "sub", 0.0, 0.0, 1.5, 2.5, "vss", "TAP")
    assert lc.assert_ties(ly, cell) == (1, 0)
    hbt = kdb.Box(10000, 0, 16700, 7110)
    for layer in (lc.L_ACTIV, lc.L_PSD):
        cell.shapes(ly.layer(*layer)).insert(hbt)
    assert lc.assert_ties(ly, cell) == (2, 0), "the foundry pSD reads as a tie unless excluded"
    assert lc.assert_ties(ly, cell, kdb.Region(hbt)) == (1, 0)
    cell.shapes(ly.layer(*lc.L_NWELL)).insert(hbt)
    expect_refusal(lambda: lc.assert_ties(ly, cell, kdb.Region(hbt)),
                   "substrate tie overlaps NWell (")
    well = ly.create_cell("w")
    lc.draw_tie_strap(ly, well, "well", 0.0, 0.0, 1.5, 3.0, "vdd", "TAP")
    assert lc.assert_ties(ly, well) == (0, 1)


@needs_klayout
def test_additional_substrate_straps():
    with tempfile.TemporaryDirectory() as tmp:
        blocks, order = lc.default_tie_blocks(tmp, "c", extra_substrate_ties=("TIE_VSS_1", "TIE_VSS_2"))
        assert [b["id"] for b in blocks] == order == ["TIE_VDD", "TIE_VSS", "TIE_VSS_1", "TIE_VSS_2"]
        assert len({b["cell"]["cell_name"] for b in blocks}) == len(blocks)
        assert len({b["cell"]["gds_path"] for b in blocks}) == len(blocks)
        for block in blocks[1:]:
            entry = block["cell"]
            ly = kdb.Layout()
            ly.read(entry["gds_path"])
            assert lc.assert_ties(ly, ly.cell(entry["cell_name"])) == (1, 0)
            assert entry["ports"] == blocks[1]["cell"]["ports"]


@needs_klayout
def test_substrate_strap_psd_encloses_its_activ_and_every_contact():
    """The foundry rule deck (IHP-Open-PDK v0.3.0 `run_drc.py`), which the
    curated deck's `clean` does not cover (issue #359): a substrate tie's pSD
    encloses its Activ by the pSD.c1 floor, 0.03 um -- what the foundry's own
    `ptap` draws -- and every Cont on it by the Cnt.g2 floor, 0.09 um. The
    overhang leaves the tie derivation (pSD on Activ) and the well tie, which
    draws no pSD, as they were."""
    ly = kdb.Layout()
    ly.dbu = 0.001
    for k, (x0, y0, w, h) in enumerate(((0.0, 0.0, 1.5, 2.5), (10.37, -4.24, 1.5, 2.5), (0.0, 0.0, 1.5, 4.0))):
        cell = ly.create_cell(f"sub_{k}")
        lc.draw_tie_strap(ly, cell, "sub", x0, y0, w, h, "vss", "TAP")
        region = lambda layer: kdb.Region(kdb.RecursiveShapeIterator(ly, cell, ly.layer(*layer))).merged()
        act, psd, conts = region(lc.L_ACTIV), region(lc.L_PSD), region(lc.L_CONT)
        assert act.count() == psd.count() == 1, (x0, y0, w, h)
        assert psd.bbox() == act.bbox().enlarged(30, 30), \
            f"pSD {psd.bbox()} is not the Activ box {act.bbox()} enlarged by 0.03 um"
        assert conts.count() > 1
        assert conts.inside(psd.sized(-90)).count() == conts.count(), "a Cont has under 0.09 um of pSD"
        assert conts.inside(act.sized(-70)).count() == conts.count(), "a Cont has under 0.07 um of Activ"
        assert lc.assert_ties(ly, cell) == (1, 0), "the overhang changed the tie derivation"
    well = ly.create_cell("w")
    lc.draw_tie_strap(ly, well, "well", 0.0, 0.0, 1.5, 3.0, "vdd", "TAP")
    region = lambda layer: kdb.Region(kdb.RecursiveShapeIterator(ly, well, ly.layer(*layer))).merged()
    act = region(lc.L_ACTIV)
    assert act.count() == region(lc.L_NSD).count() == region(lc.L_NWELL).count() == 1
    assert region(lc.L_PSD).is_empty()
    assert region(lc.L_NSD).bbox() == act.bbox()
    assert region(lc.L_NWELL).bbox() == act.bbox().enlarged(310, 310)


class _RowPlan:
    """The Plan.box / Plan.pin interface over fixed boxes and pins."""

    boxes = {"qn": (0.0, 0.0, 10.0, 8.0), "qt": (16.0004, 0.0, 26.0, 8.0), "qp": (32.0, 0.0, 42.0, 8.0)}
    pins = {("qn", "E_X"): [10.0, 1.0], ("qt", "C_W"): [17.0, 7.0], ("qt", "C_X"): [25.0, 7.5],
            ("qp", "E_W"): [32.0, 1.5], ("qt", "E_W"): [16.0, 2.0], ("re", "R0_A"): [18.0, -5.0]}

    def box(self, name):
        return self.boxes[name]

    def pin(self, name, port):
        return self.pins[name, port]


def test_hbt_row_emitter_nets_orders_the_legs_and_places_the_corridors():
    en, etn = lc.hbt_row_emitter_nets(_RowPlan(), "qn", "qt", "qp", "re", "e", "et")
    assert (en["net"], etn["net"]) == ("e", "et")
    assert en["layer_role"] == etn["layer_role"] == "metal2"
    assert en["pins"] == [["qn", "E_X"], ["qt", "C_W"], ["qt", "C_X"], ["qp", "E_W"]]
    assert en["legs"] == [
        {"a": ["qn", "E_X"], "b": ["qt", "C_W"], "waypoints_um": [[12.4, 1.0], [12.4, 7.0]]},
        {"a": ["qt", "C_W"], "b": ["qt", "C_X"], "layer_role": "metal"},
        {"a": ["qt", "C_X"], "b": ["qp", "E_W"], "waypoints_um": [[29.6, 7.5], [29.6, 1.5]]}]
    assert etn["pins"] == [["qt", "E_W"], ["re", "R0_A"]]
    assert etn["legs"] == [{"a": ["qt", "E_W"], "b": ["re", "R0_A"],
                            "waypoints_um": [[15.1, 2.0], [15.1, -5.0]]}]


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
