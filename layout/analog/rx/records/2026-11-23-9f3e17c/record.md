# RX core record, 2026-11-23 (source commit 9f3e17c)

Append-only. Re-run with `layout/analog/rx/regen.sh` into a new dated directory.
Supersedes `2026-11-21-4ff16d8` for `lvl_cml2cmos` (review of PR #212, issue
#199): that record's `tl` leg `XMn1.U0_S→XMnt.U0_D` was rejected
(`crosses already-routed net 'vdd'`) and the router substituted a connection of
its own, so the plan as written was not what was drawn. Here **every planned
leg is drawn as planned**: 0 unrouted legs in
`lvl_cml2cmos/compose.response.json`, and `layout_common.assert_plan_followed`
fails the build on any rejected or router-substituted leg of a net that supplies
legs, even when the net reports `routed`. The other three cells (`ctle`,
`latch_cml`, `clk_buf_quad`) are unchanged from the earlier record.

## What changed in the plan

The `tl` trunk now runs below row A (metal3, y = -1.2 um, west lane to the
column-3 east lane) instead of through the channel. The vdd feed from `XMnt.G`
to the well tie rises through the channel on metal3, so a channel `tl` trunk
whose last vertical drops to `XMnt.D` had to cross it on the same layer. Below
row A nothing on metal3 is in the way (vss rides metal2).

| Item | Value |
|---|---|
| Planes | metal2: `vss, x, y, z, op`; metal3: `vdd, tl` |
| Route length | vdd 137.9, vss 59.8, tl 40.7, op 15.0, x 37.9, y 61.0, z 44.1 um |
| Body ties / well | 1 substrate tie, 1 well tie, 1 merged NWell polygon: `compose_routed_cell` raises before writing the GDS on any other count |
| DRC | `lvl_cml2cmos/drc.report.json`: `status: clean`; `.provenance.input.content_hash` is the sha256 of `lvl_cml2cmos.gds` in this record |
| LVS | `lvl_cml2cmos/lvs.report.json`: `status: match`, engine `klayout`, devices 9/9, nets 9/9; `environment.layout_sha256` is that same GDS, `reference_sha256` is `design/rx/netlists/lvl_cml2cmos.spice`; `power_connectivity.status: unchecked` (inapplicable for a `subckt-call` analog reference) |
| Evidence gates | `scripts/check-ci.sh fresh` axes 7-8 and `scripts/check-analog-lvs-fresh.sh` select this (newest) record first and bind both reports to its GDS and the reference |

Engine note: the reports record KLayout 0.30.14 against the 0.30.12 the pinned
klt 0.9.0 was tested with (`klayout_version_mismatch: true`); the verdicts are
unaffected, counts and deck hashes may differ from a 0.30.12 run.

## What is not routed here

`ctle`, `latch_cml`, `clk_buf_quad` (HBT cells), the top-level interconnect and
the core-to-pad seam stay with #127; partition-level LVS stays with #128. No
claim that T1 item 4 (analog) is met.

## Addendum (2026-11-23, issue #258)

Self-containment pass: the negative control below was re-run against **this
record's** GDS — scratch copies under /tmp, this record's `lvs.request.json`
with absolute paths, reference unchanged, pinned klt 0.9.0 / KLayout 0.30.14
(the same engine note as above; the un-perturbed base copy re-verified `match`
9/9 devices, 9/9 nets, before each control). Scratch files are not committed.

- Negative control: remove one device instance (`lvl_cml2cmos_XMpi2`, cell
  `XMpi2__lvl_cml2cmos_XMpi2`): `mismatch`. Erase every Metal3 (30/0) shape —
  27 shapes, `vdd` + `tl` unrouted: `mismatch`.
- LVS parameter coverage of the committed `lvs.report.json`
  (`options.compare_parameters: null`): `device_parameter_coverage` is `[]`,
  and at klt 0.9.0 the coverage block only emits resistor/capacitor classes,
  so a MOS-only cell reports `[]` whether or not MOS parameters were compared
  (the reporting gap filed upstream as
  https://github.com/2AMLogic/klayout-tools/issues/5653). Empirical probe
  (scratch): shrinking one MOS's drawn W (XMpi2 active height 4.0 → 3.4 um,
  topology intact) flips the verdict to `mismatch` (`device.property: matched
  device parameter 'w_um' differs`) — MOS W/L **do** take part in the compare
  at klt 0.9.0 with `compare_parameters: null`; the empty coverage block is a
  reporting gap, not a hole in this record's compare. Nothing to request for
  MOS coverage at the next regeneration.
- Seeded-leg rejection data point behind this record's plan (link carried from
  the superseded `2026-11-21-4ff16d8`): both 2026-11-21 rejections are posted
  as generic data points on 2AMLogic/klayout-tools#1962 (comment 2026-11-21):
  https://github.com/2AMLogic/klayout-tools/issues/1962#issuecomment-7054026274

## Erratum (2026-12-10, PR #365)

Every DRC `clean` above and in this record's `drc.report.json` files is a `klt
drc --deck sg13g2` verdict and held only under that curated deck, which
transcribes none of the foundry's implant-enclosure rules. Under the PDK's own
deck (IHP-Open-PDK v0.3.0 `run_drc.py`, main table, `--run_mode=flat
--no_density --mp=1`) the substrate-tie strap this record draws in
`lvl_cml2cmos` -- pSD coincident with its Activ -- fails `pSD.c1` (min. pSD
enclosure of P+Activ in PWell, 0.03 um; 4 markers) and `Cnt.g2` (min. pSD
overlap of Cont on pSD-Activ, 0.09 um; 2 markers): re-measured 2026-12-10, 4 +
2 on each cell named. The same run reports further main-table markers on the
CMOS cells among them (`LU.b`), tracked in #363.

The original text and the reports above are left as written. The strap now
draws its pSD 0.03 um outside its Activ (commit 746309f, PR #365), and the records
`layout/analog/rx/records/2026-12-10-t073213-746309f` and
`layout/analog/tx/records/2026-12-10-t073249-746309f` re-record these cells
with a `foundry-drc.report.json` beside the curated reports: `pSD.c1` and
`Cnt.g2` at 0.

**Erratum (2026-12-11, commit 3e290fe).** This record pins `design/rx/netlists/lvl_cml2cmos.spice` at SHA-256 `802fe8bcc7f3bb904d6b716b04c920826d3ad6d0f53f5d9a2e7f9d8612226175`. The revised converter at `3e290fe` has SHA-256 `bf35af1ab41c1963d609a56333486401e582b6fdbfc6b15d0d7bd05072ebed35`. The LVS report compares the archived layout with the original MOS reference. The HBT pair, collector loads and CMOS inverter need a new layout and physical verification.
