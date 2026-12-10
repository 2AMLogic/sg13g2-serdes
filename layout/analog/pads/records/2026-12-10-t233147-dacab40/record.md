# Pad/ESD layout record, 2026-12-10 (generator base commit dacab40)

Append-only. Supersedes the picture in `../2026-11-12-fc8a7fa/` (untouched). Part of #127.
Re-run with `layout/analog/pads/regen.sh`, then `layout/analog/pads/verify.sh <this dir>`.

## What is new

Every net of `design/tx/netlists/pad_esd.spice` and `design/rx/netlists/rx_term_pad.spice`
is now drawn connected.

- `pad_esd`: the pad nets (unchanged) plus `vdd` and `vss` rails. Each rail is a Metal3 bus
  joined to the diode M2 spines by Via2 arrays: `vdd` on the `diodevdd_2kv` cathode spine,
  `vss` on the `diodevss_2kv` VSS spine, both legs.
- `rx_term_pad`: `padp`/`padn` (termination resistor A, series resistor A, both diode PAD
  spines; Metal1 riser, Via1, Metal2 bus), `vcm` (both termination resistor B strips, one
  Metal1 bar), and the same `vdd`/`vss` rails. `inp`/`inn` are single-terminal cell ports on
  the series resistors' B strips (nothing to route). `Cpad_p`/`Cpad_n` are model elements
  with no layout.

## Evidence

| Check | pad_esd | rx_term_pad |
|---|---|---|
| Hierarchical bbox from the routed GDS (x0, y0, x1, y1 in µm) | (−20.0, 0.0, 160.0, 137.055) | (−4.24, −2.0, 84.98, 67.05) |
| Placed block overlap check | 8 disjoint blocks | 8 disjoint blocks |
| Drawn metal read back from GDS (`check_pad_cell`) | 6 nets on 6 components, no open, no short | 7 nets on 7 components, no open, no short |
| `klt drc --deck sg13g2` | clean, 0 violations | clean, 0 violations |
| `klt extract --deck sg13g2` devices | 2 dantenna, 2 dpantenna, 2 rsil | 2 dantenna, 2 dpantenna, 4 rsil |
| Extracted nets | dantenna a=`vss` c=`padp`/`padn`; dpantenna a=`padp`/`padn` c=`vdd`; rsil `cp-padp`, `cn-padn` | same diodes; rsil `padp-vcm`, `padn-vcm`, `padp-inp`, `padn-inn` |

In `summary.json`, `metal_connectivity.nets` counts metal probe points per net. The
extraction reports list the recognized device terminals and their nets.

GDS SHA-256: `pad_esd.gds` `22bf1cdcc8b40a73178d27b2b69c63a05e870f0d4d8ef03c74f6e4fd91ef6491`,
`rx_term_pad.gds` `f620fecd3b3a4632daff924ef275d9f5d50f747475de8bea0938e836ddeadc4c`.

## Limits

- LVS was **not run** (#27/#128 own it). The extraction table above is read against the
  netlists by hand, not an LVS verdict. The `vss` net is the substrate net in the deck's
  extraction.
- Extraction reports two disconnected Metal1 clusters inside the `diodevss_2kv` instances
  of each cell. Their bounds match the clusters in the 2026-11-12 record.
- No capacitance or 5 GHz claim is made (#94). `extract-*.json` carry `--parasitics` totals
  for the whole cell now that the rails are drawn; they are not the pad-net figure of the
  2026-11-12 record and must not be compared with it.
- `klt drc --deck sg13g2` does not enforce `Pad.*` or `LU.*` rules; the IHP foundry deck was
  not run on these cells.
- Still open on #127: `tx_top`/`rx_top`/`serdes_analog_top` interconnect and the core-to-pad
  seam, and the regenerated item-2 attestations.
