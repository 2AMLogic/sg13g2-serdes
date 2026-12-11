# RX core record, 2026-11-21 (source commit 4ff16d8)

Append-only. Re-run with `layout/analog/rx/regen.sh` into a new dated directory.
New in this record: `lvl_cml2cmos` composes from an **explicit per-net route
plan** (issue #199, first split of #127) — every net of the subckt is drawn
connected. The other three cells (`ctle`, `latch_cml`, `clk_buf_quad`) are
unchanged: placed and labelled, intra-cell routing partial, nets with an HBT
terminal left unrouted (#26, #27). **Routed and LVS-clean in this record:
`lvl_cml2cmos` only.**

## lvl_cml2cmos route plan

Full narrative in `layout/README.md` § "Per-cell analog route plans"; the
machine-readable plan is `lvl_cml2cmos/compose.request.json`
(`connectivity[]` with per-net `layer_role`, multi-pin nets as named `legs[]`
with `waypoints_um`).

| Item | Value |
|---|---|
| Devices | 9 `mos_array` blocks (nfet row A / pfet row B, 5 columns) + 1 substrate-tie + 1 well-tie strap |
| Planes | metal2: `vss, x, y, z, op`; metal3: `vdd, tl` (crossing nets on separate planes) |
| Nets drawn | 7/7 multi-terminal nets routed (`summary.json`); `ip`, `in` labelled single-terminal pins |
| Route length | vdd 137.9, vss 59.8, tl 26.1, op 15.0, x 37.9, y 61.0, z 44.1 um |
| Bulk terminals | no `mos_array` port at klt 0.9.0; realised by body-tie straps (pSD/nSD-marked Activ the curated deck derives ties from), asserted in `layout_common.assert_ties` |
| DRC | `lvl_cml2cmos/drc.report.json`: `status: clean`, 0 violations (deck sg13g2, curated engine) |
| LVS | `lvl_cml2cmos/lvs.report.json`: `status: match`, engine `klayout`, 9/9 devices, 9/9 nets; `power_connectivity.status: unchecked` (inapplicable for a `subckt-call` analog reference — the reference carries its own power pins, checked by the ordinary compare) |
| Pins | anchored `IN, IP, OP, VDD, VSS` = the subckt port set incl. both supplies (`topology.top_level_pins_anchored.details.pins`) |
| Reference | `design/rx/netlists/lvl_cml2cmos.spice` (standalone; its definition agrees with `rx_top.spice` as of 4ff16d8) |
| Freshness | `scripts/check-analog-lvs-fresh.sh` → `klt lvs --check` exit 0 on this record |

### Seeded-leg rejections (the plan as written vs what got drawn)

- `tl` leg `XMn1.U0_S→XMnt.U0_D`: rejected, `crosses already-routed net 'vdd'`;
  the router re-planned the net (`XMn2↔XMn1↔XMnt` tree), same connectivity.
- Both rejections across the two cells of this split are posted as generic
  data points on 2AMLogic/klayout-tools#1962 (comment 2026-11-21):
  https://github.com/2AMLogic/klayout-tools/issues/1962#issuecomment-7054026274

### Negative control (scratch only, not evidence; reproduced 2026-11-21)

On scratch copies of this record's GDS, same LVS request, reference unchanged:

- remove one device instance (`lvl_cml2cmos_XMpi2`): `mismatch`
- erase every Metal3 shape (vdd + tl unrouted): `mismatch`

## What is not routed here

`ctle`, `latch_cml`, `clk_buf_quad` (HBT cells), the top-level interconnect
and the core-to-pad seam stay with #127; partition-level LVS stays with #128.
No claim that T1 item 4 (analog) is met.

## Erratum (2026-11-23, PR #212)

"Nets drawn: 7/7" above counts nets reported `routed`, not planned legs drawn:
the rejected `tl` leg means the `tl` net was connected by a router-substituted
route, not the plan as written. The DRC and LVS results above are unaffected.
`2026-11-23-9f3e17c` draws every planned leg and supersedes this record for
`lvl_cml2cmos`.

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
