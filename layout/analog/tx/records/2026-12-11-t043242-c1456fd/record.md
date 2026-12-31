# TX core record, 2026-12-11

Generated from `c1456fd` with `layout/analog/tx/scripts/tx-core-regen.sh` for
issue #363. The TX level shifter has two substrate ties and `ffe_en` has
one per slice. Each additional tie sits outside NWell and connects to the
cell's Metal2 VSS trunk.

The `ffe_en` slice pitch is 39.555 µm, with 3 µm between resistor bounds.
The eight drawn segments per resistor are each 35.715 µm long after
rounding to the 5 nm grid. The original schematic length is 285.700 µm and
the extracted length is 285.720 µm. The [LVS report](ffe_en/lvs.report.json)
records the 20 nm difference within the relative W/L tolerance of 0.000071.
The mirrored `XRSm` in `mux2to1_cml` has a 9.145 µm drawn body and a
grid-aligned origin at x = 134.325 µm, preserving the 4 µm load gap.

| Cell | Curated DRC | LVS | Foundry main table |
|---|---|---|---|
| `tx_lvl_cml2cmos` | Clean | Match, body verification passed | `LU.b` 2 → 0 |
| `ffe_en` | Clean | Match, body verification passed | `LU.b` 4 → 0, off-grid 1168 → 0 |
| `mux2to1_cml` | Clean | Informational mismatch | Off-grid 40 → 0 |
| `bias` | Clean | Informational mismatch | Zero markers |
| `predriver` | Clean | Informational mismatch | Zero markers |
| `driver_ffe` | Clean | Informational mismatch | Zero markers |

The marker counts compare this record with the
[2026-12-10 foundry evidence](../2026-12-10-t073249-746309f/record.md#evidence).
All six cells have zero `pSD.c1` and `Cnt.g2` markers. The
`sg13g2_maximal` table is recorded in the per-cell reports. The pinned
LVS engine's HBT reports, including the mux's, are informational because
it cannot extract `npn13G2`.

The curated DRC and LVS reports were written by `scripts/analog-lvs-regen.sh`
using klt 0.9.0 and KLayout 0.30.14. The foundry reports were written by
`scripts/analog-foundry-drc.sh` using IHP-Open-PDK v0.3.0 and KLayout
0.30.12 in flat mode with density checks disabled. The reports bind the
verdicts to the GDS hashes.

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
