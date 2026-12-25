# RX core PMOS repair, 2026-12-11

Generated from [the RX schematic](../../../../../design/rx/netlists/rx_top.spice) at `2a928b2` with klt 0.9.0 and KLayout Python 0.30.14. Each PMOS part has 0.30 µm of pSD around its active, 0.31 µm of LV NWell enclosure and 0.18 µm gate end caps. The routing and body-tie checks read the composed cells back from GDS.

All four level-shifter PMOS share the row-B VDD well tie. The east gate connection uses the actual NMOS gate-pad center for Metal3 clearance.

## Foundry DRC

The IHP v0.3.0 main table is clear on all 4 leaves. Each report includes the GDS and rule-deck hashes. The maximal-table columns below compare against the [previous RX record](../2026-12-11-t042836-0854904/record.md).

| Cell | Maximal rule | Before | After |
|---|---|---:|---:|
| [lvl_cml2cmos](lvl_cml2cmos/foundry-drc.report.json) | `Act.c` | 9 | 5 |
|  | `Gat.c` | 11 | 7 |
|  | `NW.d` | 20 | 0 |
|  | `NW.e` | 20 | 0 |

The remaining `Act.c` and `Gat.c` markers are on NMOS gates.

## Foundry LVS

KLayout 0.30.12 ran the IHP v0.3.0 runset in flat mode with simplification enabled on layout and reference. The table links to the extracted SPICE for each complete leaf.

| Cell | Reference PMOS | Extracted PMOS | Whole-leaf LVS |
|---|---:|---:|---|
| [lvl_cml2cmos](lvl_cml2cmos/foundry-extracted.cir) | 4 | 4 | match |

Each extracted device has the schematic gate, bulk and pair of diffusion nets. The writer orders the interchangeable source and drain as shown. All channel lengths are 0.13 µm.

| Cell | Schematic instance | Extracted instance | Schematic D G S B | Extracted D G S B | Width (µm) |
|---|---|---|---|---|---:|
| lvl_cml2cmos | `XMp1` | `M$7` | x x vdd vdd | vdd x x vdd | 4 |
| lvl_cml2cmos | `XMp2` | `M$8` | y x vdd vdd | vdd x y vdd | 4 |
| lvl_cml2cmos | `XMpi1` | `M$6` | z y vdd vdd | vdd y z vdd | 2 |
| lvl_cml2cmos | `XMpi2` | `M$9` | op z vdd vdd | vdd z op vdd | 4 |

| Cell | Input GDS SHA-256 | Projected leaf SPICE SHA-256 |
|---|---|---|
| lvl_cml2cmos | `5da79663e9d4a8a7d381ff83c949a89f31a75c685a61476a110f7e21492ed3a0` | `281454fed58392a80aad4a8f083f351dcf548351fb7da53f6b2b2341b297c666` |

The [assembly record](../../../top/records/2026-12-11-t062542-2a928b2/record.md) includes the runset replay and the hierarchy-weighted census.
