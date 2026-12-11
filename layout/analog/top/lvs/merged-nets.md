# Merged-label groups in the routed analog top LVS, 2026-12-11

This trace uses the foundry LVS comparison of the routed assembly before the
RX resistor update in PR #387. [Routed record](../records/2026-12-11-t043017-847bf4a/record.md) ·
[LVS report](https://github.com/2AMLogic/sg13g2-serdes/blob/ac7284951c75fe751816f7ba81675ed0a730ec3a/manifests/evidence/item4.analog.json)

The generator's per-net metal check passed on that assembly. The supply merge
traced to missing pSD on the PMOS leaves, since repaired in PR #391.
[PMOS implant issue #382](https://github.com/2AMLogic/sg13g2-serdes/issues/382) ·
[Generator repair #391](https://github.com/2AMLogic/sg13g2-serdes/pull/391)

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
of the routed GDS. The script grows gated active by 180 database units (0.18 µm,
the enclosure in IHP rule `pSD.c`), excludes nSD and clips the result to NWell.
Clipping can reduce the enclosure at the well edge. Both comparisons used
the pinned `top.request.json` with the same foundry deck, schematic and
default comparison options. [LVS request](https://github.com/2AMLogic/sg13g2-serdes/blob/ac7284951c75fe751816f7ba81675ed0a730ec3a/layout/analog/top/lvs/top.request.json)

| | Routed record | Scratch with pSD |
| --- | ---: | ---: |
| `sg13_lv_pmos` extracted | 0 | 30 (reference 30) |
| Layout labels in the unmatched VDD entry | 25 labels | `vdd` only |
| Layout / reference nets | 139 / 169 | 169 / 169 |
| Status | mismatch | mismatch (resistors, other items remain) |

To reproduce the scratch column, start at the repository root.
`scripts/setup-env.sh` provisions klt 0.9.0 in `.venv` and IHP-Open-PDK
v0.3.0 under `.cache/pdk`. Read the request and routed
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

The scratch GDS is not evidence of a corrected design. It isolates the effect
of adding pSD to the original GDS.

## Rebuilt assembly

PR #391 rebuilt the routed top with the repaired PMOS leaves and the RX
resistor changes from PR #387. Its foundry report confirms the scratch
result. It extracts all 30 reference PMOS devices and counts 169 nets on
each side. The unmatched VDD entry contains only `vdd`. The overall status
is still `mismatch`. [Rebuilt routed record](../records/2026-12-11-t071750-69fc7eb/record.md) ·
[LVS report at `dc81331`](https://github.com/2AMLogic/sg13g2-serdes/blob/dc81331ee82938a8c1c0aecf365f4c80cd4035b7/manifests/evidence/item4.analog.json)

## Disposition of remaining merged-label groups

The scratch report has **46 distinct multi-label groups among unmatched
nets** in `mismatches[].net.layout` (comma-separated). Three more groups
appear among matched nets in `net_correspondence[].layout` (pipe-separated).
The pinned routed report has 45 distinct multi-label groups among
unmatched nets and zero among matched nets.
Each scratch group names one schematic net at several hierarchy levels.
This query lists the unmatched groups first, then the matched groups, from
the scratch report. Running it on the linked `dc81331` report gives the
same 46 unmatched and three matched multi-label strings.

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
- Four RX outputs that shared the original VDD entry now have separate groups,
  `d0,op,rx_d0`, `d180,op,rx_d180`, `e90,op,rx_e90` and `e270,op,rx_e270`.
  Each joins one RX level converter's `op` output to its RX port and the
  corresponding assembly port. [RX and assembly reference](serdes_analog_top.cir)
- The three matched groups are the TX level converter's two inputs and
  output. `Xlvl` connects them to `ckdp`, `ckdn` and `ckd_cmos` in the same
  TX netlist.

The four clock groups follow the schematic connections. The original routed
report listed them as unmatched in a circuit with discrepancies in the
neighbouring RX resistors (#383) and PMOS.

## Not claimed

Analog item 4 remains unmet (#128). The rebuilt comparison still reports
`mismatch`, including differences in the resistor census. The remaining
work in #388 is to verify supply and complementary-clock separation against
the schematic on the rebuilt assembly and record a disposition for each
remaining merged-label group. [Connectivity issue #388](https://github.com/2AMLogic/sg13g2-serdes/issues/388)

## Verification on the rebuilt stream, 2026-12-11 (issue #388)

The rebuilt foundry report contains **59 multi-label rows with 49 distinct
label sets**. On the saved GDS, the metal and via stacks connect the expected
schematic instance pins for all 59 components. The three matched rows also
name the corresponding top-level schematic port. [Routed record](../records/2026-12-11-t071750-69fc7eb/record.md) ·
[Foundry report](../../../../manifests/evidence/item4.analog.json)

To reproduce the trace with the KLayout Python bindings from the repository
environment, run from the repository root. The checker prints one line per
component, naming the label set, schematic net and probed pins.

```sh
cd layout/analog/top/lvs
../../../../.venv/bin/python3 -I check_merged_groups.py ../../../../manifests/evidence/item4.analog.json serdes_analog_top.cir
../../../../.venv/bin/python3 -I test_check_merged_groups.py
```

The checker verifies the GDS digest against the report and reloads the
stream. For each partition and leaf port it binds the formal pin to the net
on that instance's call in the supplied reference. It reads the placed leaf
name from GDS instance property 1, transforms the drawn label coordinates
into the assembly frame, and probes the connected metal there. Pins of one
schematic net must reach one component, and separate schematic nets must
reach separate components. The report and the GDS must have the same number
of components for each label set. The 56 unmatched multi-label rows have a
null reference. Where several rows have identical labels, the report gives
their multiplicity and the GDS identifies the individual connections. Their
order in the JSON carries no instance identity. [Checker](check_merged_groups.py) ·
[Assembly reference](serdes_analog_top.cir)

**Supply.** The only VDD entry in the report is the unmatched pair
`vdd` / `VDD`. All drawn VDD pins reach the shared supply component. The
signal pins, including `tx_ckd_cmos` and `rx_d0` from the original
25-label group, reach different components.

**Complementary clocks.** Each row below is one component. The RX paths
start at `Xrx` and the TX paths at `Xtx`.

| Schematic net | Source pin | Pins reached on the saved GDS |
| --- | --- | --- |
| `Xrx.b0` | `Xclk.b0` | `Xlat_d0.clkp`, `Xlat_d180.clkn` |
| `Xrx.b180` | `Xclk.b180` | `Xlat_d180.clkp`, `Xlat_d0.clkn` |
| `Xrx.b90` | `Xclk.b90` | `Xlat_e90.clkp`, `Xlat_e270.clkn` |
| `Xrx.b270` | `Xclk.b270` | `Xlat_e270.clkp`, `Xlat_e90.clkn` |
| `tx_ckp` | `Xtx.ckp` | `Xmux_main.ckp`, `Xmux_post.ckp` |
| `tx_ckn` | `Xtx.ckn` | `Xmux_main.ckn`, `Xmux_post.ckn` |

For example, the three `b0` probes fall on GDS layer 8/0 at assembly
coordinates (324.525, 361.820), (444.120, 345.370) and (585.580, 369.370) µm,
in the order shown. On the same latch instances, the opposite pins at
(444.120, 369.370) and (585.580, 345.370) µm reach `Xclk.b180`.

**Repeated label sets.** Each positive and negative entry identifies a
separate component. The RX latch and level-converter suffix names the
placed instance under `Xrx`. All TX instances listed here are under `Xtx`.

| Instance suffix | `ip,qp` schematic net and pins | `in,qn` schematic net and pins |
| --- | --- | --- |
| `d0` | `qp_d0` = `Xlat_d0.qp` → `Xlvl_d0.ip` | `qn_d0` = `Xlat_d0.qn` → `Xlvl_d0.in` |
| `d180` | `qp_d180` = `Xlat_d180.qp` → `Xlvl_d180.ip` | `qn_d180` = `Xlat_d180.qn` → `Xlvl_d180.in` |
| `e90` | `qp_e90` = `Xlat_e90.qp` → `Xlvl_e90.ip` | `qn_e90` = `Xlat_e90.qn` → `Xlvl_e90.in` |
| `e270` | `qp_e270` = `Xlat_e270.qp` → `Xlvl_e270.ip` | `qn_e270` = `Xlat_e270.qn` → `Xlvl_e270.in` |

| TX stage | `inp,outp` schematic net and pins | `inn,outn` schematic net and pins |
| --- | --- | --- |
| Main mux | `mp` = `Xmux_main.outp` → `Xpre_main.inp` | `mn` = `Xmux_main.outn` → `Xpre_main.inn` |
| Post mux | `qp` = `Xmux_post.outp` → `Xpre_post.inp` | `qn` = `Xmux_post.outn` → `Xpre_post.inn` |
| Main predriver | `pp` = `Xpre_main.outp` → `Xdrv.inp` | `pn` = `Xpre_main.outn` → `Xdrv.inn` |

**Matched groups.** The report reference on each row is checked against
the assembly port reached through that instance's SPICE call.

| Layout labels | Instance pin → partition pin | Report reference |
| --- | --- | --- |
| `ckdp\|inp\|tx_ckdp` | `Xtx/Xlvl.inp` → `Xtx.ckdp` | `TX_CKDP` |
| `ckdn\|inn\|tx_ckdn` | `Xtx/Xlvl.inn` → `Xtx.ckdn` | `TX_CKDN` |
| `ckd_cmos\|out\|tx_ckd_cmos` | `Xtx/Xlvl.out` → `Xtx.ckd_cmos` | `TX_CKD_CMOS` |

**Other unmatched groups.** Each member of a family below is a separate
component. The checker prints its full instance paths.

| Schematic nets | Rows | Pins joined on each component |
| --- | ---: | --- |
| `rx_ck{0,90,180,270}` | 4 | Assembly and RX partition port to the same-named clock input of `Xrx/Xclk` |
| `rx_c{0,0b,1,1b,2,2b}` | 6 | Assembly and RX partition port to the corresponding `Xrx/Xctle` control input |
| `rx_vcm` | 1 | `Xrx.vcm`, `Xrx/Xpad.vcm` and `Xrx/Xctle.vcm` |
| `tx_en{0,1,2}` | 3 | Assembly and TX partition port to the corresponding `Xtx/Xffe_en` input |
| `tx_{dap,dan,dbp,dbn}` | 4 | Assembly and TX partition port to the corresponding `Xtx/Xmux_main` input |
| `tx_{dpap,dpan,dpbp,dpbn}` | 4 | Assembly and TX partition port to `Xtx/Xmux_post.{dap,dan,dbp,dbn}`, respectively |
| `{tx,rx}_{padp,padn}` | 4 | Assembly and partition port to that partition's `Xpad.padp` or `Xpad.padn` |
| `rx_{d0,d180,e90,e270}` | 4 | Assembly and RX partition port to `Xrx/Xlvl_<suffix>.op` |
| `Xrx.dp`, `Xrx.dn` | 2 | `Xctle.outp` or `Xctle.outn` and the corresponding `dp` or `dn` input of all four latches |
| `Xtx.rp`, `Xtx.rn` | 2 | `Xpre_post.outp` → `Xdrv.pip` and `Xpre_post.outn` → `Xdrv.pin`, respectively |
| `Xtx.cp`, `Xtx.cn` | 2 | `Xdrv.outp` → `Xpad.cp` and `Xdrv.outn` → `Xpad.cn`, respectively |

The trace found no layout correction for these groups. The foundry result
on this GDS remains `mismatch`, including resistor census differences.
Whole-partition LVS signoff remains open in [#128](https://github.com/2AMLogic/sg13g2-serdes/issues/128).

## Erratum (2026-12-11, issue #128, commit b72c090)

The three matched and 56 unmatched multi-label rows above describe the
[report at d453b92](https://github.com/2AMLogic/sg13g2-serdes/blob/d453b92d6fb3ec037b1b2b862fab79d37725615b/manifests/evidence/item4.analog.json).
Replaying the trace on the revised reference still verifies 49 label sets
on 59 metal components. The current report pairs 28 of those rows with
reference nets, including internal names such as `TX_CN` for `Xtx.cn`.
[Current comparison](record.md#erratum-2026-12-11-issue-128-commit-b72c090)
