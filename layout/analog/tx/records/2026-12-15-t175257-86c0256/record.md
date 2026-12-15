# TX core with the mux load-return bypass, 2026-12-15

Generated from [the TX schematic](../../../../../design/tx/netlists/tx_top.spice) at `86c0256` with klt 0.9.0 and KLayout Python 0.30.14. The one change from the [previous TX record](../2026-12-11-t062500-2a928b2/record.md) is in `mux2to1_cml`: `XCvlm`, the 58 x 58 um MiM plate that bypasses the load return `vlm` to `vss` (issue #249, R3), with a second substrate tie `TIE_VSS_C` beside its bottom plate. The other five cells are regenerated unchanged. The routing and body-tie checks read the composed cells back from GDS.

## mux2to1_cml

The plate sits south of the load resistors, its bbox 59.2 x 61.34 um at x 61.14 to 120.34, y -139.34 to -78.00, so the cell grows from 137.6 x 91.1 um to 137.6 x 158.5 um (y -139.34 to 19.12). Its top-plate port (TopMetal1) is 4.3 um below the `vlm` run; one leg drops onto that run and follows it to `XRLp`'s A end. Its bottom-plate port (Metal5) lands on `TIE_VSS_C`, whose leg returns west below the loads and north along the cell's empty west edge to the `vss` pin on `TIE_VSS`. The plan is the netlist terminal by terminal (24 devices, 62 terminals, 21 nets, 10 ports); all legs routed, none rejected; two substrate ties and two merged NWells, as the plan expects; no block overlaps.

The bypass loop is drawn on the cell's standard 0.2 um metal3. Nothing here extracts the loop's resistance or inductance, which set how well the plate holds `vlm` at the crossover; the schematic record `sim/tx/records/20261215-172703-9138a97-mux-r3-fix/` carries an ideal capacitor with the PDK's 55 mOhm plate resistance and no interconnect.

`klt drc --deck sg13g2` (curated, klt 0.9.0) is `clean` on all six leaves ([mux report](mux2to1_cml/drc.report.json)). `klt lvs` at this pin extracts no `npn13G2`, so the four HBT cells' [curated reports](mux2to1_cml/lvs.report.json) are mismatches by construction and are written for information, as before.

## Foundry DRC

The IHP v0.3.0 main table is clear on all 6 leaves (KLayout 0.30.12, `--run_mode=flat --no_density --mp=1`). The maximal-table counts below compare against the previous TX record; the MiM plate adds no marker.

| Cell | Maximal rule | Before | After |
|---|---|---:|---:|
| [ffe_en](ffe_en/foundry-drc.report.json) | `Act.c` | 6 | 6 |
|  | `Gat.c` | 6 | 6 |
|  | `Rsil.e` | 48 | 48 |
| [mux2to1_cml](mux2to1_cml/foundry-drc.report.json) | `Act.c` | 16 | 16 |
|  | `Gat.c` | 16 | 16 |
|  | `Rppd.b` | 8 | 8 |
|  | `Rsil.e` | 22 | 22 |
|  | `Sal.c` | 4 | 4 |
|  | `Sal.e` | 4 | 4 |
|  | `pSD.n` | 8 | 8 |
| [tx_lvl_cml2cmos](tx_lvl_cml2cmos/foundry-drc.report.json) | `Act.c` | 8 | 8 |
|  | `Gat.c` | 8 | 8 |
|  | `Rppd.b` | 4 | 4 |
|  | `Sal.c` | 2 | 2 |
|  | `Sal.e` | 2 | 2 |
|  | `pSD.n` | 4 | 4 |

The remaining `Act.c` and `Gat.c` markers are on NMOS gates; the resistor markers, including `pSD.n` on the rppd body, were present in the baseline with the same counts.

## Foundry LVS

KLayout 0.30.12 ran the IHP v0.3.0 runset in flat mode with simplification enabled on layout and reference, against each leaf's subcircuit projected from the committed schematics by `layout/analog/top/lvs/gen_reference.py`. Each report ran with `-rd target_netlist=` so the extracted SPICE is kept beside it.

| Cell | Reference C / M / Q / R | Extracted C / M / Q / R | Whole-leaf LVS |
|---|---|---|---|
| [ffe_en](ffe_en/foundry-extracted.cir) | 0 / 9 / 0 / 3 | 0 / 9 / 0 / 3 | match |
| [mux2to1_cml](mux2to1_cml/foundry-extracted.cir) | 3 / 10 / 4 / 7 | 3 / 10 / 4 / 7 | match |
| [tx_lvl_cml2cmos](tx_lvl_cml2cmos/foundry-extracted.cir) | 0 / 8 / 0 / 1 | 0 / 8 / 0 / 1 | match |

The previous record graded `ffe_en` and `mux2to1_cml` mismatches on the same device census (its mux extraction also has 10 MOS, 4 HBT, 7 resistor and 2 capacitor cards); this record's comparisons of the same leaves match. The other five cells are regenerated here from their unchanged netlists and the same generator, so this record does not say why the earlier verdicts differ, only that the replay in the assembly record now reads `match` on all three leaves. The mux comparison pairs every HBT (`we=70n le=900n Nx=1 m=2`), every resistor and all three capacitors. The new plate extracts as `C$50 vlm vss cap_cmim w=58u l=58u A=3364p P=232u m=1`: the right nets, the right plate. Each extracted MOS below has the schematic gate, bulk and pair of diffusion nets; the writer orders the interchangeable source and drain as shown. All channel lengths are 0.13 um.

| Schematic instance | Extracted instance | Schematic D G S B | Extracted D G S B | Width (um) |
|---|---|---|---|---:|
| `MMP1a` | `M$23` | mida nca vdd vdd | vdd nca mida vdd | 8 |
| `MMP2a` | `M$25` | sqa mida vdd vdd | vdd mida sqa vdd | 16 |
| `MMP1b` | `M$17` | midb ncb vdd vdd | vdd ncb midb vdd | 8 |
| `MMP2b` | `M$19` | sqb midb vdd vdd | vdd midb sqb vdd | 16 |

| Cell | Input GDS SHA-256 | Projected leaf SPICE SHA-256 |
|---|---|---|
| ffe_en | `139cfc932adcf76b29430bcb15b1c27c730c079d78e17660c19860750c78499b` | `4cbc97a0a3e247174c88a54c708e1e27a4b67c8b70557489ee52f7b166ff14b8` |
| mux2to1_cml | `4007fa434af5cbc9969583cebff5a3fda48b7676fa16d257ead421c076c720a8` | `bd2976c91f21a6a835377ff87d859f21dfab0634b83b7ce36e7c2a4195074233` |
| tx_lvl_cml2cmos | `b713b73c360c6f2871a498dbf5903cdd6cdadda6d35a9cd99da2a9e8e402e822` | `87d1e3b20f9f744c15ed09f17d0f254f3d6ea8ecf1a83fb45182b70af423cafe` |

`tx_core_lib.gds` SHA-256 `cc9a1273fc0f737494972d60623f9bc4a7f583b6db4498c74fea3c0d42811242`. The leaf replay is the one in the [assembly record](../../../top/records/2026-12-11-t062542-2a928b2/record.md#replay), with this record's directory in place of `2026-12-11-t062500-2a928b2`.
