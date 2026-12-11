# Merged-label groups in the routed analog top LVS, 2026-12-11

Traces the merged-label groups in the foundry LVS report of the routed
assembly ([record](record.md), report `manifests/evidence/item4.analog.json`,
GDS `../records/2026-12-11-t043017-847bf4a`). No generator change was made:
the routed geometry has no drawn-metal short (the generator's per-net metal
check passes), and the supply merge traces to the missing pSD on the PMOS
leaves tracked in [#382](https://github.com/2AMLogic/sg13g2-serdes/issues/382).

## Method

The foundry runset was run through KLayout batch mode on the routed GDS with
the committed reference, and the extracted netlist inspected per subcircuit.
Every `|`-joined name below is already merged inside a leaf subcircuit, not
only at the top.

| Leaf subcircuit | Merged extracted net |
| --- | --- |
| `lvl_cml2cmos` (RX) | `op,vdd,x,y,z` |
| `tx_lvl_cml2cmos` | `d1,o1,out,vdd` |
| `ffe_en` | `enb0,enb1,enb2,vdd` |
| `mux2to1_cml` | `mida,midb,sqa,sqb,vdd` |

These four leaves are the only cells with PMOS devices (0 extracted, 30 in
the reference). With no pSD the foundry deck does not recognise the PMOS, so
the gate region is not cut out of the diffusion and the source and drain nets
(vdd and the stage outputs) join through the channel. The 25-label group at
top level is these four groups joined through the shared supply.

## Scratch control

`scratch_psd_control.py` adds pSD to a copy of the routed GDS (the record is
unchanged) and the same request is rerun against it:

| | Routed record | Scratch with pSD |
| --- | ---: | ---: |
| `sg13_lv_pmos` extracted | 0 | 30 (reference 30) |
| Extracted net paired with VDD | 25 labels | `vdd` only |
| Layout / reference nets | 139 / 169 | 169 / 169 |
| Status | mismatch | mismatch (resistors, other items remain) |

The scratch GDS is not evidence of a corrected design; it only attributes
the merge. The fix belongs to #382 (pSD in the leaf generators).

## Disposition of remaining merged-label groups

After the scratch control every remaining `|` name is a hierarchy alias of
one schematic net, and no group joins two nets the schematic keeps apart:

- `b0|clkn|clkp`, `b90|…`, `b180|…`, `b270|…`: intentional. In
  `design/rx/netlists/rx_top.spice` each `bN` drives `clkp` of one latch and
  `clkn` of another (`Xlat_d0 … b0 b180`, `Xlat_d180 … b180 b0`, and the
  same for e90/e270). `clkp` and `clkn` are never joined to each other in a
  single latch, and `ckn`/`ckp` of the TX mux stay separate.
- Port/instance aliases such as `inn|outn`, `ckdp|inp|tx_ckdp`,
  `d0|op|rx_d0`, `dan|dpan|tx_dpan`, `padp|rx_padp`, `ip|qp`: one net named
  at several hierarchy levels. `tx_dan` and `tx_dpan` remain distinct nets.

The previously reported `clkp`/`clkn` groups are therefore not a
connectivity defect; the report lists them as unmatched because the
neighbouring RX resistors (#383) and PMOS differ, not because the clock
phases are shorted.

## Not claimed

This record does not close #128. The comparison still reports `mismatch`
(devices and the resistor sizing). Reproduce the control with:

```sh
klayout -b -r <deck>/sg13g2.lvs -rd input=<scratch.gds> \
  -rd topcell=serdes_analog_top -rd schematic=serdes_analog_top.cir \
  -rd report=scratch.lvsdb -rd target_netlist=scratch.cir
```
