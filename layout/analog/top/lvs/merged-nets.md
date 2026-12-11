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

This section checks the rebuilt routed top, record
`2026-12-11-t071750-69fc7eb`, against the TX/RX schematic. It reads the
committed `manifests/evidence/item4.analog.json` at the PR #391 merge and
reruns nothing in KLayout. No layout change followed, so there is no new
routed record and no new foundry LVS run. The sections above stay as written.

`check_merged_groups.py` flattens `serdes_analog_top.cir`. Each flat
schematic net keeps every name it has at every hierarchy level. A layout
group passes when one flat net carries all of its labels. A group no single
net carries would join two schematic nets, so it fails. The test is necessary
and not sufficient, because leaf label names repeat across instances. It
assumes the extracted names are the labels the generator placed.

```sh
cd layout/analog/top/lvs
python3 -I check_merged_groups.py ../../../../manifests/evidence/item4.analog.json serdes_analog_top.cir
```

It finds **49 groups (46 among unmatched nets, 3 among matched nets) and 0
that join distinct schematic nets**. Exit status is 0.

**Supply.** `mismatches[]` still holds one `net.unmatched` entry for
`vdd` / `VDD`, and its layout side is the single label `vdd`. No signal label
shares it, so VDD is separate from `tx_ckd_cmos`, `rx_d0`, `out` and the
other signals of the original 25-label group. The entry says the paired nets'
connectivity differs, which is consistent with the 316 `device.unmatched`
entries still in the report. This section does not claim VDD connectivity is
clean, only that no signal is merged into it.

**Complementary clocks.** In `rx_top`, `b0`, `b180`, `b90` and `b270` each
drive `clkp` of one latch and `clkn` of its partner. The report has no
group containing two of the four `bN` names, so the four phases stay distinct.

| Net | `clkp` of | `clkn` of |
| --- | --- | --- |
| `b0` | `Xlat_d0` | `Xlat_d180` |
| `b180` | `Xlat_d180` | `Xlat_d0` |
| `b90` | `Xlat_e90` | `Xlat_e270` |
| `b270` | `Xlat_e270` | `Xlat_e90` |

Inside every latch `clkp` and `clkn` land on different nets, so the groups
`bN,clkn,clkp` are the intended phase fan-out and not a short. The TX clock
inputs stay separate: `ckp,tx_ckp` and `ckn,tx_ckn` are two groups.

**Disposition of every group.**

| Groups | Schematic net and instance ports |
| --- | --- |
| `b0/b90/b180/b270,clkn,clkp` (4) | RX clock phases, as in the table above |
| `ck0/ck90/ck180/ck270,rx_*` (4), `c0…c2b,rx_*` (6), `rx_vcm,vcm` | RX port aliased to the assembly port at `Xrx` |
| `ckp/ckn,tx_*`, `en0..2,tx_en*` (5), `d{a,b}{p,n},tx_d*` (4) | TX port aliased to the assembly port at `Xtx`, mux main inputs |
| `d{a,b}{p,n},dp{a,b}{p,n},tx_dp*` (4) | TX post-cursor port `dpXY` and the `Xmux_post` input `dXY` |
| `padp/padn,tx_pad*` and `padp/padn,rx_pad*` (4) | Four separate pad nets; TX and RX pads are not joined |
| `d0/d180/e90/e270,op,rx_*` (4) | Output `op` of one `lvl_cml2cmos` and the RX port |
| `ip,qp` and `in,qn` (four instances each) | One latch output and its `lvl_cml2cmos` input, per phase |
| `dp,outp` and `dn,outn` | `ctle` outputs fanned out to the four latch data inputs |
| `inp,outp` and `inn,outn` (three nets each) | `mp/mn` and `qp/qn` (mux output to predriver input) and `pp/pn` (predriver to driver) |
| `outp,pip` and `outn,pin` | `Xpre_post` output to driver `pip`/`pin` |
| `cp,outp` and `cn,outn` | Driver output to the `pad_esd` input |
| `ckdp\|inp\|tx_ckdp`, `ckdn\|inn\|tx_ckdn`, `ckd_cmos\|out\|tx_ckd_cmos` | TX level converter inputs and output (matched) |

No group needs a correction. The report's `reference: null` on the
unmatched entries reflects the neighbouring device and net differences, not a
merge of two schematic nets. Whole-partition LVS signoff remains in #128.
