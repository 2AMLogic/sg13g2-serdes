# RX core record, 2026-12-10

The RX CTLE now routes all 31 nets in the `ctle` subcircuit of
`design/rx/netlists/rx_top.spice`. The previous record,
`2026-12-10-t073213-746309f`, requested routing for three nets
(`vcm`, `vdd` and `vss`). This record was generated from commit
`60a81a4` with `layout/analog/rx/regen.sh`, followed by
`scripts/analog-lvs-regen.sh rx` and `scripts/analog-foundry-drc.sh rx`.

## CTLE floorplan

The broadband branch, fixed high-pass branch and three binary-weighted
steering stages each have a west and east half. The HBTs face the central
channel. The 5 µm stagger between columns lets transistors on both sides
reach either output track. Metal2 connects each HBT to its emitter resistor
or to a Metal3 track. The control tracks join corresponding switches. Each
local collector track serves one driver and its two steering switches. The
capacitors connect the two input bases to their respective high-pass
branches. Each plain SPICE resistor uses the RX generator's default resistor
body. The layout establishes terminal connectivity only for those resistors.
Their schematic resistance values require separate sizing work.

| CTLE check | Result |
|---|---|
| Netlist coverage | 38 devices, 98 drawn device terminals, 31 nets, 13 subcircuit ports |
| HBTs | 22 arrays, with each array's collector, base and emitter pads bridged across its columns |
| Substrate | One tie on `vss`. The plan requires every HBT's fourth SPICE terminal to be `vss`. |
| Placement | 39 blocks including the tie, zero overlapping pairs |
| Routing | All 68 planned legs drawn. All 31 nets have routes. |
| Metal and via connectivity read from GDS | 99 pins on 31 distinct components, one per net |
| Curated DRC | `clean`, zero violations |
| Foundry DRC | Zero main-table markers. The extended table reports 14 `Rsil.a`, 28 `Rsil.e` and 14 `Rsil.f` markers, the same counts as a rerun on the previous CTLE. |
| LVS | `mismatch`, informational. The pinned engine cannot extract `npn13G2`. |

The CTLE GDS SHA-256 is
`f07496873c625c4922594125d22cf4c0d528b696af19ec3c576ab0dd7bd1535d`.
The curated run used klt 0.9.0 with KLayout 0.30.14. The foundry run used
KLayout 0.30.12 and IHP-Open-PDK v0.3.0 with flat mode and density disabled.
Each deck's report records the hash of the input GDS.

## Cross-checks

- `klt extract --deck sg13g2 --no-netlist ctle.gds` returned the 31 SPICE
  net names with zero split or merged labels. The 14 extracted resistors and
  both MIM capacitors each connect to their schematic pair of nets.
- On a scratch copy, cutting Metal3 across the `vss` track at (0, 10) µm
  split its 11 pins across two components. On a second copy, a Metal3 bridge
  from the `outn` track at x = −2 µm to `vss` at x = 0 µm, y = 20 µm,
  exposed a short at `RLa.R0_B`. The drawn-metal check rejected both.
- `klt diff --top` found equivalent geometry for each of the other three RX
  cells against the preceding record, and for each standalone cell against
  its hierarchy in this record's `rx_core.gds`.
- All four RX cells passed curated DRC. The CMOS level shifter also passed
  LVS. The HBT cells use the route-plan, placement and drawn-metal checks.

Pad routing, top-level interconnect, the core-to-pad seam and item-2
attestation regeneration are tracked in #127. Partition LVS is tracked in #128.

## Erratum (2026-12-11, PR #378)

The IHP-Open-PDK v0.3.0 main-table rerun confirmed 2 `LU.b` markers in `lvl_cml2cmos`.
The regenerated record clears these findings.
[PR #378](https://github.com/2AMLogic/sg13g2-serdes/pull/378) · [Regenerated RX record](../2026-12-11-t042836-0854904/record.md)
