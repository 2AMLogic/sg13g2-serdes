# Digital partition LVS record, 2026-12-24 (source commit d6081a0)

Append-only. Do not edit; a new run goes in a new dated directory
(`scripts/lvs-regen.sh`). T1 item 4, Digital column (cited as `4.digital`).
Structural check only: no number here is a measurement.

**Why this record exists.** Issue #451 changed the eye monitor RTL, so the
partition was re-synthesized and re-routed
(`layout/digital/records/2026-12-24-t060842-d30eb10/`). The 2026-12-07 LVS
record compares the 2026-12-07 route; this record compares the new one against
the as-built netlist of that same record. The 2026-12-07 record is untouched.
The run is at `klayout-tools==0.10.0` (the 2026-12-07 record is at 0.9.0).

| Item | Value |
|---|---|
| Layout side | `layout/digital/records/2026-12-24-t060842-d30eb10/serdes_digital_top.gds` (sha256 `0b08ef4c…`), extracted with `klt extract --deck sg13g2 --abstract-cells 'sg13g2_*' --abstract-cell-lef sg13g2_stdcell.lef --def-net-names` into `serdes_digital_top.gate.spice` (sha256 `0c1d6d7e…`, 32,600 abstracted instances, 0 devices; was 32,907) |
| Reference | `layout/digital/records/2026-12-24-t060842-d30eb10/serdes_digital_top_postroute.v` (sha256 `6fa4bab4…`), `reference.form` `gate-level-verilog`, library `sg13g2_stdcell` |
| Request | `lvs.request.json` (template: `layout/digital/lvs.request.json`) |
| Engine | klayout 0.30.14 (the pinned klt 0.10.0 was tested against 0.30.13; `klayout_version_mismatch: true`, verdict unaffected) |
| Tool / PDK | `klayout-tools==0.10.0` (`layout/toolchain.json`), IHP-Open-PDK v0.3.0 (`sim/pdk.json`) |
| `status` | `match` (`error_count` 0) |
| `power_connectivity.status` | `match`: 46 masters (was 45), 32,600 instances, `expected_nets` `VDD->VDD`, `VSS->VSS`, `unchecked_expected_pins` empty, 0 findings |
| HBT recognition | Not applicable: the digital partition has no HBTs (analog LVS is #128) |

## Warnings (all severity `warning`, listed with the claim)

`mismatch_count` is 8 and all eight entries are these warnings; `error_count`
is 0. The categories and counts are those of the 2026-12-07 record.

- `topology.power_only_pruned`: layout-side filler circuits `SG13G2_FILL_1` and
  `SG13G2_FILL_2` (power pins only) were removed before comparing.
- `topology.reference_port_alias_joined` (6): the post-route Verilog declares
  ports `pi_code[0]`..`pi_code[4]` and `spi_miso_oe` via plain
  `assign <port> = ...;` aliases; klt joined each onto its canonical net before
  comparing, matching a layout with a single physical net for these names,
  instead of reporting them unmatched. The same six ports as on 2026-12-07.
- `topology.top_level_pins_anchored`: the 87 remaining top-level pin names
  declared on both sides were anchored by name (93 declared; the 6 above are
  joined instead).

## Scope and limits

- The layout netlist lists 6,175 pins against the reference's 93: the
  extraction exposes every net that carries a DEF name as a pin. The 93 shared
  names are anchored or alias-joined; the extra layout pins are internal nets.
  Counts in the report (`nets.matched` 6,423 against 6,177 layout nets; was
  6,346 against 6,103) are klt's own and are not reconciled here.
- The master set is 46 against 45 on 2026-12-07: `SG13G2_AND3_2` and
  `SG13G2_INV_4` are gone; `SG13G2_ANTENNANP` (one instance, on a checker net:
  the router's antenna repair), `SG13G2_INV_16` and `SG13G2_OR3_2` are new. The
  power pins of every master are covered by the same per-instance power
  connectivity check.
- Power connectivity is per-cell-instance pin-to-net correctness, not a
  geometric rail or grid check (`klt ring-check`, `klt power` and DRC cover
  that).
- `body_verification.status` is `unchecked`: the request supplies a
  pre-extracted `layout.netlist` and no `layout.deck`, so nothing establishes
  this layout's substrate/well-tap convention. This run verified nothing about
  device bodies either way.
- Timing is not closed at slow 1.08 V (see the place-and-route record beside
  the GDS this record extracts); that does not affect LVS.

The negative controls of the 2026-11-21 record (a swapped pin pair gives a
mismatch; an appended layout line makes `klt lvs --check` report drift) were
not re-run on this record; `scripts/check-lvs-fresh.sh` passes on it.

## Erratum (2026-12-25, issue #462)

Two claims of current coverage above no longer hold. `4.digital` cited this
record's report (as `manifests/evidence/item4.json`, a byte copy of
`lvs.report.json`) until issue #462 re-routed the partition
(`layout/digital/records/2026-12-25-t233012-b990901/`): the key now cites
`manifests/evidence/item4.json` holding the report of
`layout/digital/lvs-records/2026-12-25-t233925-2059d0d/` (commit `05e1e11`).
`11.digital` moved with it, to that LVS evidence, the ERC report of
`layout/digital/erc-records/2026-12-25-t234323-05e1e11/` (commit `ece0059`) and
the new route's place-and-route report. This record's `match`, power
connectivity included, stands for the GDS and the post-route netlist it
compared.
