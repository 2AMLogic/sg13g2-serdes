# TX core record, 2026-12-27 (source commit 5689840b, directory `t192607`)

Append-only. Re-run with `layout/analog/tx/scripts/tx-core-regen.sh` into a new
dated directory, then `scripts/analog-lvs-regen.sh tx` and
`scripts/analog-foundry-drc.sh tx` for the per-cell evidence. Supersedes
`2026-12-21-t030804-7e16089` as the newest TX record. Generated from [the TX
schematic](../../../../../design/tx/netlists/tx_top.spice) (sha256
`a7197ed8f480d0c9df2121119f6351eeb133f2cb3e0321dff571500d667f6bdc`) at `5689840b`.

## The 6 µm second-inverter NMOS (issue #336)

This record carries one design change against the superseded record: `XMN2a`
and `XMN2b` of `mux2to1_cml` are 6 µm instead of 8 µm (`w=6u l=0.13u ng=2`,
[mux netlist](../../../../../design/tx/netlists/mux2to1_cml.spice), sha256
`3086fc3d18fdcf8fa09bb2b35304fe4a7d45d29120b23113d71149c630eddd5e`). No other
device changed. The generator, the plan code (`gen_tx_core.py`,
`layout_common.py`) and the klt pin (0.10.0) are those of the superseded
record, so every difference below follows from the netlist.

Extracted widths, read back from this record's `mux2to1_cml.gds` with
`klt extract --deck sg13g2 --engine klayout` ([extracted.cir](mux2to1_cml/extracted.cir),
[report](mux2to1_cml/extract.report.json); klt 0.10.0, KLayout 0.30.14):

| Device | Gate / drain net | Fingers | Width per finger | Total | Superseded record |
|---|---|---:|---:|---:|---|
| `XMN2a` | `mida` / `sqa` | 2 | 3.00 µm | **6 µm** | 2 × 4.00 µm = 8 µm |
| `XMN2b` | `midb` / `sqb` | 2 | 3.00 µm | **6 µm** | 2 × 4.00 µm = 8 µm |
| `XMN1a`, `XMN1b` | `nc*` / `mid*` | 2 | 2.00 µm | 4 µm | same |
| `XMP2a`, `XMP2b` | `mid*` / `sq*` | 4 | 4.00 µm | 16 µm | same |
| `XMTa`, `XMTb` | `sq*` / `e*` | 4 | 5.00 µm | 20 µm | same |

The superseded column is the same extraction on the superseded record's
`mux2to1_cml.gds` (`W=4U` on the four `mida` / `midb` nfet fingers).

## What moved in `mux2to1_cml`

The `mos_array` of a 6 µm, two-finger device is 1.0 µm shorter: `XMN2a` and
`XMN2b` have bbox y `0 .. 5.46` µm against `0 .. 6.46`. The plan places the
PFETs, the feedback resistor and the well tie of each half relative to the top
of `XMN2` (`y_pf`, `nw_y0`, `y_v`, `y_r` in `build_mux_routed`), so in both
halves those sit 1.0 µm lower (`XMP1*` and `XMP2*` origin y 14.43 -> 13.43 and
-17.57 -> -18.57; `XRf*` 18.94 -> 17.94 and -13.06 -> -14.06; `TIE_VDD*` 5.96
-> 4.96 and -26.04 -> -27.04) and the legs whose waypoints derive from the
`XMN1` / `XMN2` pins follow. The nfet row, the HBT row, the tail and load
resistors, the capacitor and `TIE_VSS` keep their origins (18 of 26 blocks).
The cell is 1.0 µm shorter at the top edge (bbox y -74.60 .. 20.54 µm against
-74.60 .. 21.54) and as wide as before (x -3.30 .. 138.425 µm).

Read back per layer with
[`gds_xor.py`](../../../../pin-records/2026-12-15-t184800-4d8b847/gds_xor.py)
(per-layer `Region` XOR of the flattened top cell; A = superseded record,
B = this record):

| Layer | XOR polygons | Area, this record minus superseded (µm²) |
|---|---:|---:|
| Activ `1/0` | 14 | -3.5200 (the two `XMN2` arrays, 2 × 1.76) |
| GatPoly `5/0` | 26 | -0.5200 |
| Cont `6/0` | 96 | 0 |
| nSD `7/0` | 4 | 0 |
| Metal1 `8/0` | 32 | -2.5200 |
| Metal2 `10/0` | 36 | -1.2000 |
| pSD `14/0` | 12 | 0 |
| Via1 `19/0` | 44 | 0 |
| SalBlock `28/0` | 4 | 0 |
| Via2 `29/0` | 24 | 0 |
| Metal3 `30/0` | 14 | -0.6000 |
| NWell `31/0` | 8 | 0 |
| EXTBlock `111/0` | 4 | 0 |
| PolyRes `128/0` | 4 | 0 |

