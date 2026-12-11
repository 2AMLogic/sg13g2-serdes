# Merged-label groups in the routed analog top LVS, 2026-12-11

This trace uses the foundry LVS comparison of the routed assembly before the
RX resistor update in PR #387. [Routed record](../records/2026-12-11-t043017-847bf4a/record.md) ·
[LVS report](https://github.com/2AMLogic/sg13g2-serdes/blob/ac7284951c75fe751816f7ba81675ed0a730ec3a/manifests/evidence/item4.analog.json)

The generator's per-net metal check passes, and the supply merge traces to
missing pSD on the PMOS leaves. [PMOS follow-up #382](https://github.com/2AMLogic/sg13g2-serdes/issues/382)

## Method

The foundry runset was run through KLayout batch mode on the routed GDS with
the committed reference, and the extracted netlist inspected per subcircuit.
The following extracted names show which labels already share a net inside
each leaf. In the committed `serdes_analog_top.cir`, the drain and source
nodes of the `sg13_lv_pmos` devices in each leaf give the same label set.
The routed report uses commas in `mismatches[].net.layout` for
the combined top-level VDD group.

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

The routed column comes from the pinned `item4.analog.json` report. For
the scratch column, `scratch_psd_control.py` added 30 pSD polygons to a copy
of the routed GDS. Its 180 database units of growth correspond to the 0.18 µm
pSD enclosure of P+ active in NWell (IHP rule `pSD.c`). Both comparisons used
the pinned `top.request.json` with the same foundry deck, schematic and
default comparison options. [LVS request](https://github.com/2AMLogic/sg13g2-serdes/blob/ac7284951c75fe751816f7ba81675ed0a730ec3a/layout/analog/top/lvs/top.request.json)

| | Routed record | Scratch with pSD |
| --- | ---: | ---: |
| `sg13_lv_pmos` extracted | 0 | 30 (reference 30) |
| Extracted net paired with VDD | 25 labels | `vdd` only |
| Layout / reference nets | 139 / 169 | 169 / 169 |
| Status | mismatch | mismatch (resistors, other items remain) |

To reproduce the scratch column, start at the repository root with the
klt 0.9.0 environment and IHP-Open-PDK v0.3.0. Read the request and routed
report from the pinned commit. Run `klt lvs` from the request directory and
pass the modified request on standard input so its relative deck and
reference paths resolve there. [Replay setup](record.md#reference-and-replay)

Only the layout path changes. The observed LVS exit code is 3 (mismatch).
The final query prints one object per report, routed first. It collects VDD
labels from both matched pairs and unmatched-net entries. In these two
reports VDD appears only in `mismatches[]` under `net.unmatched`, even
when the scratch layout name is just `vdd`.

```sh
root=$(pwd)
scratch=$(mktemp -d)
baseline=ac7284951c75fe751816f7ba81675ed0a730ec3a
git show "$baseline:layout/analog/top/lvs/top.request.json" > "$scratch/request.json"
git show "$baseline:manifests/evidence/item4.analog.json" > "$scratch/routed.json"
cd layout/analog/top/lvs
"$root/.venv/bin/python3" -I scratch_psd_control.py \
  "$(jq -r '.layout.file' "$scratch/request.json")" "$scratch/scratch.gds"
jq --arg gds "$scratch/scratch.gds" '.layout.file = $gds' "$scratch/request.json" |
  "$root/.venv/bin/klt" lvs - --format json > "$scratch/report.json" || test "$?" -eq 3
jq '{status, nets: .counts.nets, pmos_layout: (.device_census.layout.sg13_lv_pmos // 0),
     pmos_reference: .device_census.reference.sg13_lv_pmos,
     vdd_labels: [(.net_correspondence[] | select(.reference == "VDD") | .layout | split("|")[]),
                  (.mismatches[] | select(.category == "net.unmatched" and .net.reference == "VDD")
                   | .net.layout | split(",")[])]}' \
  "$scratch/routed.json" "$scratch/report.json"
```

The scratch GDS is not evidence of a corrected design; it only attributes
the merge. The fix belongs to #382 (pSD in the leaf generators).

## Disposition of remaining merged-label groups

The scratch report has **46 distinct multi-label groups among unmatched
nets** in `mismatches[].net.layout` (comma-separated). Three more groups
appear among matched nets in `net_correspondence[].layout` (pipe-separated).
The pinned routed report has 45 distinct multi-label groups among
unmatched nets and zero among matched nets.
Each scratch group names one schematic net at several hierarchy levels.
This query lists the unmatched groups first, then the matched groups, from
the scratch report.

```sh
jq -r '([.mismatches[] | select(.category == "net.unmatched") | .net.layout // empty
         | select(contains(","))] | unique[]),
       ([.net_correspondence[].layout | select(contains("|"))] | unique[])' "$scratch/report.json"
```

- The groups `b0,clkn,clkp`, `b90,clkn,clkp`, `b180,clkn,clkp` and
  `b270,clkn,clkp` follow the RX clock wiring. In
  `design/rx/netlists/rx_top.spice` each `bN` drives `clkp` of one latch and
  `clkn` of another (`Xlat_d0 … b0 b180`, `Xlat_d180 … b180 b0`, and the
  same for e90/e270). `clkp` and `clkn` are never joined to each other in a
  single latch, and `ckn`/`ckp` of the TX mux stay separate.
- The other unmatched groups are port and instance aliases. For example,
  `inn,outn` is TX net `pn`, which connects `Xpre_main.outn` to `Xdrv.inn`
  in `design/tx/netlists/tx_top.spice`. The post-mux `dan,dpan,tx_dpan` and
  main-mux `dan,tx_dan` remain separate.
- The three matched groups are the TX level converter's two inputs and
  output. `Xlvl` connects them to `ckdp`, `ckdn` and `ckd_cmos` in the same
  TX netlist.

The previously reported `clkp`/`clkn` groups are therefore not a
connectivity defect; the report lists them as unmatched because the
neighbouring RX resistors (#383) and PMOS differ, not because the clock
phases are shorted.

## Not claimed

This record does not close #128. The comparison still reports `mismatch`
(devices and the resistor sizing). Issue #388 still needs a rebuilt routed
record after the leaf generators supply pSD.
