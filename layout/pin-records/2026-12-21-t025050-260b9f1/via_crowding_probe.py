#!/usr/bin/env python3
"""npn13G2 via-crowding probe (issue #194): does `klt gen-compose` reject a
via drop that lands inside the PDK cell's own via array, at a given klt?

Usage: via_crowding_probe.py OUTDIR -- <klt command>...
       via_crowding_probe.py --summary RECDIR
Run the first form once per klt, into RECDIR/<label>/, with PATH carrying
the klt to probe (the repo `.venv/bin` after `source scripts/env.sh`, or a
throwaway `uvx --from klayout-tools==X.Y.Z` command); --summary digests every
child directory that holds a provenance.json.

The case is upstream 2AMLogic/klayout-tools#5398 / PR #5399's real-PDK
reproduction: one 1 x 2 `npn13G2` `bjt_array` block (`klt gen bjt_array`) and
one net, `N`, from `Q1_E` to `Q2_E` on metal2. Each emitter port is a Metal1
pad inside the foundry cell's own Via1 array, so a metal2 route onto it has
to drop a via1 cut beside the cell's own cuts.

Writes into OUTDIR: commands.txt (every command line run), klt-version.txt,
the block GDS and generator report, the compose request, the compose response
and exit code, the composed GDS when one was written, and on it the
curated-deck DRC request and report; provenance.json digests the run.
Claims nothing beyond what those reports say.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

PDK = "ihp-sg13g2"


def sha256(path):
    return "sha256:" + hashlib.sha256(open(path, "rb").read()).hexdigest()


def run(out, log, cmd, cwd=None):
    """Run cmd; append it to commands.txt with the output directory written
    as `.`; return (rc, stdout, stderr)."""
    with open(os.path.join(out, "commands.txt"), "a") as f:
        shown = " ".join(a.replace(out + os.sep, "./") for a in cmd)
        f.write(shown + ("\n" if cwd is None else "   (cwd .)\n"))
    r = subprocess.run(cmd, check=False, capture_output=True, text=True, cwd=cwd)
    return r.returncode, r.stdout, r.stderr


def run_json(out, log, stem, cmd, cwd=None):
    """Run a klt verb that prints JSON; keep the response as <stem>.json (or
    the raw streams when stdout is not JSON) and the exit code. Returns
    (rc, parsed response or None, stderr)."""
    rc, so, se = run(out, log, cmd, cwd)
    try:
        data = json.loads(so)
    except json.JSONDecodeError:
        data = None
    if data is None:
        open(os.path.join(out, stem + ".stdout.txt"), "w").write(so)
    if se:
        open(os.path.join(out, stem + ".stderr.txt"), "w").write(se)
    open(os.path.join(out, stem + ".exitcode"), "w").write(f"{rc}\n")
    if data is not None:
        json.dump(data, open(os.path.join(out, stem + ".json"), "w"), indent=1)
    return rc, data, se


def probe(out, klt):
    os.makedirs(out, exist_ok=True)
    log = os.path.join(out, "commands.txt")
    open(log, "w").close()
    _, ver, _ = run(out, log, klt + ["--version"])
    open(os.path.join(out, "klt-version.txt"), "w").write(ver)
    gds = os.path.join(out, "q.gds")
    params = json.dumps({"flavor": "npn13G2", "rows": 1, "cols": 2})
    gen_rc, block, gen_se = run_json(out, log, "block.report", klt + [
        "gen", "bjt_array", "--pdk", PDK, "--params", params,
        "--cell-name", "probe_Q", "-o", gds, "--format", "json"])
    if block is None:
        sys.exit(f"gen bjt_array gave no JSON report (exit {gen_rc}):\n{gen_se}")
    block["gds_path"] = gds
    req = {"schema": "klt.gen_compose.request/1", "pdk": {"variant": PDK},
           "blocks": [{"id": "a", "generator_report": block}],
           "placement": {"strategy": "row", "order": ["a"], "spacing_um": 1.0},
           "connectivity": [{"net": "N", "pins": [{"block": "a", "port": "Q1_E"},
                                                  {"block": "a", "port": "Q2_E"}]}],
           "routing": {"layer_role": "metal2", "width_um": 0.3},
           "options": {"cell_name": "hbt_top", "output": os.path.join(out, "c.gds")}}
    rp = os.path.join(out, "compose.request.json")
    json.dump(req, open(rp, "w"), indent=1)
    compose_rc, _, _ = run_json(out, log, "compose.response", klt + ["gen-compose", rp, "--format", "json"])
    drc_rc, drc = None, None
    composed = os.path.exists(os.path.join(out, "c.gds"))
    if composed:
        json.dump({"schema": "klt.drc.request/1", "deck": "sg13g2", "engine": "curated",
                   "file": "c.gds", "top": "hbt_top"},
                  open(os.path.join(out, "drc.request.json"), "w"), indent=1)
        drc_rc, drc, _ = run_json(out, log, "drc.report", klt + ["drc", "drc.request.json", "--format", "json"], cwd=out)
    p = (drc or {}).get("provenance", {})
    prov = {
        "probe": "npn13G2 via crowding: one 1x2 bjt_array block, net N Q1_E-Q2_E on metal2 (klayout-tools#5399 reproduction)",
        "klt_command": klt,
        "klt_resolved_path": shutil.which(klt[0]) if klt[0] == "klt" else None,
        "klt_version": ver.strip(),
        "gen_exitcode": gen_rc,
        "compose_exitcode": compose_rc,
        "composed_gds_written": composed,
        "drc_exitcode": drc_rc,
        "block": {"bbox_um": block.get("bbox_um"), "device_count": block.get("device_count"),
                  "ports": [q["name"] for q in block.get("ports", [])]},
        "klt_git_commit": p.get("klt_git_commit"),
        "klayout_version": p.get("klayout_version"),
        "klayout_version_mismatch": p.get("klayout_version_mismatch"),
        "deck_content_hash": (p.get("deck") or {}).get("content_hash"),
        "files": {n: sha256(os.path.join(out, n)) for n in sorted(os.listdir(out))
                  if n.endswith((".gds",)) or n in ("compose.request.json", "compose.response.json")},
    }
    json.dump(prov, open(os.path.join(out, "provenance.json"), "w"), indent=1)


def via1_cuts(path, top=None):
    """Sorted Via1 cut boxes (nm) of a GDS top cell, flattened."""
    import klayout.db as kdb
    ly = kdb.Layout()
    ly.read(path)
    tc = ly.cell(top) if top else ly.top_cell()
    reg = kdb.Region(kdb.RecursiveShapeIterator(ly, tc, ly.layer(19, 0))).merged()
    return sorted((p.bbox().left, p.bbox().bottom, p.bbox().right, p.bbox().top) for p in reg.each())


def summary(rec):
    """Digest of every run under rec: what the composer did with net N and
    what the curated deck says about the result."""
    out = {"probe": "npn13G2 via crowding, 1x2 bjt_array, net N Q1_E-Q2_E on metal2 (klayout-tools#5399 reproduction)",
           "runs": {}}
    block_cuts = None
    for label in sorted(d for d in os.listdir(rec) if os.path.isdir(os.path.join(rec, d))):
        d = os.path.join(rec, label)
        if not os.path.exists(os.path.join(d, "provenance.json")):
            continue
        if block_cuts is None:
            block_cuts = via1_cuts(os.path.join(d, "q.gds"))
        readback = {"block_via1_cuts": len(block_cuts)}
        cp = os.path.join(d, "c.gds")
        if os.path.exists(cp):
            composed = via1_cuts(cp, "hbt_top")
            readback["composed_via1_cuts"] = len(composed)
            readback["composed_cuts_outside_block_nm"] = [list(b) for b in composed if b not in block_cuts]
        prov = json.load(open(os.path.join(d, "provenance.json")))
        res = json.load(open(os.path.join(d, "compose.response.json")))
        by_rule, by_cell = {}, {}
        drc_status, drc_count, drc_hash = None, None, None
        dp = os.path.join(d, "drc.report.json")
        if os.path.exists(dp):
            drc = json.load(open(dp))
            drc_status, drc_count = drc.get("status"), drc.get("violation_count")
            drc_hash = (drc.get("provenance", {}).get("input") or {}).get("content_hash")
            for v in drc.get("violations", []):
                by_rule[v.get("rule")] = by_rule.get(v.get("rule"), 0) + 1
                k = f"{v.get('rule')} [{v.get('source_cell')}]"
                by_cell[k] = by_cell.get(k, 0) + 1
        legs = []
        for n in res.get("nets", []):
            for lg in n.get("legs", []):
                legs.append({"net": n.get("net"), "routed": bool(lg.get("routed")),
                             "reason": lg.get("reason")})
        out["runs"][label] = {
            "klt_version": prov.get("klt_version"), "klt_git_commit": prov.get("klt_git_commit"),
            "klayout_version": prov.get("klayout_version"),
            "gen_exitcode": prov.get("gen_exitcode"), "compose_exitcode": prov.get("compose_exitcode"),
            "unrouted_nets": res.get("unrouted_nets"),
            "net_N_routed": next((bool(n.get("routed")) for n in res.get("nets", []) if n.get("net") == "N"), None),
            "legs": legs,
            "composed_gds_written": prov.get("composed_gds_written"),
            "drc_status": drc_status, "drc_violation_count": drc_count,
            "drc_by_rule": by_rule, "drc_by_rule_and_source_cell": by_cell,
            "deck_content_hash": prov.get("deck_content_hash"),
            "layout_content_hash": drc_hash,
            "via1_readback": readback,
        }
    json.dump(out, open(os.path.join(rec, "summary.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--summary":
        summary(os.path.abspath(sys.argv[2]))
    elif len(sys.argv) >= 4 and sys.argv[2] == "--":
        probe(os.path.abspath(sys.argv[1]), sys.argv[3:])
    else:
        sys.exit(__doc__)
