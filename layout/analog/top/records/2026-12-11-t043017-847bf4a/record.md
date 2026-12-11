# Routed analog top, 2026-12-11

Append-only record from `layout/analog/top/regen.sh` at generator commit
`847bf4a`, with KLayout 0.30.14 from the repository's klt 0.9.0 environment.
The [summary](summary.json) names and hashes the four unmodified input streams.
`serdes_analog_top.gds` SHA-256:
`61b2a882ddb8b4fc5e0c7b32212d6b6463a9ebce8b289c254c6069c02561d7f8`.

| Scope | SPICE instances | Checked nets | Distinct metal components |
| --- | ---: | ---: | ---: |
| `tx_top` | 9 | 34 | 34 |
| `rx_top` | 11 | 35 | 35 |
| Assembly ports of `serdes_analog_top` | 2 partitions | 37 | 37 |

Placement follows SPICE calls, including both TX muxes and predrivers and all
four RX latch/converter pairs. Metal4 drops connect the leaf ports to Metal5
tracks in channels outside the shelves. The drawn TX seam includes `cp`,
`cn`, `vdd`, and `vss`. The drawn RX seam includes `inp`, `inn`, `vcm`,
`vdd`, and `vss`. The assembly shares the two supply rails and exports all
other ports with `tx_` or `rx_` prefixes, so the two sets of `padp`/`padn`
ports remain independent.

## Verification

- `gen_analog_top.py <stream> --check` reloads GDS and reads actual conductors
  and vias from the two partitions and the parent assembly. It checks the
  SPICE call and port bindings and detects connections to any other labelled
  net, including internal leaf nets. Labels locate probes and do not join
  components.
- In the integration tests, removing the RX `inp` track or an assembly
  `vdd` via produces a named open. Bridging the TX `cp` and `cn` tracks
  produces a named short. The unmodified stream passes.
- The previous generator, run with the same leaf inputs, placed 7 TX and
  5 RX instances, with no shapes drawn at either partition level. In
  `klt diff` the old and new streams differ at the new interconnect. An
  independent run of the new generator is equivalent and has an identical
  summary.

This record establishes drawn connectivity for the routing slice of #127.
It is not DRC, LVS, extraction, a pad capacitance result, or a 5 GHz
performance claim. The item-2 attestation is a separate remaining slice.

## DRC addendum (#389)

`drc.json` beside this file is `klt drc --deck sg13g2` (klayout-tools 0.9.0,
curated engine) on the GDS above: `status: violations`, 8 markers, all
`topmetal1.width.1` on `serdes_analog_top` (four near each of two TopMetal1
sites, x about 227-229 um and 389-391 um). The 2026-11-12 clean result
described the pre-routing assembly and does not carry over. `3.analog` in
`manifests/sg13g2-serdes.json` cites this report, so it grades unmet. Fixing the
violations is out of scope here (#363, #380). `scripts/check-ci.sh fresh` axis 11
binds the report to this record's GDS hash.
