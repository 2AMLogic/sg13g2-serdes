#!/usr/bin/env python3
"""Validation tests for layout_common.scrub_host_paths (issue #289) and
layout_common.assert_plan_followed (the explicit route-plan gate, issue #127).

    python3 -I layout/analog/test_layout_common.py

The RX, TX and pad generators all hand their output tree to that one rewrite,
so the rewrite tests run it on a throwaway output tree inside a scratch
checkout (layout_common.REPO is swapped for the scratch root): no committed
record is touched. The route-plan tests replay committed compose requests and
responses read-only and perturb them in memory only.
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

HERE = pathlib.Path(__file__).resolve().parent
GENERATORS = ["rx/gen_rx_cells.py", "tx/gen_tx_core.py", "pads/gen_pad_cells.py"]
PR_GDS = "ihp-sg13g2/libs.ref/sg13g2_pr/gds/sg13g2_pr.gds"
NETLIST = "design/tx/netlists/tx_top.spice"
CACHE = ".cache/pdk/other-pdk/x.gds"             # a checkout path that no PDK_ROOT covers
RELEASE = ".cache/pdk/IHP-Open-PDK-0.3.0"        # where scripts/setup-env.sh puts the PDK
OUT_REL = "layout/analog/pads/records/2038-01-19-abc1234"
ENV = object()                                   # pdk_root=ENV: called without it, so $PDK_ROOT is read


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


PFET = {"bbox_um": {"x0": -0.15, "y0": -0.15, "x1": 1.24, "y1": 2.07},
        "ports": [{"name": "U0_G", "x_um": 0.545, "y_um": 1.71, "width_um": 0.42, "direction_deg": 90},
                  {"name": "U0_D", "x_um": 0.88, "y_um": 0.5, "width_um": 1.0, "direction_deg": 0}]}


def test_oriented_pin_and_bbox():
    """A block the plan mirrors or rotates (gen-compose `blocks[].orientation`)
    has its ports and bbox flipped about its own local origin before the
    placement origin translates them; the port keeps facing out of the block.
    The pfet is `klt gen mos_array`'s own report (w=1u, l=0.13u)."""
    reports, origins = {"XMP": PFET}, {"XMP": {"x": 4.0, "y": 4.69}}
    pin = lambda o: lc.composed_pin("XMP", "U0_G", reports, origins, o)
    box = lambda o: lc.bbox_um(PFET, origins["XMP"], o)
    assert pin("none") == {"x": 4.545, "y": 6.4, "width": 0.42, "dir": 90}
    assert box("none") == (3.85, 4.54, 5.24, 6.76)
    assert pin("mirror_y") == {"x": 4.545, "y": 2.98, "width": 0.42, "dir": 270}
    assert box("mirror_y") == (3.85, 2.62, 5.24, 4.84)
    assert lc.composed_pin("XMP", "U0_D", reports, origins, "mirror_x")["dir"] == 180
    assert box("mirror_x") == (2.76, 4.54, 4.15, 6.76)
    assert pin("rotate_180") == {"x": 3.455, "y": 2.98, "width": 0.42, "dir": 270}
    assert box("rotate_180") == (2.76, 2.62, 4.15, 4.84)
    assert lc.composed_pin("XMP", "U0_G", reports, origins) == pin("none")
    assert lc.bbox_um(PFET, origins["XMP"]) == box("none")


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
                      ("rx", "lvl_cml2cmos", "2026-11-23-9f3e17c")]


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


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
