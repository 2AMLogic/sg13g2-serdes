#!/usr/bin/env python3
"""Generate verification/evidence-map.md, the T1 item 8 evidence table, from committed TX and RX records.

    python3 -I verification/gen_evidence_map.py            # rewrite the table
    python3 -I verification/gen_evidence_map.py --check    # exit 1 if the committed file differs

verification/evidence-map.json is the hand-curated declaration: every result trace names a committed
`klt sim` corner report pinned by sha256, a corner, the raw measurements it rests on, and the proposed
spec row or validation-plan gate it maps to. Each result is re-derived here from the raw report, never
from the declaration, so a value cannot be transcribed by hand.

An expected report that is absent is reported `missing`; one whose bytes are not the pinned ones, that
is not a corner report, or that lacks the declared corner or measurement is reported `incompatible`.
Either is printed and fails the run (exit 1) without rewriting the table. A comparable group whose
traces do not share one lane rate and one termination is rejected. An AC probe does not establish a
lane rate (its source must say `unknown`) and a DC analysis has none (`n/a`); both are read from the
committed `klt sim` request beside the deck the report names.

The spec is PROPOSED (issue #2, not ratified): every threshold in the table is provisional and the
coverage classes are not a signoff. Item 8 stays `unmet` in manifests/sg13g2-serdes.signoff.json.
"""
import hashlib
import json
import math
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
MAP = "verification/evidence-map.json"
OUT = "verification/evidence-map.md"
SPEC = "spec/target-spec.md"
PLAN = "spec/validation-plan.md"
COVERAGES = ("available", "partial", "failed", "missing")
SEVERITY = ("failed", "partial", "available", "missing")
DIRECTIONS = ("tx", "rx")
SCOPES = ("component", "end-to-end")
UNKNOWN = "unknown"
NOT_APPLICABLE = "n/a"
CTLE = "design/rx/netlists/ctle.spice"
CTLE_DECKS = {"sim/rx/pad_ac.sp", "sim/rx/r9_sdd11.sp", "sim/rx/ctle_ac.sp", "sim/rx/ctle_op.sp"}
OPS = {"identity": 1, "reciprocal": 1, "capacitance": 1, "difference": 2}
RECORD_REVISION = re.compile(r"^\d{8}-\d{6}-([0-9a-f]{7})(?:-|$)")
ROW = re.compile(r"^\| (R\d+) \| ([^|]+?) \| ([^|]+?) \| ([^|]+?) \|")
GATE = re.compile(r"^\| (G\d+) \| ([^|]+?) \| ([^|]+?) \|")


def fail(msg):
    sys.exit(f"{MAP}: {msg}")


