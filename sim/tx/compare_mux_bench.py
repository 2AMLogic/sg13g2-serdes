"""Per-corner comparison of two sim/tx/records/<id>-mos/ mux benches (issue #249).

    python3 -I sim/tx/compare_mux_bench.py OLD_RECORD NEW_RECORD

Writes NEW_RECORD/compare-vs-<OLD_RECORD name>.md: the tx_mos_mux2to1_cml corner
table old / new for the bench grades (status, differential extrema, the fixed
+-30 mV edge times, both R3 collector cards, reverse Vbe, Idd), the status
counts, the low-supply corners of issue #336, and every corner whose status or a
graded figure regressed from OLD to NEW. Simulated, not measured.
"""
import json
import pathlib
import sys

old_dir, new_dir = (pathlib.Path(a) for a in sys.argv[1:3])
DECK = "tx_mos_mux2to1_cml"
CEIL, REV = 1.32, 1.0
SWING_DROP = 0.05     # a differential swing that fell by more than this fraction
EDGE_GROWTH = 5e-12   # a +-30 mV edge time that grew by more than this, where both exist
COLD = "ss_wcs/1.080V/-40C"   # the issue #336 corner; its 27 C sibling errored the same way


def load(d):
    rep = json.loads((d / f"{DECK}.report.json").read_text())
    return rep, {k["corner_id"]: k for k in rep["corners"]}


def v(k, n):
    for m in k.get("measurements", []):
        if m["name"] == n:
            return m.get("value")
    return None


def f(x, scale=1.0, nd=4):
    return "n/a" if x is None else f"{x * scale:.{nd}g}"


orep, oc = load(old_dir)
nrep, nc = load(new_dir)
ids = sorted(set(oc) | set(nc))
rows, regs, improved = [], [], []
for cid in ids:
    o, n = oc.get(cid), nc.get(cid)
    if o is None or n is None:
        regs.append(f"- {cid}: present in {'old' if n is None else 'new'} only")
        continue
    os_, ns = o["status"], n["status"]
    rank = {"pass": 0, "fail": 1, "error": 2, "inconclusive": 3}
    notes = []
    if rank.get(ns, 9) > rank.get(os_, 9):
        notes.append(f"status {os_} -> {ns}")
    oswing = None if None in (v(o, "out_diff_max"), v(o, "out_diff_min")) else v(o, "out_diff_max") - v(o, "out_diff_min")
    nswing = None if None in (v(n, "out_diff_max"), v(n, "out_diff_min")) else v(n, "out_diff_max") - v(n, "out_diff_min")
    if oswing and nswing is not None and nswing < oswing * (1 - SWING_DROP):
        notes.append(f"swing {oswing * 1e3:.1f} -> {nswing * 1e3:.1f} mV")
    for e in ("rise_pm30mv_s", "fall_pm30mv_s"):
        ov, nv = v(o, e), v(n, e)
        if ov is not None and nv is not None and ov > 0 and nv > ov + EDGE_GROWTH:
            notes.append(f"{e[:4]} {ov * 1e12:.1f} -> {nv * 1e12:.1f} ps")
    if notes:
        (regs if rank.get(ns, 9) >= rank.get(os_, 9) else improved).append(f"- {cid}: " + "; ".join(notes))
    elif rank.get(ns, 9) < rank.get(os_, 9):
        improved.append(f"- {cid}: status {os_} -> {ns}")
    rows.append(f"| {cid} | {os_} / {ns} | {f(v(o, 'out_diff_max'))} / {f(v(n, 'out_diff_max'))} | "
                f"{f(v(o, 'out_diff_min'))} / {f(v(n, 'out_diff_min'))} | "
                f"{f(v(o, 'rise_pm30mv_s'), 1e12)} / {f(v(n, 'rise_pm30mv_s'), 1e12)} | "
                f"{f(v(o, 'fall_pm30mv_s'), 1e12)} / {f(v(n, 'fall_pm30mv_s'), 1e12)} | "
                f"{f(v(o, 'vc_max_mux_outp'), 1, 5)} / {f(v(n, 'vc_max_mux_outp'), 1, 5)} | "
                f"{f(v(o, 'vc_max_mux_outn'), 1, 5)} / {f(v(n, 'vc_max_mux_outn'), 1, 5)} | "
                f"{f(v(o, 'sq_a_max'), 1, 3)} / {f(v(n, 'sq_a_max'), 1, 3)} | "
                f"{f(v(o, 'idd_avg'), 1e3)} / {f(v(n, 'idd_avg'), 1e3)} |")


def counts(rep):
    return {s: sum(1 for k in rep["corners"] if k["status"] == s) for s in ("pass", "fail", "error", "inconclusive")}


def rem(rep):
    r = rep["environment"].get("remote") or {}
    return f"client klt {r.get('client_klt_version')}, runner klt {r.get('runner_klt_version')}, job `{r.get('job_id')}`"


