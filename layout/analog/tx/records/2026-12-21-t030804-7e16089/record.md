# TX core record, 2026-12-21 (source commit 7e16089, directory `t030804`)

Append-only. Re-run with `layout/analog/tx/scripts/tx-core-regen.sh` into a new
dated directory, then `scripts/analog-lvs-regen.sh tx` and
`scripts/analog-foundry-drc.sh tx` for the per-cell evidence. Supersedes
`2026-12-11-t062500-2a928b2` as the newest TX record. Generated from [the TX
schematic](../../../../../design/tx/netlists/tx_top.spice) (sha256
`e94f895b236a7d957a12a64a3b2b80fa8011db6724df3c1081a3e53edfc0a541`) at `7e16089`.

This is the first TX record at the klt 0.10.0 pin (issue #425, PR #428). The
pin bump made a fresh `mux2to1_cml` carry two `metal2.space.1` markers, which
kept the six TX cells at the 0.9.0 record; that is repaired here (issue #427)
and the record is regenerated so the freshness gates read the pin.

## The mux tail-gate run (issue #427)

At 0.10.0 the `mos_array` PFET's well is drawn 0.16 um larger at each end, and
the `gen_part` backport in `layout/analog/layout_common.py` keeps it through
its bbox union: the part's bbox goes from y `-0.15 .. 6.61` to `-0.31 .. 6.77`
um. The plan places a PFET by its bbox's lower-left corner, so every PFET
feature sits 0.16 um higher than in the superseded record (`XMP2a` origin y
14.27 -> 14.43, its `U0_D` 8.84 -> 9.00).

The `sq` leg's metal3 run was placed a fixed 9.5 um above the nfet row. Its
via2 landing on the lane (0.42 um square, bottom edge 9.29) hangs over the
0.20 um jog from the `XMP2` drain into that lane (top edge 9.10 at 0.10.0,
8.94 at 0.9.0). The notch between them went from 0.35 um to 0.19 um, under
`metal2.space.1` (0.21): two markers, one per half, at x 21.321..21.520 um and
y 9.100..9.290 / -22.900..-22.710 um, the coordinates in [the #425 comparison
record](../../../../pin-records/2026-12-15-t184800-4d8b847/record.md).

`y_s` now follows the drain pin (`d2p[1] + 0.75`, 9.75 / -22.25 um) instead of
the row, leaving 0.44 um by the same arithmetic at either pin. The change
stays inside the mux plan: `layout_common.py` is untouched, so no other
cell's PFET part moved.
Read back per layer, this record's `mux2to1_cml.gds` equals the unfixed 0.10.0
stream PR #428 committed on every layer except the `sq` run:

| Layer | XOR polygons | Area, this record minus PR #428's |
|---|---:|---:|
| Metal2 `10/0` | 12 | +0.200 um^2 (the four via2 landings, two per half, sit 0.25 um higher; +0.05 um^2 each) |
| Via2 `29/0` | 8 | 0 |
| Metal3 `30/0` | 4 | 0 |

all of it inside x 21.41..55.16 um, y -22.71..9.96 um. The other five leaves
have no committed 0.10.0 stream to compare against; against the superseded
record (`gds_xor.py`, A = superseded, B = this record):

| Cell | Read-back difference from the superseded record |
|---|---|
| `predriver`, `driver_ffe` | IDENTICAL (no PFET) |
| `bias` | one upper-metal via stack (Via3 / Metal4 / Via4 / Metal5 at y 3.89..4.31) 0.42 um further east, its Metal5 0.0882 um^2 shorter; the same `tx/bias` difference PR #428 recorded between its 0.9.0 and 0.10.0 generations |
| `ffe_en` | the PFET rows 0.16 um higher and the metal above them re-routed: NWell `31/0` +15.3448 um^2, Metal2 +0.3120, Metal3 +0.0960 |
| `tx_lvl_cml2cmos` | the same: NWell `31/0` +1.7968 um^2, Metal2 +0.2080, Metal3 +0.2360 |
| `mux2to1_cml` | the same, plus the `sq` run: NWell `31/0` +8.7744 um^2, Metal2 +0.7040, Metal3 +0.4400 |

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

Before the `sq` repair the same generation reported `violations`, 2
(`metal2.space.1`: 2) on `mux2to1_cml` and `clean` on the other five, as PR
#428's report does.

## Foundry deck

`scripts/analog-foundry-drc.sh tx`: IHP-Open-PDK v0.3.0 `run_drc.py
--run_mode=flat --no_density --mp=1`, main table and `sg13g2_maximal` (rule
decks `sha256:e4c34a313727bba57565b2c2447544bcdeb37da8b3414b8be35af9253d274ff2`)
under KLayout 0.30.12. Each `foundry-drc.report.json` names its GDS by sha256.
The main table is clear on all 6 leaves, and the maximal counts equal the
superseded record's row for row, so the implant and well behaviour of #382
holds on the 0.10.0 PFET parts:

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
|---|---:|---:|---|---|---|---|
| `tx_lvl_cml2cmos` | 9 | 9 | 7 / 0 / 2 | 2, 1; 1 | 12 blocks, 0 overlaps | 9 / 9 / 29 |
| `ffe_en` | 12 | 12 | 12 / 0 / 0 | 3, 3; 1 | 18 blocks, 0 overlaps | 12 / 12 / 39 |
| `bias` | 4 | 4 | 3 / 0 / 1 | 1, 0; 0 | 5 blocks, 0 overlaps | 4 / 4 / 11 |
| `predriver` | 7 | 10 | 6 / 0 / 4 | 1, 0; 0 | 8 blocks, 0 overlaps | 10 / 10 / 19 |
| `driver_ffe` | 18 | 20 | 14 / 0 / 6 | 1, 0; 0 | 19 blocks, 0 overlaps | 20 / 20 / 53 |
| `mux2to1_cml` | 23 | 21 | 15 / 0 / 6 | 1, 2; 2 | 26 blocks, 0 overlaps | 21 / 21 / 63 |

## Freshness gates (2026-12-21)

`scripts/check-analog-lvs-fresh.sh`: exit 0. Before this record it exited 3
with `tx_lvl_cml2cmos` and `ffe_en` reading `inputs drifted` from
`2026-12-11-t062500-2a928b2`. Now every TX cell reads from this record:
`tx_lvl_cml2cmos` and `ffe_en` match their inputs (engine klayout, `klt lvs
--check` exit 0); `bias`, `predriver`, `driver_ffe` and `mux2to1_cml` are DRC
clean and bound to their GDS.

`scripts/check-ci.sh fresh`: exit 0, 13 axes verified. Axes 7-8
(`analog_cell_verify` / `analog_drc_verify`) on each routed cell:

```
OK   axis 7-8 (DRC clean + LVS match, GDS + reference hashes bound): layout/analog/tx/records/2026-12-21-t030804-7e16089/tx_lvl_cml2cmos
OK   axis 7-8 (DRC clean + LVS match, GDS + reference hashes bound): layout/analog/tx/records/2026-12-21-t030804-7e16089/ffe_en
OK   axis 7-8 (DRC clean, GDS hash bound):                             layout/analog/tx/records/2026-12-21-t030804-7e16089/bias
OK   axis 7-8 (DRC clean, GDS hash bound):                             layout/analog/tx/records/2026-12-21-t030804-7e16089/predriver
OK   axis 7-8 (DRC clean, GDS hash bound):                             layout/analog/tx/records/2026-12-21-t030804-7e16089/driver_ffe
OK   axis 7-8 (DRC clean, GDS hash bound):                             layout/analog/tx/records/2026-12-21-t030804-7e16089/mux2to1_cml
```

RX is not part of this record and no RX file changed; the same two gates read
RX from `layout/analog/rx/records/2026-12-15-t193038-99310ff`, already at the
0.10.0 pin, and report it OK: `lvl_cml2cmos` matches its inputs, `ctle`,
`latch_cml` and `clk_buf_quad` are DRC clean and bound to their GDS.

## What stands in for an LVS match

As in the superseded record: no engine at the klt 0.10.0 pin extracts
`npn13G2`, so the four HBT cells' `lvs.report.json` are written for
information only and gate nothing (`ANALOG_DRC_CELLS` lists them;
`analog_drc_verify` is their gate). The generator checks above are the
stand-ins, re-run on this record for every cell.

## Not claimed

No foundry-deck `clean` under `sg13g2_maximal`; its markers are the stricter
runset's, on the resistor bodies and NMOS gates, and are unchanged. The
item-2 attestations are not regenerated in this record. The pad cells, the
top-level interconnect and the core-to-pad seam stay with #127; partition-level
LVS stays with #128. No capacitance, parasitic or 5 GHz claim is made (#94).

Provenance: klt 0.10.0 (the repo pin) with KLayout Python 0.30.14 for the
curated reports, against the tested 0.30.13 (`klayout_version_mismatch: true`
in every report; verdicts unaffected); KLayout 0.30.12 for the foundry deck.

| Cell | GDS sha256 |
|---|---|
| `tx_lvl_cml2cmos.gds` | `59bb5410bb2bb2116fec854970f0b2e8cd3d3d424a85374152cb62840b41300a` |
| `ffe_en.gds` | `85a573ea738c8f38f0cd8729502970012028bb5fdb2e540ebb64ce858adc52a6` |
| `bias.gds` | `03e2588afc4e0d4f5030935975c38a46524bbefe60ef0112cabd069093a0681b` |
| `predriver.gds` | `7ece1137a4515809cb8a9a33294bed18ca6c81a8958f2cd7d492da4f91921b69` |
| `driver_ffe.gds` | `388f036d3ce464793d63349b80e7eb1e59e70270ac756c9e32bf47304bd9d0c2` |
| `mux2to1_cml.gds` | `d61c2eca766b9dd65fa4c34955c8995f1f1ccfba3fb9e6eb28353d96d0d567d6` |

## Erratum (2026-12-27, issue #336, PR #491, commit 5689840b)

The `design/tx/netlists/mux2to1_cml.spice` sha256 `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f` and the `design/tx/netlists/tx_top.spice` sha256 `e94f895b236a7d957a12a64a3b2b80fa8011db6724df3c1081a3e53edfc0a541` cited in this record are the **8 µm** revisions: both second-inverter NMOS devices of `mux2to1_cml` were `w=8u`. Commit `5689840b` (2026-12-27, *fix(tx): adopt the 6 µm second-inverter NMOS in the mux cell*; issue #336, the operator ruling of 2026-12-03 on DR-015) narrows `XMN2a` and `XMN2b` to 6 µm. The change is substantive, not a comment edit; no other device changes. The only other changed lines are header comments (a new `** klt-netlist-inputs:` line and the `** sch_path:` / `** sym_path:` paths).

    -XMN2a sqa mida vss vss sg13_lv_nmos w=8u l=0.13u ng=2 m=1
    +XMN2a sqa mida vss vss sg13_lv_nmos w=6u l=0.13u ng=2 m=1
    -XMN2b sqb midb vss vss sg13_lv_nmos w=8u l=0.13u ng=2 m=1
    +XMN2b sqb midb vss vss sg13_lv_nmos w=6u l=0.13u ng=2 m=1

Cited -> committed (`5689840b`):

- `design/tx/netlists/mux2to1_cml.spice`: `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f` -> `3086fc3d18fdcf8fa09bb2b35304fe4a7d45d29120b23113d71149c630eddd5e`
- `design/tx/netlists/tx_top.spice`: `e94f895b236a7d957a12a64a3b2b80fa8011db6724df3c1081a3e53edfc0a541` -> `a7197ed8f480d0c9df2121119f6351eeb133f2cb3e0321dff571500d667f6bdc`

The citation is the `reference_sha256` this record's `mux2to1_cml/lvs.report.json` records for `design/tx/netlists/mux2to1_cml.spice`, the standalone reference subcircuit that report compares against. The GDS in this record remain the 8 µm layouts and the report keeps its recorded reference hash; it describes the 8 µm cell. The newest TX record, `layout/analog/tx/records/2026-12-27-t192607-5689840b/`, is generated from the 6 µm netlist (`3086fc3d18fdcf8fa09bb2b35304fe4a7d45d29120b23113d71149c630eddd5e`), reads `XMN2a` and `XMN2b` back at 6 µm and carries the per-cell DRC and LVS evidence for the adopted cell. The `tx_top.spice` citation is the generator input this record names; the same commit changes in it only the two device lines above and the header comments.

Nothing in this record was re-simulated and no number in it changes. The original text is left as recorded.

## Erratum (2026-12-31, issue #520)

Issue #520 widens the first squarer inverter of `mux2to1_cml` (`XMP1a`/`XMP1b` 8 to 12 µm, `XMN1a`/`XMN1b` 4 to 6 µm), so the following pinned inputs changed. The change is substantive.

- `design/tx/netlists/mux2to1_cml.spice`: `3086fc3d18fdcf8fa09bb2b35304fe4a7d45d29120b23113d71149c630eddd5e` -> `b3642d0421fc2cd406e0d3da4fb4b4382678f87d8e8e5e651afb8fa7eee55da6`
- `design/tx/netlists/tx_top.spice`: `a7197ed8f480d0c9df2121119f6351eeb133f2cb3e0321dff571500d667f6bdc` -> `edd0a923a1170ef7725812d4746bdf1d70f8790568fd9d35bdd4daa99b9a7c50`

The figures in this record describe the cell and files as they were at its cited hashes. Nothing here was re-simulated and the original text is unchanged. Evidence for the current cell at 0.400 Vpp is in `sim/tx/records/20261231-074500-30b4148a-mux-inv1/`.
