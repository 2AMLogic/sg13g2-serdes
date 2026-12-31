# TX core record, 2026-12-10 (source commit 746309f, directory `t073249`)

Append-only. Re-run with `layout/analog/tx/scripts/tx-core-regen.sh` into a new
dated directory, then `scripts/analog-lvs-regen.sh tx` and
`scripts/analog-foundry-drc.sh tx` for the per-cell evidence. Supersedes
`2026-12-10-t021848-478e969` as the newest TX record. New here, and all that
changed: the substrate-tie strap draws its pSD 0.03 um outside its Activ on
every side (issue #359), the enclosure the foundry rule deck requires and the
curated deck does not check. The six cells keep the plans and floorplans of
the superseded record (its `record.md` and `plan.json`). Read back shape by
shape and instance by instance, the only cell of any GDS that differs from the
superseded record's is each cell's own `TIE_VSS` strap, and in it only the pSD
box:

| Cell | Strap Activ, um | Strap pSD, um |
|---|---|---|
| `tx_lvl_cml2cmos` | `(0.5,-6.5;2.0,-4.0)` | `(0.47,-6.53;2.03,-3.97)` |
| `ffe_en` | `(0.5,-6.5;2.0,-4.0)` | `(0.47,-6.53;2.03,-3.97)` |
| `bias` | `(-5.0,-16.5;-3.5,-14.0)` | `(-5.03,-16.53;-3.47,-13.97)` |
| `predriver` | `(-6.5,-18.75;-5.0,-16.25)` | `(-6.53,-18.78;-4.97,-16.22)` |
| `driver_ffe` | `(125.15,-28.0;126.65,-25.5)` | `(125.12,-28.03;126.68,-25.47)` |
| `mux2to1_cml` | `(-3.25,-7.5;-1.75,-5.0)` | `(-3.28,-7.53;-1.72,-4.97)` |

## Body-tie strap (issue #359)

The strap as every earlier TX record drew it, pSD coincident with its Activ,
passes `klt drc --deck sg13g2` -- the curated deck derives the tie from pSD on
Activ and transcribes none of the foundry's implant-enclosure rules -- and
fails the PDK's own deck (IHP-Open-PDK v0.3.0 `run_drc.py`, main table) on
`pSD.c1` (min. pSD enclosure of P+Activ in PWell, 0.03 um; 4 markers, one per
Activ edge) and `Cnt.g2` (min. pSD overlap of Cont on pSD-Activ, 0.09 um; 2
markers, one per end contact). Control, re-measured 2026-12-10 with the run
named below on the superseded record's GDS: 4 + 2 on each of the six cells;
here 0 + 0 on each, and on a bare strap drawn by the same code.

The pSD is now the Activ box enlarged by 0.03 um, the foundry `ptap` cell's
own value (`sg13g2_pr.gds`: Activ `(0,0;0.78,0.78)`, pSD
`(-0.03,-0.03;0.81,0.81)`), so each end contact keeps 0.11 um of pSD. The well
tie is unchanged: the same foundry run reports nothing on a bare one. The
curated reports are unchanged too: every cell's `drc.report.json` and
`lvs.report.json` equal the superseded record's modulo the input hashes, so the
tie derivation reads the strap as before and `psd.space.1` (0.31 um) is clear:
the nearest other implant, gate, diffusion or well is 4.43 um (`ffe_en`) to
25.47 um (`driver_ffe`) from a strap's pSD.

## Evidence

`scripts/analog-lvs-regen.sh tx` writes the curated-deck reports;
`scripts/analog-foundry-drc.sh tx` the foundry deck's,
`run_drc.py --run_mode=flat --no_density --mp=1` (its main table and the
`sg13g2_maximal` runset) under KLayout 0.30.12, each `foundry-drc.report.json`
naming the rule decks by content hash and its GDS by sha256.

| Cell | `klt drc --deck sg13g2` | `klt lvs` | Foundry main: `pSD.c1` / `Cnt.g2` | Foundry main, every marker | Foundry `sg13g2_maximal` |
|---|---|---|---|---|---|
| `tx_lvl_cml2cmos` | `clean`, 0 | `match`, 9/9 devices, 9/9 nets | 0 / 0 | `LU.b` x2 | `Act.c` 13, `Gat.c` 13, `NW.d` 16, `NW.e` 13, `Rppd.b` 4, `Sal.c` 2, `Sal.e` 2, `pSD.n` 4 |
| `ffe_en` | `clean`, 0 | `match`, 12/12 devices, 12/12 nets | 0 / 0 | `LU.b` x4; `3.1 <layer>_Offgrid` 1168 on 12 layers | `Act.c` 9, `Gat.c` 9, `NW.d` 8, `NW.e` 9, `Rsil.e` 48 |
| `bias` | `clean`, 0 | `mismatch`, informational | 0 / 0 | none | `Rsil.e` 8 |
| `predriver` | `clean`, 0 | `mismatch`, informational | 0 / 0 | none | `Rsil.e` 12 |
| `driver_ffe` | `clean`, 0 | `mismatch`, informational | 0 / 0 | none | `Rsil.e` 26 |
| `mux2to1_cml` | `clean`, 0 | `mismatch`, informational | 0 / 0 | `3.1 <layer>_Offgrid` 40 | `Act.c` 28, `Gat.c` 28, `NW.d` 4, `Rppd.b` 8, `Rsil.e` 22, `Sal.c` 4, `Sal.e` 4, `pSD.n` 8 |

The CMOS cells' `match` comes with body verification `verified`. The curated
`clean` is a statement about the curated deck alone. On the four HBT cells the
foundry main table now reports nothing; its `sg13g2_maximal` markers are the
stricter runset's, on the resistor bodies. The main table's remaining markers
predate this record and are tracked in #363: `LU.b` (7.2 latch-up: every
N+Activ in PWell within 20 um of a substrate tie; the flagged nfet source/drain
sits at the cells' east end, the one strap at their west) and
`3.1 <layer>_Offgrid` (5 nm drawing grid; placement coordinates that inherit a
resistor block's off-grid width).

| Cell | GDS sha256 |
|---|---|
| `tx_lvl_cml2cmos.gds` | `45d579f81af08ac8e9900b9c6080fe33c56bf51e51ee3bf5847241c7311a47ec` |
| `ffe_en.gds` | `1abd80955a0820a98eb4c54d8ad83bc5028fa59a6bdb8c49494b0735e18285df` |
| `bias.gds` | `b20bb01f24d31a11c7948a5b56c50a90cce9c1495a3aeb6d49a3972889be797d` |
| `predriver.gds` | `70f49179d068d97e6a034213faacf1aa56531c42551a196c8695f674558fa004` |
| `driver_ffe.gds` | `97e80eefcd049191ff695276bbd4769d364ac71745b25ece19d7139b0b40ddfc` |
| `mux2to1_cml.gds` | `b613abc3c760a477f4f0402a6bcb993afcf191e9f99cd834291a6612a98c6772` |

## What stands in for an LVS match

As in `2026-12-10-t021848-478e969`: no engine at the klt 0.9.0 pin extracts
`npn13G2`, so the four HBT cells' `lvs.report.json` are written for
information only and gate nothing (`ANALOG_DRC_CELLS` lists them;
`analog_drc_verify` is their gate). Stand-ins, in `compose_routed_cell`, re-run
on this record for every cell: `assert_plan_is_netlist`,
`assert_plan_followed`, `assert_blocks_disjoint` and `assert_nets_connected`
over `metal_components`.

## Not claimed

No foundry-deck `clean` for `tx_lvl_cml2cmos`, `ffe_en` and `mux2to1_cml`:
see `LU.b` and the off-grid markers above. The item-2 attestations are not
regenerated in this record. The pad cells, the top-level interconnect and the
core-to-pad seam stay with #127; partition-level LVS stays with #128. No
capacitance, parasitic or 5 GHz claim is made (#94).

Provenance: klt 0.9.0 (the repo pin) with KLayout 0.30.14 for the curated
reports, against the tested 0.30.12 (`klayout_version_mismatch: true`;
verdicts unaffected); KLayout 0.30.12 for the foundry deck.

## Erratum (2026-12-11, PR #378)

The IHP-Open-PDK v0.3.0 main-table rerun confirmed 4 `LU.b` and 1,168 off-grid markers in `ffe_en`, 40 off-grid markers in `mux2to1_cml`, and 2 `LU.b` markers in `tx_lvl_cml2cmos`.
The regenerated record clears these findings.
[PR #378](https://github.com/2AMLogic/sg13g2-serdes/pull/378) · [Regenerated TX record](../2026-12-11-t043242-c1456fd/record.md)

## Erratum (2026-12-27, issue #336, PR #491, commit 5689840b)

The `design/tx/netlists/mux2to1_cml.spice` sha256 `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f` cited in this record are the **8 µm** revisions: both second-inverter NMOS devices of `mux2to1_cml` were `w=8u`. Commit `5689840b` (2026-12-27, *fix(tx): adopt the 6 µm second-inverter NMOS in the mux cell*; issue #336, the operator ruling of 2026-12-03 on DR-015) narrows `XMN2a` and `XMN2b` to 6 µm. The change is substantive, not a comment edit; no other device changes. The only other changed lines are header comments (a new `** klt-netlist-inputs:` line and the `** sch_path:` / `** sym_path:` paths).

    -XMN2a sqa mida vss vss sg13_lv_nmos w=8u l=0.13u ng=2 m=1
    +XMN2a sqa mida vss vss sg13_lv_nmos w=6u l=0.13u ng=2 m=1
    -XMN2b sqb midb vss vss sg13_lv_nmos w=8u l=0.13u ng=2 m=1
    +XMN2b sqb midb vss vss sg13_lv_nmos w=6u l=0.13u ng=2 m=1

Cited -> committed (`5689840b`):

- `design/tx/netlists/mux2to1_cml.spice`: `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f` -> `3086fc3d18fdcf8fa09bb2b35304fe4a7d45d29120b23113d71149c630eddd5e`

The citation is the `reference_sha256` this record's `mux2to1_cml/lvs.report.json` records for `design/tx/netlists/mux2to1_cml.spice`, the standalone reference subcircuit that report compares against. The GDS in this record remain the 8 µm layouts and the report keeps its recorded reference hash; it describes the 8 µm cell. The newest TX record, `layout/analog/tx/records/2026-12-27-t192607-5689840b/`, is generated from the 6 µm netlist (`3086fc3d18fdcf8fa09bb2b35304fe4a7d45d29120b23113d71149c630eddd5e`), reads `XMN2a` and `XMN2b` back at 6 µm and carries the per-cell DRC and LVS evidence for the adopted cell.

Nothing in this record was re-simulated and no number in it changes. The original text is left as recorded.

## Erratum (2026-12-31, issue #520)

Issue #520 widens the first squarer inverter of `mux2to1_cml` (`XMP1a`/`XMP1b` 8 to 12 µm, `XMN1a`/`XMN1b` 4 to 6 µm), so the following pinned inputs changed. The change is substantive.

- `design/tx/netlists/mux2to1_cml.spice`: `3086fc3d18fdcf8fa09bb2b35304fe4a7d45d29120b23113d71149c630eddd5e` -> `b3642d0421fc2cd406e0d3da4fb4b4382678f87d8e8e5e651afb8fa7eee55da6`

The figures in this record describe the cell and files as they were at its cited hashes. Nothing here was re-simulated and the original text is unchanged. Evidence for the current cell at 0.400 Vpp is in `sim/tx/records/20261231-074500-30b4148a-mux-inv1/`.