Every other layer is identical. The area-neutral rows are the 1.0 µm shift of
each half's PFET row, well, resistor and trunk. The GDS bytes of all six cells
differ from the superseded record's because a GDS library record carries its
write time; the other five cells are **geometrically identical** to
`2026-12-21-t030804-7e16089` on every layer (`gds_xor.py` prints `IDENTICAL`
for `bias`, `ffe_en`, `predriver`, `driver_ffe` and `tx_lvl_cml2cmos`).

PR #426 (issue #249) changes the same mux plan and the TX schematic and was
still open when this record was generated; whichever lands second regenerates
this record and repeats these checks.

## Curated-deck evidence

`scripts/analog-lvs-regen.sh tx` writes the reports under `klt drc --deck
sg13g2` (curated deck `sha256:9ba87a3f12dbc2349064c47b6805ba9166b0cec1d09e807789f754f81222e3d1`)
and `klt lvs`. Each DRC report names its GDS by sha256; each LVS report its GDS
and the standalone reference subcircuit in `design/tx/netlists/`.

| Cell | `klt drc --deck sg13g2` | `klt lvs` | Body | Power |
|---|---|---|---|---|
| `tx_lvl_cml2cmos` | `clean`, 0 | `match`, 9/9 devices, 9/9 nets | `verified` | `unchecked` |
| `ffe_en` | `clean`, 0 | `match`, 12/12 devices, 12/12 nets | `verified` | `unchecked` |
| `bias` | `clean`, 0 | `mismatch`, informational | | `unchecked` |
| `predriver` | `clean`, 0 | `mismatch`, informational | | `unchecked` |
| `driver_ffe` | `clean`, 0 | `mismatch`, informational | | `unchecked` |
| `mux2to1_cml` | `clean`, 0 | `mismatch`, informational | `verified` | `unchecked` |

`mux2to1_cml` is DRC clean with the narrower device and the re-derived routing:
0 markers, as in the superseded record. Its `lvs.report.json` has the same
counts and categories as the superseded record's (19 devices, 21 nets on each
side, 0 matched; 29 mismatches), because no engine at this pin extracts
`npn13G2`.

## Foundry deck

`scripts/analog-foundry-drc.sh tx`: IHP-Open-PDK v0.3.0 `run_drc.py
--run_mode=flat --no_density --mp=1`, main table and `sg13g2_maximal` (rule
decks `sha256:e4c34a313727bba57565b2c2447544bcdeb37da8b3414b8be35af9253d274ff2`)
under KLayout 0.30.12. Each `foundry-drc.report.json` names its GDS by sha256.
The main table is clear on all 6 leaves; the maximal counts equal the
superseded record's row for row:

| Cell | Foundry main | Foundry `sg13g2_maximal` |
|---|---|---|
| `tx_lvl_cml2cmos` | {} | `Act.c` 8, `Gat.c` 8, `Rppd.b` 4, `Sal.c` 2, `Sal.e` 2, `pSD.n` 4 |
| `ffe_en` | {} | `Act.c` 6, `Gat.c` 6, `Rsil.e` 48 |
| `bias` | {} | `Rsil.e` 8 |
| `predriver` | {} | `Rsil.e` 12 |
| `driver_ffe` | {} | `Rsil.e` 26 |
| `mux2to1_cml` | {} | `Act.c` 16, `Gat.c` 16, `Rppd.b` 8, `Rsil.e` 22, `Sal.c` 4, `Sal.e` 4, `pSD.n` 8 |

The `Act.c` and `Gat.c` markers are on NMOS gates; the resistor markers,
including `pSD.n` on the rppd body, were in the superseded record with the
same counts.

## Generator checks

Re-run by `compose_routed_cell` on every cell: `assert_plan_is_netlist`,
`assert_plan_followed`, `assert_blocks_disjoint`, `assert_nets_connected` over
`metal_components`, and the tie / merged-well counts (`plan.json`).

| Cell | Devices | Nets | Routed / unrouted / pin-only | Ties (substrate, well; merged NWell) | Placement | Metal components / nets / pins |
|---|---:|---:|---|---|---:|---|
| `tx_lvl_cml2cmos` | 9 | 9 | 7 / 0 / 2 | 2, 1; 1 | 12 blocks, 0 overlaps | 9 / 9 / 29 |
| `ffe_en` | 12 | 12 | 12 / 0 / 0 | 3, 3; 1 | 18 blocks, 0 overlaps | 12 / 12 / 39 |
| `bias` | 4 | 4 | 3 / 0 / 1 | 1, 0; 0 | 5 blocks, 0 overlaps | 4 / 4 / 11 |
| `predriver` | 7 | 10 | 6 / 0 / 4 | 1, 0; 0 | 8 blocks, 0 overlaps | 10 / 10 / 19 |
| `driver_ffe` | 18 | 20 | 14 / 0 / 6 | 1, 0; 0 | 19 blocks, 0 overlaps | 20 / 20 / 53 |
| `mux2to1_cml` | 23 | 21 | 15 / 0 / 6 | 1, 2; 2 | 26 blocks, 0 overlaps | 21 / 21 / 63 |

Every row equals the superseded record's.

## Freshness gates (2026-12-27)

`scripts/check-analog-lvs-fresh.sh`: exit 0. Every TX cell reads from this
record:

