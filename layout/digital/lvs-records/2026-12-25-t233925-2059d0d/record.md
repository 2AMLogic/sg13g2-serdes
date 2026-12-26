# Digital partition LVS record, 2026-12-25 (source commit 2059d0d)

Append-only. Do not edit; a new run goes in a new dated directory
(`scripts/lvs-regen.sh`). T1 item 4, Digital column (cited as `4.digital`).
Structural check only: no number here is a measurement.

**Why this record exists.** Issue #462 (the checker's sticky lost-lock flag and
the control block's one-hot read address) changed the RTL, so the partition was
re-synthesized and re-routed
(`layout/digital/records/2026-12-25-t233012-b990901/`). The 2026-12-24 LVS
record compares the 2026-12-24 route; this record compares the new one against
the as-built netlist of that same record. The 2026-12-24 record is untouched.
The run is at `klayout-tools==0.10.0`, as that record was.

| Item | Value |
|---|---|
| Layout side | `layout/digital/records/2026-12-25-t233012-b990901/serdes_digital_top.gds` (sha256 `c3ab6769…`), extracted with `klt extract --deck sg13g2 --abstract-cells 'sg13g2_*' --abstract-cell-lef sg13g2_stdcell.lef --def-net-names` into `serdes_digital_top.gate.spice` (sha256 `03ca0924…`, 32,977 abstracted instances, 0 devices; was 32,600) |
| Reference | `layout/digital/records/2026-12-25-t233012-b990901/serdes_digital_top_postroute.v` (sha256 `45194af9…`), `reference.form` `gate-level-verilog`, library `sg13g2_stdcell` |
| Request | `lvs.request.json` (template: `layout/digital/lvs.request.json`) |
| Engine | klayout 0.30.14 (the pinned klt 0.10.0 was tested against 0.30.13; `klayout_version_mismatch: true`, verdict unaffected) |
| Tool / PDK | `klayout-tools==0.10.0` (`layout/toolchain.json`), IHP-Open-PDK v0.3.0 (`sim/pdk.json`) |
| `status` | `match` (`error_count` 0) |
| `power_connectivity.status` | `match`: 45 masters (was 46), 32,977 instances, `expected_nets` `VDD->VDD`, `VSS->VSS`, `unchecked_expected_pins` empty, 0 findings |
| HBT recognition | Not applicable: the digital partition has no HBTs (analog LVS is #128) |

## Warnings (all severity `warning`, listed with the claim)

`mismatch_count` is 9 and all nine entries are these warnings; `error_count`
is 0. The categories are those of the 2026-12-24 record; the alias-joined
count is 7 against 6.

- `topology.power_only_pruned`: layout-side filler circuits `SG13G2_FILL_1` and
  `SG13G2_FILL_2` (power pins only) were removed before comparing.
- `topology.reference_port_alias_joined` (7): the post-route Verilog declares
  ports `pi_code[0]`..`pi_code[4]`, `pi_code[6]` and `spi_miso_oe` via plain
  `assign <port> = ...;` aliases; klt joined each onto its canonical net before
  comparing, matching a layout with a single physical net for these names,
  instead of reporting them unmatched. On 2026-12-24 the six were
  `pi_code[0]`..`pi_code[4]` and `spi_miso_oe`; which outputs abc leaves on a
  bare wire depends on the netlist.
- `topology.top_level_pins_anchored`: the 86 remaining top-level pin names
  declared on both sides were anchored by name (93 declared; the 7 above are
  joined instead).

## Scope and limits

- The layout netlist lists 6,179 pins against the reference's 93: the
  extraction exposes every net that carries a DEF name as a pin. The 93 shared
  names are anchored or alias-joined; the extra layout pins are internal nets.
  Counts in the report (`nets.matched` 6,423 against 6,180 layout nets; was
  6,177) are klt's own and are not reconciled here.
- The master set is 45 against 46 on 2026-12-24: `SG13G2_ANTENNANP` and
  `SG13G2_INV_16` are gone and `SG13G2_INV_8` is new. This route's antenna
  repair placed no diode. The power pins of every master are covered by the
  same per-instance power connectivity check.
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
not re-run on this record; `scripts/check-lvs-fresh.sh` passes on it. The
extraction took about two minutes on this route (the script's header says
about fifteen), as one local process.
