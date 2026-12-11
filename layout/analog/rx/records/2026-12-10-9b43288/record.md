# RX core record, 2026-12-10 (source commit 9b43288)

Append-only. Re-run with `layout/analog/rx/regen.sh` into a new dated directory,
then `scripts/analog-lvs-regen.sh rx` for the per-cell evidence. Supersedes
`2026-11-23-9f3e17c` as the newest RX record. New here: `latch_cml` is composed
from an explicit per-net route plan (issue #127, `gen_rx_cells.build_latch_routed`).
`lvl_cml2cmos` keeps its plan (DRC clean, LVS match re-run). `ctle` and
`clk_buf_quad` are unchanged from the earlier record: placed and labelled, routing
partial, nets with an HBT terminal unrouted -- they stay with #127.

## `latch_cml` (10 devices, 8 ports, 12 nets)

Floorplan: two rows of three HBTs, the sampling row (`XQs1` | `XQts` | `XQs2`)
and 24 um above it the hold row (`XQh1` | `XQth` | `XQh2`), every row centred on
one x, each tail resistor (`Rts`, `Rth`) below its tail HBT, the loads `RLn`
(mirror_x) and `RLp` above the rows with their vdd ends facing, the substrate tie
below `Rts`. Cell bbox `[10.9, -12.47, 69.1, 43.52]` um.

Planes: metal2 = the `qn` / `qp` lanes beside the rows, the per-row emitter nets
(`es`, `eh`) and the tail legs (`ets`, `eth`); metal3 = `vdd` between the loads,
`vss` (a vertical east of the tail resistors) and the hold pair's cross-coupling.
`XQh1.B` (qp) rises on a west metal3 lane and crosses above the row on metal3 to
the qp lane; `XQh2.B` (qn) rises on an east metal3 lane and crosses on metal2
under it to the qn lane. `dp`, `dn`, `clkp`, `clkn` are single-terminal nets
labelled on their device port (nothing to route).

| Item | `latch_cml` |
|---|---|
| Nets / devices / ports | 12 / 10 / 8 |
| Nets routed / pin-only | 8 / 4 |
| Drawn-metal gate | 12 nets, 29 pins, 12 components (no open, no short) |
| Substrate ties / well ties | 1 / 0 |
| DRC `klt drc --deck sg13g2` | `clean`, 0 violations (bound to the GDS by hash) |
| LVS `klt lvs` | `mismatch`, informational (see below) |

`latch_cml.gds` sha256 `cede4a41bf48e6f76cfe5bf30647bc8c47e6316f1051a20be6a5309bc2c33746`.

## What stands in for an LVS match

As for the TX HBT cells (`layout/analog/tx/records/2026-12-10-t021848-478e969`):
no engine at the klt 0.9.0 pin extracts `npn13G2`, so `latch_cml/lvs.report.json`
is written for information only and gates nothing (`ANALOG_DRC_CELLS` lists the
cell; `analog_drc_verify` is its gate). Stand-ins, in `compose_routed_cell`:
`assert_plan_is_netlist` (10 devices, 26 terminals, 12 nets, 8 ports: the plan
is the netlist, terminal by terminal), `assert_plan_followed` (every planned leg
drawn as planned) and `assert_nets_connected` (the drawn metal is the net list).

## Not claimed

The plain `R` devices of `rx_top.spice` are drawn as default `res_array` bodies:
their SPICE values are not drawn, as in every earlier RX record. No extraction,
capacitance, or 5 GHz claim (#94); no T1 item 4 (analog) claim -- partition-level
LVS is #128.

Generator change outside the plan: `Plan`, `P`, `parse`, `gen_params` and
`klt_on_path` moved from `tx/gen_tx_core.py` to `layout_common.py` so both
generators share them; the TX cells are unchanged in behaviour.

## Erratum (2026-12-10, PR #365)

Every DRC `clean` above and in this record's `drc.report.json` files is a `klt
drc --deck sg13g2` verdict and held only under that curated deck, which
transcribes none of the foundry's implant-enclosure rules. Under the PDK's own
deck (IHP-Open-PDK v0.3.0 `run_drc.py`, main table, `--run_mode=flat
--no_density --mp=1`) the substrate-tie strap this record draws in `latch_cml`
and `lvl_cml2cmos` -- pSD coincident with its Activ -- fails `pSD.c1` (min. pSD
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