```
OK -- layout/analog/tx/records/2026-12-27-t192607-5689840b/tx_lvl_cml2cmos matches its inputs (engine klayout, power unchecked)
OK -- layout/analog/tx/records/2026-12-27-t192607-5689840b/ffe_en matches its inputs (engine klayout, power unchecked)
OK -- layout/analog/tx/records/2026-12-27-t192607-5689840b/bias DRC clean and bound to its GDS (no LVS verdict at this pin: npn13G2 is not extracted)
OK -- layout/analog/tx/records/2026-12-27-t192607-5689840b/predriver DRC clean and bound to its GDS (no LVS verdict at this pin: npn13G2 is not extracted)
OK -- layout/analog/tx/records/2026-12-27-t192607-5689840b/driver_ffe DRC clean and bound to its GDS (no LVS verdict at this pin: npn13G2 is not extracted)
OK -- layout/analog/tx/records/2026-12-27-t192607-5689840b/mux2to1_cml DRC clean and bound to its GDS (no LVS verdict at this pin: npn13G2 is not extracted)
```

`scripts/check-ci.sh fresh`: exit 0, 14 axes verified; axes 7-8
(`analog_cell_verify` / `analog_drc_verify`) bind each routed cell's DRC (and,
for the CMOS pair, LVS) report to this record's GDS and to the reference
subcircuit. `scripts/check-ci.sh` (all) exits 0 with these records committed.

RX is not part of this record and no RX file changed.

## What stands in for an LVS match

As in the superseded record: no engine at the klt 0.10.0 pin extracts
`npn13G2`, so the four HBT cells' `lvs.report.json` are written for
information only and gate nothing (`ANALOG_DRC_CELLS` lists them;
`analog_drc_verify` is their gate). The generator checks above are the
stand-ins, re-run on this record for every cell. The `klt extract` netlist that
establishes the drawn widths is a device readback, not an LVS verdict.

## Not claimed

No foundry-deck `clean` under `sg13g2_maximal`; its markers are the stricter
runset's, on the resistor bodies and NMOS gates, and are unchanged. The
item-2 attestations are not regenerated in this record. The pad cells, the
top-level interconnect and the core-to-pad seam stay with #127; partition-level
LVS stays with #128. No capacitance, parasitic or 5 GHz claim is made (#94).
The switching evidence for this cell is the schematic-level 45-corner record
`sim/tx/records/20261227-162959-0ad7e272-mux-w6-pvt/`, simulated, not measured;
extracted parasitics, mismatch Monte Carlo and the loaded-pad R4 check are not
covered (#336).

Provenance: klt 0.10.0 (the repo pin) with KLayout Python 0.30.14 for the
curated reports and the extraction, against the tested 0.30.13
(`klayout_version_mismatch: true` in every report; verdicts unaffected);
KLayout 0.30.12 for the foundry deck.

| Cell | GDS sha256 |
|---|---|
| `tx_lvl_cml2cmos.gds` | `eef1f8359c84a64d80d25ee968d0a89731e1f165d0d609e1e7ea38519f494f9e` |
| `ffe_en.gds` | `6a7e4b0b37784fec13ee4b98654ea9f6ebac3f94dc2e259ab170e6bad6533956` |
| `bias.gds` | `d5bbc30f193fa24e7dcbba8ba29a878e576ecfb51582bfa6481e90ca19c51d05` |
| `predriver.gds` | `73711fd52de407ec7beff484e78551afaca3dd485189f769caf4be04df18edb1` |
| `driver_ffe.gds` | `0103cebb52652206ad10cacb9ab369c6e8c2c692f7961a4915dac072a495e621` |
| `mux2to1_cml.gds` | `c4e01fe0d16122c7024963d58a0c41106bb62d68cb8874818c80fc9106ba573c` |
| `tx_core_lib.gds` | `92167d7d7e7cdab2ae694b2fdc54fa995a9f547b39478fca2809651057fcfbd0` |

## Erratum (2026-12-31, issue #520)

Issue #520 widens the first squarer inverter of `mux2to1_cml` (`XMP1a`/`XMP1b` 8 to 12 µm, `XMN1a`/`XMN1b` 4 to 6 µm), so the following pinned inputs changed. The change is substantive.

- `design/tx/netlists/mux2to1_cml.spice`: `3086fc3d18fdcf8fa09bb2b35304fe4a7d45d29120b23113d71149c630eddd5e` -> `b3642d0421fc2cd406e0d3da4fb4b4382678f87d8e8e5e651afb8fa7eee55da6`
- `design/tx/netlists/tx_top.spice`: `a7197ed8f480d0c9df2121119f6351eeb133f2cb3e0321dff571500d667f6bdc` -> `edd0a923a1170ef7725812d4746bdf1d70f8790568fd9d35bdd4daa99b9a7c50`

The figures in this record describe the cell and files as they were at its cited hashes. Nothing here was re-simulated and the original text is unchanged. Evidence for the current cell at 0.400 Vpp is in `sim/tx/records/20261231-074500-30b4148a-mux-inv1/`.