def load_json(repo, rel):
    try:
        return json.loads((repo / rel).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        fail(f"cannot read {rel}: {exc}")


def table(text, pattern, rel):
    """Map each row ID to the cells captured after it by the pattern."""
    rows = {}
    for m in map(pattern.match, text.splitlines()):
        if m:
            rows[m.group(1)] = tuple(value.strip() for value in m.groups()[1:])
    if not rows:
        fail(f"no table rows matched in {rel}")
    return rows


def validate(dec, rows, gates):
    """The declaration against its own rules and the committed spec and plan."""
    if dec.get("schema_version") != 1:
        fail("schema_version must be 1")
    sources = {}
    for s in dec.get("sources", []):
        sid = s.get("id", "?")
        for k in ("id", "report", "sha256", "direction", "scope", "lane_rate", "termination", "basis"):
            if not s.get(k):
                fail(f"source {sid}: missing {k}")
        if sid in sources:
            fail(f"duplicate source id {sid}")
        if not re.fullmatch(r"[0-9a-f]{64}", s["sha256"]):
            fail(f"source {sid}: sha256 is not 64 hex digits")
        if s["direction"] not in DIRECTIONS:
            fail(f"source {sid}: direction {s['direction']!r} is not one of {DIRECTIONS}")
        if s["scope"] not in SCOPES:
            fail(f"source {sid}: scope {s['scope']!r} is not one of {SCOPES}")
        if s["report"].startswith("/") or ".." in s["report"].split("/"):
            fail(f"source {sid}: report {s['report']} is not a repository-relative path")
        sources[sid] = s
    traces = {}
    for t in dec.get("traces", []):
        tid = t.get("id", "?")
        if not t.get("id") or not t.get("why"):
            fail(f"trace {tid}: missing id or why")
        if tid in traces:
            fail(f"duplicate trace id {tid}")
        if t.get("source") not in sources:
            fail(f"trace {tid}: source {t.get('source')!r} is not declared")
        if not t.get("corner") or not t.get("metrics"):
            fail(f"trace {tid}: missing corner or metrics")
        if t.get("row") is None and t.get("gate") is None:
            fail(f"trace {tid}: maps to no spec row and no gate")
        if t.get("row") is not None and t["row"] not in rows:
            fail(f"trace {tid}: row {t['row']} is not in {SPEC}")
        if t.get("gate") is not None and t["gate"] not in gates:
            fail(f"trace {tid}: gate {t['gate']} is not in {PLAN}")
        if t.get("coverage") not in COVERAGES:
            fail(f"trace {tid}: coverage {t.get('coverage')!r} is not one of {COVERAGES}")
        op = t.get("derive", {})
        name = op.get("op", "identity")
        if name not in OPS:
            fail(f"trace {tid}: derive op {name!r} is not one of {tuple(OPS)}")
        if OPS[name] != len(t["metrics"]):
            fail(f"trace {tid}: derive op {name} needs {OPS[name]} metric(s), {len(t['metrics'])} declared")
        if name == "capacitance" and not op.get("freq_hz"):
            fail(f"trace {tid}: derive op capacitance needs freq_hz")
        if not t.get("unit"):
            fail(f"trace {tid}: missing unit")
        traces[tid] = t
    grouped = set()
    for g in dec.get("groups", []):
        gid = g.get("id", "?")
        if not g.get("id") or not g.get("label") or not g.get("traces"):
            fail(f"group {gid}: missing id, label or traces")
        if any(tid not in traces for tid in g["traces"]):
            fail(f"group {gid}: names a trace that is not declared")
        grouped.update(g["traces"])
    for tid in traces.keys() - grouped:
        fail(f"trace {tid}: in no comparable group, so its lane rate and termination are never checked")
    for g in dec.get("gaps", []):
        gid = g.get("id", "?")
        if not g.get("id") or not g.get("text"):
            fail(f"gap {gid}: missing id or text")
        for r in g.get("rows", []):
            if r not in rows:
                fail(f"gap {gid}: row {r} is not in {SPEC}")
        for gate in g.get("gates", []):
            if gate not in gates:
                fail(f"gap {gid}: gate {gate} is not in {PLAN}")
    return sources, traces


def read_report(repo, s):
    """The pinned bytes of one source, or why they cannot be used."""
    path = repo / s["report"]
    if not path.is_file():
        return {"input": "missing", "reason": f"{s['report']} is not in the checkout"}
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != s["sha256"]:
        return {"input": "incompatible",
                "reason": f"{s['report']} hashes to {digest}, not the pinned {s['sha256']}"}
    try:
        rep = json.loads(raw)
    except ValueError as exc:
        return {"input": "incompatible", "reason": f"{s['report']} is not JSON: {exc}"}
    if not isinstance(rep, dict) or not isinstance(rep.get("corners"), list) or "schema_version" not in rep:
        return {"input": "incompatible", "reason": f"{s['report']} is not a klt sim corner report"}
    return {"input": "ok", "report": rep}


def request_path(deck):
    return str(pathlib.PurePosixPath(deck).with_suffix(".request.json"))


def check_conditions(repo, s, rep):
    """Check the declared lane rate against the analysis requested for the recorded deck."""
    net = rep.get("netlist")
    if not isinstance(net, dict) or net.get("scope") != "repo" or not isinstance(net.get("path"), str):
        fail(f"source {s['id']}: {s['report']} must name a repository netlist")
    deck = pathlib.PurePosixPath(net["path"])
    if not deck.name or deck.is_absolute() or ".." in deck.parts:
        fail(f"source {s['id']}: invalid repository netlist path {net['path']!r}")
    if str(deck) in CTLE_DECKS:
        closure = (rep.get("environment") or {}).get("netlist_closure")
        if not isinstance(closure, list):
            fail(f"source {s['id']}: missing netlist closure for {deck}")
        for rel in (str(deck), CTLE):
            entries = [e.get("sha256") for e in closure if isinstance(e, dict)
                       and e.get("scope") == "repo" and e.get("path") == rel]
            path = repo / rel
            if not path.is_file() or entries != [hashlib.sha256(path.read_bytes()).hexdigest()]:
                fail(f"source {s['id']}: {s['report']} does not match the current {rel}")
    req = request_path(deck)
    try:
        kind = json.loads((repo / req).read_text(encoding="utf-8"))["analysis"]["kind"]
    except (ValueError, KeyError, TypeError, OSError) as exc:
        fail(f"source {s['id']}: cannot read analysis.kind from {req}: {exc}")
    if kind not in ("ac", "dc", "tran"):
        fail(f"source {s['id']}: unsupported analysis.kind {kind!r} in {req}")
    if kind == "ac" and s["lane_rate"] != UNKNOWN:
        fail(f"source {s['id']}: an AC probe ({req}) does not establish a lane rate; "
             f"lane_rate must be '{UNKNOWN}', not {s['lane_rate']!r}")
    if kind == "dc" and s["lane_rate"] != NOT_APPLICABLE:
        fail(f"source {s['id']}: a DC analysis ({req}) has no lane rate; "
             f"lane_rate must be '{NOT_APPLICABLE}', not {s['lane_rate']!r}")


def derive(t, values):
    op = t.get("derive", {})
    if any(v is None for v in values):
        return None
    if op.get("op") == "difference":
        v = values[0] - values[1]
    elif op.get("op") == "reciprocal":
        v = 1.0 / values[0]
    elif op.get("op") == "capacitance":
        v = -values[0] / (2 * math.pi * op["freq_hz"])
    else:
        v = values[0]
    return v * op.get("scale", 1.0)


def fmt(v):
    return f"{v:.6g}"


def measurement_text(m):
    if m.get("value") is None:
        return f"{m.get('name')}: no value ({m.get('status')})"
    return f"{m.get('name')} = {fmt(m['value'])} {m.get('unit', '')}".rstrip()


def limits_text(m, declared, t):
    """The limit the bench declared for a measurement and this corner's margin, in the trace's unit."""
    lim = declared.get(m.get("name"), m).get("limits")
    if not lim:
        return "no limit declared"
    linear = t.get("derive", {}).get("op", "identity") == "identity"
    scale = t.get("derive", {}).get("scale", 1.0) if linear else 1.0
    unit = t["unit"] if linear else m.get("unit", "")
    text = ", ".join(f"{k} {fmt(v * scale)} {unit}" for k, v in sorted(lim.items()))
    margin = m.get("margin")
    return f"limit {text}" + ("" if margin is None else f"; margin {fmt(margin * scale)} {unit}")


def unique(items):
    return " / ".join(dict.fromkeys(items))


def evaluate(s, t):
    """One trace re-derived from its source's raw report."""
    if s["_state"]["input"] != "ok":
        return {"input": s["_state"]["input"], "reason": s["_state"]["reason"]}
    rep = s["_state"]["report"]
    corner = next((c for c in rep["corners"] if c.get("corner_id") == t["corner"]), None)
    if corner is None:
        return {"input": "incompatible", "reason": f"corner {t['corner']} is not in {s['report']}"}
    found = {m.get("name"): m for m in corner.get("measurements", [])}
    absent = [n for n in t["metrics"] if n not in found]
    if absent:
        return {"input": "incompatible",
                "reason": f"measurement {absent[0]} at {t['corner']} is not in {s['report']}"}
    ms = [found[n] for n in t["metrics"]]
    declared = {m.get("name"): m for m in rep.get("measurements", [])}
    value = derive(t, [m.get("value") for m in ms])
    if (value is None) != (t["coverage"] == "missing"):
        fail(f"trace {t['id']}: records {'no value' if value is None else 'a value'} at {t['corner']}, "
             f"so its coverage must {'be' if value is None else 'not be'} 'missing'")
    temperature = corner.get("temperature_c")
    return {
        "input": "ok",
        "id": t["id"],
        "direction": s["direction"],
        "scope": s["scope"],
        "row": t.get("row"),
        "gate": t.get("gate"),
        "coverage": t["coverage"],
        "metric": "; ".join(measurement_text(m) for m in ms),
        "value": value,
        "result": "none" if value is None else f"{fmt(value)} {t['unit']}",
        "source_status": (
            f"report {rep.get('status')} ({rep.get('passed', 0)}/{rep.get('corner_count', 0)} corners); "
            f"corner {corner.get('status')}; measurement {unique(str(m.get('status')) for m in ms)}; "
            f"{unique(limits_text(m, declared, t) for m in ms)}"),
        "report": s["report"],
        "revision": (RECORD_REVISION.match(pathlib.PurePosixPath(s["report"]).parent.name)
                     or [None, UNKNOWN])[1],
        "deck_sha256": (rep.get("environment") or {}).get("netlist_sha256") or UNKNOWN,
        "corner": t["corner"],
        "process": str(corner.get("process", UNKNOWN)),
        "temperature": f"{fmt(temperature)} °C" if temperature is not None else UNKNOWN,
        "supply": ", ".join(f"{k} {fmt(v)} V" for k, v in (corner.get("supply_v") or {}).items())
                or UNKNOWN,
        "lane_rate": s["lane_rate"],
        "termination": s["termination"],
        "why": t["why"],
        "source": s["id"],
    }


def rollup(covers):
    """The worst class among a row's traces; a row with none is `missing`."""
    return next((c for c in SEVERITY if c in covers), "missing")


def build(repo):
    """The table as a dict: every trace with its input status, the rollups and the input problems."""
    dec = load_json(repo, MAP)
    rows = table((repo / SPEC).read_text(encoding="utf-8"), ROW, SPEC)
    gates = table((repo / PLAN).read_text(encoding="utf-8"), GATE, PLAN)
    sources, _ = validate(dec, rows, gates)
    for s in sources.values():
        s["_state"] = read_report(repo, s)
        if s["_state"]["input"] == "ok":
            check_conditions(repo, s, s["_state"]["report"])
    for g in dec["groups"]:
        for field in ("lane_rate", "termination"):
            values = {sources[traces_of(dec, tid)][field] for tid in g["traces"]}
            if len(values) > 1:
                fail(f"incomparable group {g['id']}: traces mix {field} values {sorted(values)}; "
                     "split the group or correct the sources")
    ev = {t["id"]: evaluate(sources[t["source"]], t) for t in dec["traces"]}
    ok = [e for e in ev.values() if e["input"] == "ok"]
    return {
        "declaration": dec,
        "rows": rows,
        "gates": gates,
        "traces": ev,
        "sources": {sid: s["_state"] for sid, s in sources.items()},
        "row_coverage": {r: rollup({e["coverage"] for e in ok if e["row"] == r}) for r in rows},
        "gate_coverage": {g: rollup({e["coverage"] for e in ok if e["gate"] == g}) for g in gates},
        "problems": [f"{e['input']}: trace {tid} ({e['reason']})" for tid, e in ev.items()
                     if e["input"] != "ok"],
    }


def traces_of(dec, tid):
    return next(t for t in dec["traces"] if t["id"] == tid)["source"]


def cell(text):
    return str(text).replace("|", "\\|")


def render(res):
    dec, ev = res["declaration"], res["traces"]
    by_id = {s["id"]: s for s in dec["sources"]}
    L = [
        "# T1 item 8 evidence map: TX and RX records against the proposed validation plan",
        "",
        f"Generated by `python3 -I verification/gen_evidence_map.py` from `{MAP}`; do not edit."
        " A clean checkout regenerates it with that one command, and CI fails when this file differs"
        " from its committed inputs.",
        "",
        "**Simulated, never measured, and not a signoff.** Every threshold below is the PROPOSED spec"
        " (`spec/target-spec.md`, issue #2, not ratified) and stays provisional. The sources are sizing"
        " and characterization benches: `pass` in a source status means a value was recorded and any"
        " limit the bench itself declared held. It is never a verdict against a ratified row. Item 8"
        " stays `unmet` in `manifests/sg13g2-serdes.signoff.json`.",
        "",
        "Coverage classifies what a trace establishes for its row or gate. The source result and its"
        " status are copied from the raw report and never follow from coverage.",
        "",
        "| Class | Meaning |",
        "|---|---|",
        "| `available` | The evidence the row's verification method asks for, over the row's corners, with limits |",
        "| `partial` | The result meets the proposed fallback but misses the target, or the trace"
        " gives incomplete evidence without establishing a violation of an applicable row limit |",
        "| `failed` | The recorded result falls outside the row's applicable numeric fallback or"
        " violates an explicit limit for the simulated device |",
        "| `missing` | No value at the traced corner, or no trace for the row |",
        "",
        "`unknown` marks a condition the source cannot establish and `n/a` one that does not apply."
        " A revision is the short commit in the record directory name (`sim/tools/record-dir.sh`).",
        "",
        "## Result traces",
        "",
        "| Trace | Dir | Scope | Row | Gate | Coverage | Source result (raw report) | Result |"
        " Source status | Report | Revision | Corner | Process | T | Supply | Termination | Lane rate |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for t in dec["traces"]:
        e = ev[t["id"]]
        if e["input"] != "ok":
            L.append("| " + " | ".join(cell(x) for x in (
                t["id"], by_id[t["source"]]["direction"], by_id[t["source"]]["scope"],
                t.get("row") or "—", t.get("gate") or "—", "", "", f"**{e['input']}**",
                e["reason"], by_id[t["source"]]["report"], "", "", "", "", "", "", "")) + " |")
            continue
        L.append("| " + " | ".join(cell(x) for x in (
            e["id"], e["direction"], e["scope"], e["row"] or "—", e["gate"] or "—", e["coverage"],
            e["metric"], e["result"], e["source_status"], e["report"], e["revision"], e["corner"],
            e["process"], e["temperature"], e["supply"], e["termination"], e["lane_rate"])) + " |")
    L += ["", "Why each trace carries its coverage class:", ""]
    L += [f"- `{t['id']}` ({t['coverage']}): {t['why']}" for t in dec["traces"]]
    L += [
        "",
        "## Inputs",
        "",
        "Each report is pinned by the sha256 of its committed bytes. The deck hash is the one the"
        " report recorded for the run; it, not the revision, binds a result to the circuit it ran.",
        "",
        "| Source | Direction | Report | Pinned sha256 | Deck sha256 as recorded | Report status |",
        "|---|---|---|---|---|---|",
    ]
    for s in dec["sources"]:
        st = res["sources"][s["id"]]
        if st["input"] == "ok":
            rep = st["report"]
            status = f"{rep.get('status')} ({rep.get('passed', 0)}/{rep.get('corner_count', 0)} corners)"
            deck = (rep.get("environment") or {}).get("netlist_sha256") or UNKNOWN
        else:
            status, deck = f"**{st['input']}**: {st['reason']}", "—"
        L.append("| " + " | ".join(cell(x) for x in (
            s["id"], s["direction"], s["report"], s["sha256"], deck, status)) + " |")
    L += ["", "Stimulus and conditions of each source, as its deck and request state them:", ""]
    L += [f"- `{s['id']}`: lane rate {s['lane_rate']}; termination {s['termination']}. {s['basis']}"
          for s in dec["sources"]]
    L += [
        "",
        "## Comparable groups",
        "",
        "A result range is printed only across traces that share one lane rate and one termination.",
        "",
        "| Group | Traces | Lane rate | Termination | Result range |",
        "|---|---|---|---|---|",
    ]
    for g in dec["groups"]:
        members = [ev[tid] for tid in g["traces"]]
        src = by_id[traces_of(dec, g["traces"][0])]
        units = {t["unit"] for t in dec["traces"] if t["id"] in g["traces"]}
        vals = sorted(m["value"] for m in members if m.get("value") is not None)
        if any(m["input"] != "ok" for m in members):
            span = "not comparable: an input is missing or incompatible"
        elif len(units) != 1 or not vals:
            span = "none recorded"
        elif len(vals) == 1:
            span = f"{fmt(vals[0])} {units.pop()}"
        else:
            span = f"{fmt(vals[0])} to {fmt(vals[-1])} {units.pop()}"
        L.append("| " + " | ".join(cell(x) for x in (
            f"{g['label']} (`{g['id']}`)", ", ".join(g["traces"]), src["lane_rate"],
            src["termination"], span)) + " |")
    L += [
        "",
        "## Coverage by proposed spec row",
        "",
        "Targets and fallbacks are quoted from the proposed parameter table. Both are provisional. A row"
        " with no trace is `missing` from this table, whether or not a bench exists for it.",
        "",
        "| Row | Parameter | Proposed target | Proposed fallback | Coverage | Traces |",
        "|---|---|---|---|---|---|",
    ]
    for r, (name, target, fallback) in res["rows"].items():
        ids = sorted(t["id"] for t in dec["traces"] if t.get("row") == r)
        labels = [f"{tid} (failed, {ev[tid]['result']})" if ev[tid].get("coverage") == "failed" else tid
                  for tid in ids]
        L.append(f"| {r} | {cell(name)} | {cell(target)} | {cell(fallback)} | {res['row_coverage'][r]} |"
                 f" {', '.join(labels) or 'none'} |")
    L += [
        "",
        "## Coverage by validation-plan gate",
        "",
        "| Gate | Question | Coverage | Traces |",
        "|---|---|---|---|",
    ]
    for g, (question, _evidence) in res["gates"].items():
        ids = sorted(t["id"] for t in dec["traces"] if t.get("gate") == g)
        L.append(f"| {g} | {cell(question)} | {res['gate_coverage'][g]} | {', '.join(ids) or 'none'} |")
    L += ["", "## Remaining item 8 gaps", ""]
    for g in dec["gaps"]:
        where = ", ".join(g.get("rows", []) + g.get("gates", [])) or "whole table"
        L.append(f"- **{g['id']}** ({where}): {g['text']}")
    L.append("")
    return "\n".join(L)


def main(argv, repo=REPO):
    res = build(repo)
    if res["problems"]:
        for p in res["problems"]:
            print(f"::error file={MAP}::evidence map input {p}", file=sys.stderr)
        print(f"::error::{OUT} was not rewritten: {len(res['problems'])} input(s) missing or incompatible",
              file=sys.stderr)
        return 1
    text = render(res)
    out = repo / OUT
    if "--check" in argv:
        if out.is_file() and out.read_text(encoding="utf-8") == text:
            print(f"evidence map: {OUT} matches {MAP} and its {len(res['declaration']['sources'])} pinned report(s)")
            return 0
        print(f"::error file={OUT}::differs from its committed inputs"
              " (regenerate: python3 -I verification/gen_evidence_map.py)", file=sys.stderr)
        return 1
    out.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
