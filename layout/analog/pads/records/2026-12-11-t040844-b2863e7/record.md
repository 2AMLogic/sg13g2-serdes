# Pad/ESD layout record, 2026-12-11 (generator commit b2863e7 plus #368)

Part of #127; closes #368. The drawn geometry is unchanged from the
2026-12-11 `9d0c761` record. What is new is the gate: the drawn-metal
connectivity probe set is now checked against the subckt's netlist nets.
The earlier records stay as written.
Generate a fresh record with `layout/analog/pads/regen.sh`, then run
`layout/analog/pads/verify.sh <new record>`.

## What changed in the gate

`check_pad_cell` hands its probe set to `assert_probes_are_netlist`
(`layout/analog/layout_common.py`) before `assert_nets_connected`. The
netlist's nets are the subckt ports plus every device node, read from
`design/tx/netlists/pad_esd.spice` and `design/rx/netlists/rx_term_pad.spice`
by `parse_subckts`. The gate fails on a netlist net with no probe and on a
probed net that is not a netlist net, the `assert_plan_is_netlist` contract.
`summary.json` records it as `metal_connectivity.probes_vs_netlist`.
`layout/analog/test_layout_common.py` covers it on both real netlists: a
dropped net, a net whose probes are empty, a net added to the netlist and a
probe on a net the netlist lacks each fail.

## Verification

Generated with the SHA-verified IHP Open PDK v0.3.0, klt 0.9.0 and KLayout 0.30.14.

| Check | pad_esd | rx_term_pad |
|---|---|---|
| Hierarchical GDS box (x0, y0, x1, y1 in µm) | (−20.0, 0.0, 160.0, 137.055) | (−4.24, −2.0, 87.52, 67.05) |
| Placed blocks | 8 disjoint | 8 disjoint |
| Netlist nets / probed nets | 6 / 6 | 7 / 7 |
| Drawn-metal check | 6 nets on 6 components | 7 nets on 7 components |
| Curated `klt drc --deck sg13g2` | 0 violations | 0 violations |
| Extracted `net_count` | 6 | 7 |

| GDS | SHA-256 |
|---|---|
| `pad_esd.gds` | `85a5487509d2ef661ac6b905d0afbf93990b60f97d7e6ef0d216f6d0e4d20dcd` |
| `pad_esd_nobondpad.gds` | `3e9496a22ebe39cccd8ad1e61b93ae7b2f57a2c9cfa58db16a1f204074b16496` |
| `rx_term_pad.gds` | `bf41581d8638f20a625c76dda1c9ad2993cb652afacb32354ed4785f1b926f0c` |

## Limits

- Probe coverage is per net, not per terminal: a net with one probe on it
  passes the netlist check. Per-terminal coverage is the drawn-metal check's
  job, and the ESD diodes' extra supply pins are still invisible to extraction.
- LVS (#27/#128), the IHP foundry DRC, the pad model and the 5 GHz analysis
  (#94) are outside this run.