def worst(cs, name, limit):
    vs = [(v(k, name), cid) for cid, k in cs.items() if v(k, name) is not None]
    if not vs:
        return "- n/a"
    x, cid = max(vs, key=lambda t: t[0])
    return f"{x:.4f} V at {cid} ({(limit - x) * 1e3:+.2f} mV to the limit)"


def r3fails(cs):
    out = []
    for cid in sorted(cs):
        bad = [n for n in ("vc_max_mux_outp", "vc_max_mux_outn") if (v(cs[cid], n) or 0) > CEIL]
        if bad:
            out.append(f"{cid} ({', '.join(f'{v(cs[cid], n):.4f}' for n in bad)})")
    return out


L = [f"# mux2to1_cml bench comparison: `{old_dir.name}` -> `{new_dir.name}`", "",
     f"Old = `{old_dir.name}` (the production cell before the `Cvlm` load-return bypass, issue #249); "
     f"new = `{new_dir.name}`. Same `tx_mos_mux2to1_cml` bench: ideal 0.4 Vpp-per-side 5 GHz clock, "
     "A held 1 / B held 0, the production predriver load with 20 fF per predriver output, 6-10 ns window, "
     "5 process pairings x 3 supplies x 3 temperatures. The deck differs by the one `XCvlm` line "
     "(see the two decks' staged `environment.netlist_sha256`). Simulated, not measured; "
     "sizing evidence, no `spec/` row is graded here.", "",
     "- old: " + rem(orep) + "; netlist_sha256 `" + str(orep["environment"].get("netlist_sha256")) + "`",
     "- new: " + rem(nrep) + "; netlist_sha256 `" + str(nrep["environment"].get("netlist_sha256")) + "`", "",
     "## Status counts (45 corners)", "",
     f"- old: {counts(orep)}; R3 collector cards over 1.32 V in **{len(r3fails(oc))}** corners",
     f"- new: {counts(nrep)}; R3 collector cards over 1.32 V in **{len(r3fails(nc))}** corners", ""]
for label, cs in (("old", oc), ("new", nc)):
    fl = r3fails(cs)
    if fl:
        L += [f"- {label} corners over R3: " + "; ".join(fl)]
L += ["", "## Worst node stress", "",
      "| check | limit (V) | old | new |", "|---|---:|---|---|"]
for n in ("vc_max_mux_outp", "vc_max_mux_outn"):
    L.append(f"| {n} | {CEIL} | {worst(oc, n, CEIL)} | {worst(nc, n, CEIL)} |")
for n in sorted(m["name"] for m in nrep["corners"][0].get("measurements", []) if m["name"].startswith("vbe_rev_max_")):
    L.append(f"| {n} | {REV} | {worst(oc, n, REV)} | {worst(nc, n, REV)} |")
L += ["", "## The issue #336 low-supply switching miss", "",
      "The bench grades rise/fall between fixed +-30 mV differential crossings. Where the output "
      "never reaches them the corner is an `error` (both thresholds not crossed) or carries "
      "near-zero swing. Those are the baseline misses; a new one would be a regression.", "",
      "| corner | old status | new status | old out max/min (V) | new out max/min (V) | old sq_a hi (V) | new sq_a hi (V) |",
      "|---|---|---|---|---|---|---|"]
for cid in sorted(set(oc) | set(nc)):
    if "/1.080V/" not in cid:
        continue
    o, n = oc.get(cid), nc.get(cid)
    if o is None or n is None:
        continue
    osw = (v(o, "out_diff_max") or 0) - (v(o, "out_diff_min") or 0)
    nsw = (v(n, "out_diff_max") or 0) - (v(n, "out_diff_min") or 0)
    if o["status"] == "error" or n["status"] == "error" or osw < 0.12 or nsw < 0.12:
        L.append(f"| {cid} | {o['status']} | {n['status']} | {f(v(o, 'out_diff_max'))} / {f(v(o, 'out_diff_min'))} | "
                 f"{f(v(n, 'out_diff_max'))} / {f(v(n, 'out_diff_min'))} | {f(v(o, 'sq_a_max'), 1, 3)} | {f(v(n, 'sq_a_max'), 1, 3)} |")
L += ["", "## Regressions and improvements", "",
      f"A regression is a worse status, a differential swing down by more than {SWING_DROP:.0%}, or a "
      f"+-30 mV edge time up by more than {EDGE_GROWTH * 1e12:.0f} ps where both exist.", "",
      f"- regressions ({len(regs)}):", *(regs or ["  - none"]),
      f"- improvements ({len(improved)}):", *(improved or ["  - none"]), "",
      "## Per corner (old / new)", "",
      "| corner | status | out max (V) | out min (V) | rise (ps) | fall (ps) | vc outp (V) | vc outn (V) | sq_a hi (V) | Idd (mA) |",
      "|---|---|---|---|---|---|---|---|---|---|",
      *rows, ""]
outp = new_dir / f"compare-vs-{old_dir.name}.md"
outp.write_text("\n".join(L))
print(f"compare_mux_bench.py: wrote {outp}; regressions {len(regs)}, improvements {len(improved)}")
