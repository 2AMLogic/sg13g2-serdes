#!/usr/bin/env python3
"""Scratch control for the merged supply net in the routed analog top (#388).

Usage: python3 -I scratch_psd_control.py <routed.gds> <scratch.gds>

Adds pSD (14/0) over every gated NWell active (minus nSD) in a COPY of the
routed stream. It never touches the committed record. See merged-nets.md.
Needs klayout.db (the repo .venv).
"""
import klayout.db as k, sys
ly=k.Layout(); ly.read(sys.argv[1]); top=ly.top_cell()
L=lambda a,b: ly.layer(a,b)
def R(a,b): return k.Region(top.begin_shapes_rec(L(a,b)))
act=R(1,0); nw=R(31,0); nsd=R(7,0); psd=R(14,0)
cand=((act & nw) - nsd.sized(0)) - psd
# only channel-bearing actives: those crossed by GatPoly
poly=R(5,0)
act_ch = act.interacting(poly) & nw
add = (act_ch.sized(180)) - nsd   # pSD enclosing the diffusion
add = add & nw.sized(0)
print("pSD adds:", add.count(), "polys")
top.shapes(L(14,0)).insert(add)
ly.write(sys.argv[2])
