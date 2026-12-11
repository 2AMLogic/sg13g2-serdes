#!/usr/bin/env python3
"""Map every multi-label extracted net in a foundry LVS report to the
schematic net(s) it can belong to.

Usage: python3 -I check_merged_groups.py REPORT.json [REFERENCE.cir]

The reference netlist is flattened. Each flat schematic net carries the set of
local names it has at every hierarchy level (subcircuit port and internal
names, plus the top-level port name). A layout group (labels joined by ',' or
'|') is *consistent* when at least one flat net carries every label. A group
with no such net joins two schematic nets and is reported as UNINTENDED.
The check is necessary, not sufficient: label names repeat across instances.
Exit status: 0 all groups consistent, 1 at least one UNINTENDED group.
"""
import json
import sys
from collections import defaultdict

ref = sys.argv[2] if len(sys.argv) > 2 else "serdes_analog_top.cir"
subckts, cur = {}, None
for raw in open(ref):
    line = raw.strip()
    if not line or line.startswith("*"):
        continue
    tok = line.split()
    if tok[0].lower() == ".subckt":
        cur = (tok[1], [t for t in tok[2:] if "=" not in t], [])
        subckts[tok[1]] = cur
    elif tok[0].lower() == ".ends":
        cur = None
    elif cur and not tok[0].startswith("."):
        cur[2].append(tok)

parent = {}


def find(a):
    parent.setdefault(a, a)
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a


def union(a, b):
    parent[find(a)] = find(b)


def nodes_of(tok):
    """Return (nodes, subckt-name-or-None) for an element line."""
    kind = tok[0][0].upper()
    if kind == "X":
        body = [t for t in tok[1:] if "=" not in t]
        return body[:-1], body[-1]
    n = {"R": 2, "C": 2, "D": 2, "Q": 4, "M": 4}[kind]
    return tok[1 : 1 + n], None


def walk(name, path, ports):
    _, formal, body = subckts[name]
    local = lambda n: (path, n)
    for f, a in zip(formal, ports):
        union(local(f), a)
    for tok in body:
        nodes, sub = nodes_of(tok)
        for n in nodes:
            find(local(n))
        if sub in subckts:
            walk(sub, path + "/" + tok[0], [local(n) for n in nodes])


top = "serdes_analog_top"
walk(top, "", [("", f) for f in subckts[top][1]])
aliases = defaultdict(set)
for (path, name) in list(parent):
    aliases[find((path, name))].add(name.lower())

report = json.load(open(sys.argv[1]))
groups = set()
for m in report["mismatches"]:
    if m["category"] == "net.unmatched" and "," in (m["net"]["layout"] or ""):
        groups.add(m["net"]["layout"])
for n in report["net_correspondence"]:
    if "|" in n["layout"]:
        groups.add(n["layout"])

bad = 0
for g in sorted(groups):
    labels = set(g.replace("|", ",").split(","))
    hits = [r for r, a in aliases.items() if labels <= a]
    if hits:
        # Name the schematic net by its top-level port label if it has one.
        tops = sorted(n for p, n in parent if p == "" and find((p, n)) in hits)
        print(f"ok        {g:28s} -> {','.join(tops) or '(internal net)'}")
    else:
        bad += 1
        print(f"UNINTENDED {g:27s} -> no single schematic net carries all labels")
print(f"{len(groups)} groups, {bad} unintended")
sys.exit(1 if bad else 0)
