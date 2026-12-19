#!/usr/bin/env python3
"""Scratch control for the merged supply net in the routed analog top (#388).

From the repository root:
    .venv/bin/python3 -I layout/analog/top/lvs/scratch_psd_control.py <routed.gds> <scratch.gds>

Adds pSD (14/0) over gated NWell active, excluding nSD. Pass a separate
output path for the scratch GDS. See merged-nets.md for the LVS replay.
"""
import sys

import klayout.db as k

layout = k.Layout()
layout.read(sys.argv[1])
top = layout.top_cell()


def region(layer):
    return k.Region(top.begin_shapes_rec(layout.layer(layer, 0)))


active = region(1)
gate_poly = region(5)
nsd = region(7)
nwell = region(31)
gated_active = active.interacting(gate_poly) & nwell
psd_enclosure = (gated_active.sized(180) - nsd) & nwell
print("pSD adds:", psd_enclosure.count(), "polys")
top.shapes(layout.layer(14, 0)).insert(psd_enclosure)
layout.write(sys.argv[2])
