# RX core record, 2026-12-11

Generated from `0854904` with `layout/analog/rx/regen.sh` for issue #363.
The CMOS level shifter has a second substrate strap below the east end of
its nfet row. A Metal2 leg connects the new strap to the existing VSS
trunk. The composed GDS has two substrate ties outside NWell, one well
tie, and one metal component per planned net.

| Cell | Curated DRC | LVS | Foundry main table |
|---|---|---|---|
| `lvl_cml2cmos` | Clean | Match, body verification passed | `LU.b` 2 → 0 |
| `ctle` | Clean | Informational mismatch | Zero markers |
| `latch_cml` | Clean | Informational mismatch | Zero markers |
| `clk_buf_quad` | Clean | Informational mismatch | Zero markers |

The level shifter's earlier markers are in the
[2026-12-10 foundry report](../2026-12-10-t084117-60a81a4/lvl_cml2cmos/foundry-drc.report.json).
The [new foundry report](lvl_cml2cmos/foundry-drc.report.json) has zero
main-table markers. All four cells have zero `pSD.c1` and `Cnt.g2`
markers. The `sg13g2_maximal` table is recorded in the per-cell reports.
The pinned LVS engine's HBT reports are informational because it cannot
extract `npn13G2`.

The curated DRC and LVS reports were written by `scripts/analog-lvs-regen.sh`
using klt 0.9.0 and KLayout 0.30.14. The foundry reports were written by
`scripts/analog-foundry-drc.sh` using IHP-Open-PDK v0.3.0 and KLayout
0.30.12 in flat mode with density checks disabled. The reports bind the
verdicts to the GDS hashes.
