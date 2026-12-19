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
