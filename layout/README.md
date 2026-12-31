# layout

- `digital/` — place-and-route of the digital partition (`serdes_digital_top`),
  T1 item 2, Digital column. `place-and-route.request.json` is the committed
  `klt place-and-route` request (input: `rtl/synth/serdes_digital_top_synth.v`;
  PDN, floorplan, IO layers and clock in the request).
  `records/<date>-t<HHMMSS>-<sha>/` holds the routed GDS, DEF, post-route
  netlist and report, append-only (the time infix keeps generation order
  equal to name order, the TX/RX convention: the newest record is selected
  by name, and a bare `<date>-<sha>` can sort below an older same-day
  record, issue #361).
  - `scripts/pnr-regen.sh` re-runs the flow into a new dated record.
  - `scripts/check-pnr-fresh.sh` checks the newest record against the netlist
    (exit 3 = stale). Needs the PDK (`scripts/setup-env.sh`) and `openroad`, so
    it is not part of `scripts/check-ci.sh`.
  - Record convention for a standalone `klt sta` report (#239): a record that
    cites one discloses, beside the clock / `geometry_source` /
    SPEF-or-wire-load model, `constraint_completeness.status`,
    `unconstrained_endpoints.count` and `unclocked_registers.count` per corner,
    and states that a violating-endpoint count is taken over the constrained
    endpoint set only. Read the fields as: `unclocked_registers.count == 0`
    means no register escapes the setup check; a non-zero
    `unconstrained_endpoints.count` means that many endpoints carry no setup
    check in that model. Re-measure with
    `jq -r '.corners[] | [.corner, .constraint_completeness.status, .constraint_completeness.unconstrained_endpoints.count, .constraint_completeness.unclocked_registers.count] | @tsv' <report>`.
  - `lvs.request.json` is the template for the gate-level LVS request (T1 item 4,
    Digital column, `4.digital`). `scripts/lvs-regen.sh` extracts the newest routed
    GDS with every standard cell abstracted (about 15 minutes, single process) and
    compares it to the post-route Verilog into a new dated, append-only
    `lvs-records/<date>-t<HHMMSS>-<sha>/`. `scripts/check-lvs-fresh.sh` is the
    `klt lvs --check` freshness gate (exit 3 = a newer place-and-route record or
    drifted inputs). Analog LVS is #128.
  - `erc/digital.erc.json` is the `klt erc` supply spec for the routed digital
    GDS (T1 item 11, Digital column, `11.digital`). `scripts/erc-regen.sh`
    runs `klt erc --findings-only --omit-antenna-tables --deck sg13g2` against
    the newest place-and-route record into a new dated, append-only
    `erc-records/<date>-t<HHMMSS>-<sha>/`, with the spec copy it graded
    committed beside the report (the document `klt signoff` re-reads).
    `erc/analog.erc.json` is the analog counterpart (`11.analog`, #29):
    `scripts/erc-regen.sh analog` runs the same flags against the GDS
    `layout/analog/top/lvs/top.request.json` names, so the ERC and LVS halves
    of the item grade one layout, into `layout/analog/top/erc-records/`. It
    resolves the supplies through the child cells' `Metal*.label` pins as well
    as the top's `Metal5.text` ports, and declares the PDK's own well-tie
    form, which covers both the generated `nSD`-marked straps and the foundry
    ESD diode tubs.
    `scripts/check-erc-fresh.sh [digital|analog]` is the `klt erc --check`
    freshness gate (exit 3 = a newer layout or drifted inputs). Neither needs
    the PDK or `openroad`; the PDK-free hash axes are mirrored in
    `scripts/check-ci.sh`'s `fresh` mode.
- `analog/rx/` — RX core analog cells (`ctle`, `latch_cml`, `clk_buf_quad`,
  `lvl_cml2cmos`), T1 item 2, Analog column (#112, part of #24).
  `gen_rx_cells.py` reads `design/rx/netlists/rx_top.spice`, builds each device
  with `klt gen` and composes each subckt with `klt gen-compose`;
  `regen.sh` re-runs it into a new dated, append-only
  `records/<date>-t<HHMMSS>-<sha>/` (the time infix keeps generation order
  equal to name order, the TX convention; `rx_core.gds` holds all four cells;
  per-cell GDS and compose requests/reports alongside). `lvl_cml2cmos`
  composes from an explicit per-net route plan (issue #199, see "Per-cell
  analog route plans" below) and is DRC clean + LVS match per record. The newest RX record, `analog/rx/records/2026-12-27-t021607-0f02c15/`,
  regenerates the cells at the 0.10.0 pin so that evidence passes `klt lvs --check`.
  The three HBT cells (`ctle`, `latch_cml`, and `clk_buf_quad`) also use
  explicit route plans. Each plan is checked against the SPICE terminals and
  the metal and vias in the generated GDS. All three cells pass the curated
  DRC deck. HBT device-level LVS remains open because the pinned curated
  `klt extract` engine cannot extract `npn13G2` (the foundry runset engine
  does recognise the device in the item-4 report, but its comparison is a
  mismatch). Each routed cell also carries the IHP foundry
  deck's report (see "The foundry rule deck" below). The item-2 attestation
  is tracked in `manifests/evidence/item2.rx.json`.
- `analog/pads/` — pad/ESD cells `pad_esd` and `rx_term_pad` (issue #113)
  use PDK bondpad/ESD-diode cells and `klt gen res_array` resistors. Both
  cells route `padp` and `padn`, and their Metal3 `vdd` and `vss` rails
  reach both supply pins of every diode (#127). The drawn-metal check covers
  these pins, the pad nets and, in `rx_term_pad`, `vcm`. `regen.sh` writes
  a new dated record.
  - In `pad_esd`, each pad net connects the seam resistor's pad-side terminal,
    both diode `PAD` pins and the via stack from Metal2 to TopMetal1 under the
    bondpad. With the bondpad, the extracted interconnect capacitance to
    substrate is 67.976 fF on `padp` and 67.756 fF on `padn`. Both bondpad
    variants are documented in the [2026-12-11 record](analog/pads/records/2026-12-11-t024451-9d0c761/record.md#erratum-2026-12-11).
  - `rx_term_pad`: unrouted in 2026-11-12 (nets extracted as isolated stubs);
    routed in 2026-12-11 (`padp`/`padn`, `vcm`, rails; `inp`/`inn` are single-terminal ports).
  - `klt drc --deck sg13g2` is `clean` (0 violations) on both cells, within
    the deck's scope only: it does not enforce `Pad.*` and `LU.*` rules
    (14 rules), so `clean` says nothing about pad spacing, latch-up or
    ESD-structure rules.
  - Known deck-scope limit (#369): both records are `clean` under the 0.9.0
    deck they were checked with, which has no `cont.ongrid.1` rule. Under the
    pinned `klayout-tools==0.10.0` curated deck (since #425; first read on the
    0.9.2 deck) the historical `2026-12-11-t024451-9d0c761` stream reports 8 (`pad_esd`)
    and 16 (`rx_term_pad`) `cont.ongrid.1` markers and nothing else. The
    current stream the routed top selects (`2026-12-11-t114105-f595801`)
    reads 8 for `pad_esd` and `clean`, 0 markers, for `rx_term_pad`. All come from the `klt gen
    res_array` resistor cells (`Rsp`, `Rsn`, `Rtp`, `Rtn`) generated at 0.9.0,
    whose far-end `Cont` sits 1 nm off the 5 nm grid; the 0.10.0 generator
    draws it on grid, and a fresh `gen_pad_cells.py` run at the pin is
    `clean` under the 0.10.0 deck (60 and 36 rules checked). Cell names,
    coordinates and attribution:
    [2026-12-11 record erratum](analog/pads/records/2026-12-11-t024451-9d0c761/record.md#erratum-2026-12-11-369-contongrid1-under-the-092-curated-deck);
    the 0.10.0 reading: [pin record](pin-records/2026-12-15-t184800-4d8b847/record.md).
  - The newest record, [`2026-12-25-t100935-a1e244f`](analog/pads/records/2026-12-25-t100935-a1e244f/record.md)
    (#456), generated at 0.10.0, is `clean` on both cells under that deck and
    is the one the routed top now selects.
  - LVS **not run** (#27).
- `analog/top/` — routed analog assembly `serdes_analog_top` (`tx_top`
  and `rx_top`, including their pad cells). `gen_analog_top.py` places one
  instance per SPICE call using the newest `tx`/`rx`/`pads` records and
  connects the core-to-pad nets on Metal4/Metal5. At the assembly level, only
  `vdd` and `vss` are shared. TX and RX pad ports remain distinct. A landing
  is rejected if it leaves a width or space violation in its own net's merged
  metal (#456).
  `regen.sh` writes a dated, append-only record and checks the saved GDS
  against both SPICE hierarchies for opens and shorts. This is metal connectivity,
  not a DRC, LVS, extraction, capacitance or 5 GHz result. The `2.analog`
  attestation (`manifests/evidence/item2.analog-top.json`) is bound to the
  newest record's stream. `lvs/` holds the strict foundry LVS comparison
  (#128) and `erc-records/` the append-only `klt erc` supply records
  (`11.analog`, #29); both are bound to the newest record's GDS by
  `scripts/check-ci.sh fresh`.
- `analog/tx/` — analog layout of the TX CML core cells (`bias`, `ffe_en`,
  `mux2to1_cml`, `predriver`, `driver_ffe`, `tx_lvl_cml2cmos`), T1 item 2,
  Analog column. `gen_tx_core.py` builds one GDS per subckt (cell name = subckt
  name) from `design/tx/netlists/tx_top.spice`: `klt gen` device cells.
  `tx_lvl_cml2cmos` (issue #199) and `ffe_en` (issue #127) — CMOS — and
  `bias`, `predriver`, `driver_ffe` and `mux2to1_cml` (issue #127) — HBT —
  compose from explicit per-net route plans (see "Per-cell analog route
  plans" below). All six are DRC clean per record under the curated deck (from
  `records/2026-12-10-t073249-746309f/` each also carries the IHP foundry
  deck's report, issue #359); the CMOS pair is also LVS match, the four HBT
  cells have no LVS verdict at the pin (the curated engine does not extract
  `npn13G2`; the foundry runset engine counts it but does not match) and are
  held to the plan gates instead. Nothing
  is shelf-packed any more (#26, #27 own the partition-level checks).
  `records/<date>-t<HHMMSS>-<sha>/` is append-only; `scripts/tx-core-regen.sh`
  re-runs into a new record and `scripts/analog-lvs-regen.sh tx` adds the
  per-cell evidence. Attestation: `manifests/evidence/item2.analog-tx-core.json`.
  A regen at the pinned klt 0.10.0 (#425) composes all six cells, but
  `mux2to1_cml` comes out with 2 `metal2.space.1` markers under the 0.10.0
  deck: the pfet wells are taller since upstream PR #7535 and `gen-compose`
  re-routes the shifted legs into a notch. The committed record is `clean`
  under the same deck and stays the evidence until that plan is fixed (#427);
  the other five cells regenerate `clean`. Geometry delta per cell:
  [pin record](pin-records/2026-12-15-t184800-4d8b847/record.md). The newest TX
  record, [`2026-12-31-t072901-30b4148a`](analog/tx/records/2026-12-31-t072901-30b4148a/record.md),
  carries the #427 repair, the 6 µm `XMN2a` / `XMN2b` of `mux2to1_cml`
  (#336) and its 12 µm `XMP1*` / 6 µm `XMN1*` first inverters (#520): all six
  cells `clean`, the mux 2.0 µm taller than the #336 cell, the other five
  geometrically identical to `2026-12-27-t192607-5689840b`.
- `analog/hbt-recognition/` — routing-independent `npn13G2` recognition
  probe (#196): `klt lvs` (curated deck and the pinned `klayout-runset`)
  and `klt extract` (curated) on the bare PDK cell and the smallest placed
  HBT cell. Outcome (2026-11-20): curated engines extract no HBT (documented
  deck gap); the runset recognises it with C/B/E/S terminals and
  `we/le/Nx/m` parameters — the runset is item 4 analog's engine path
  (#128). `records/<date>-<sha>/` is append-only. For a new capture (direct
  `klt clip` / `klt extract` / `klt lvs` invocations into a new record
  directory), normalize host paths in the new record before publishing or
  attesting it (with `PDK_ROOT` exported from `source scripts/env.sh`, or
  passed as the second argument):
  `python3 -I layout/analog/layout_common.py layout/analog/hbt-recognition/records/<date>-<sha> "$PDK_ROOT"`
  (rewrites the record directory to `.`, `$PDK_ROOT` to `$PDK_ROOT`, and the
  checkout root to `<repo>` in JSON values only; leaves existing records
  untouched).
- `analog/hbt-landing/` — `npn13G2` terminal-landing probe (part of #127): can
  `klt gen-compose` draw a planned leg onto an HBT terminal at the pinned klt?
  `probe_hbt_landing.py` composes one `bjt_array` block and three resistors,
  one planned metal2 leg per terminal (C, E, B), in two modes: `plain` (the
  block's own Metal1 ports) and `stubs` (generator-drawn Metal1 extensions on
  the C and B pads and a port on the emitter's own Metal2 bar). Outcome
  (2026-12-05, `records/2026-12-05-f99fd49`, klt 0.9.0): `plain` — the C and
  B legs are rejected against the emitter's Metal2 bar (`metal2.space.1`) and
  the E leg drops a via into the foundry cell's via array (8 `via1.space.1`
  markers); `stubs` — all three legs drawn, `klt drc --deck sg13g2` `clean`.
  At the pinned klt 0.10.0 (`records/2026-12-21-t025315-260b9f1`) the E leg is
  rejected too (`via1.space.1` against the block's own via cuts, the
  via-crowding check of upstream PR #5399), so `plain` draws nothing and is
  `clean`; `stubs` is unchanged. So HBT-terminal nets are routable at the pin
  from an explicit plan (the
  "HBT terminals" step of the recipe below). `regen.sh` re-runs both modes into
  a new dated, append-only `records/<date>-t<HHMMSS>-<sha>/`
  (`summary.json` digests the legs, the DRC verdicts and the provenance); it
  needs the repo `.venv` and `source scripts/env.sh`.
- `toolchain.json` pins klt; `tools.json` pins the RTL-flow tool versions.

## Per-cell analog route plans and per-cell LVS (issue #199, first split of #127)

Five cells are routed end-to-end from a **hand-specified multi-layer plan**:
RX `lvl_cml2cmos` (record `2026-11-23-9f3e17c`) and TX `tx_lvl_cml2cmos`,
`ffe_en`, `bias` and `predriver` (the TX four in record `2026-12-08-be27689`,
which supersedes `2026-12-05-d39b1a3`, where `ffe_en` was first routed for
issue #127; that superseded `2026-11-23-4e3c174`, which superseded
`2026-11-21-4ff16d8`, whose `tl` and `out` legs the router had rejected and
substituted). The three CMOS cells: every multi-terminal net drawn connected
**by the planned legs** (`layout_common.assert_plan_followed` fails generation
on a rejected or router-substituted leg even when the net reports `routed`;
body-tie and merged-well counts are enforced the same way), `klt drc --deck
sg13g2` `clean`, `klt lvs` against the cell's standalone subckt
(`reference.form: subckt-call`, `options.anchor_top_level_pins: true`) `match`
with the subckt's port set — both supplies included — anchored, and scratch
negative controls (removed devices; a routing plane erased) yielding
`mismatch`. The TX requests also
compare the drawn resistor's W and L (`options.compare_parameters`; `ffe_en`
adds `options.parameter_tolerance: 0.000071` for the 20 nm total increase from
rounding its eight `rsil` segments up to the foundry's 5 nm grid). For resistance,
see the TX record and the report's series-fold disclosure
(`device.series_fold_offset_absorbed`). `scripts/analog-lvs-regen.sh` writes the DRC+LVS evidence
into the newest record of each partition (`scripts/analog-lvs-regen.sh tx`
or `rx` regenerates one partition; a partition already carrying valid evidence
is validated and skipped, never rewritten); `scripts/check-analog-lvs-fresh.sh`
is the `klt lvs --check` freshness gate (exit 3 = the newest generator record
has no DRC/LVS evidence; exit 1 = evidence bound to a different GDS or
reference; `--rerun` re-compares). `scripts/check-ci.sh fresh` axes 7-8 apply
the same newest-record selection and hash binding without klt
(`scripts/analog-cell-evidence-lib.sh`). This is per-cell evidence under
`manifests/design-evidence-tiers.md` item 4, **not** a partition-level LVS
claim: T1 item 4 (analog) stays with #128 and the unrouted cells stay with
#127.

The two HBT cells, `bias` and `predriver`, have **no LVS verdict at the pin**:
the curated engine at klt 0.10.0 does not extract `npn13G2` (the foundry
runset engine does recognise it: the item-4 report's `device_census.layout.npn13G2`
is 81, with an overall `mismatch`; see `analog/hbt-recognition/`; a
curated `klt extract` of `predriver` at 0.10.0 still returns resistors only,
#425), so their
`lvs.report.json` is a mismatch by construction, kept for information only,
and `scripts/analog-cell-evidence-lib.sh` holds them (`ANALOG_DRC_CELLS`) to
the DRC half alone — `clean`, bound to the record's GDS, in the newest TX
record, checked by the same local gate and CI axis. What stands in for LVS is
three gates the generator runs before publishing a GDS, the first of which
also runs on the CMOS cells: `layout_common.assert_plan_is_netlist` (before
composing: the plan is the netlist terminal by terminal — every device placed,
each drawn terminal on its netlist node, no extra or missing net, each subckt
port a cell pin, each tie on its rail; the other two gates read only the plan,
so without this one a pin planned on the wrong net would route and pass),
`assert_plan_followed`, and `assert_nets_connected` over
`metal_components` (the composed GDS read back: every net's pins on one metal
component, joined only through via cuts, and no component carrying two nets).
A fourth gate on every routed cell, `assert_blocks_disjoint`, reads the placed
blocks back from the composed GDS and fails on any two blocks' drawn geometry
overlapping on a drawing layer: two device bodies of different nets drawn over
each other are a short the metal gate cannot see (it reads conductors only)
and no deck rule reports on a resistor body's layers. It exists because a
`clk_buf_quad` plan draft placed two loads of different chains over each other
and every other gate, `klt drc --deck sg13g2` and the PDK's own rule deck
passed it.
`hbt_terminal_bridges` makes the terminals routable first (recipe step 2).
The record carries scratch negative controls for both gates and for DRC.

### The foundry rule deck (issue #359)

A per-cell `clean` above is a `klt drc --deck sg13g2` verdict. The curated deck
derives a body tie from pSD on Activ and transcribes none of the foundry's
implant-enclosure rules, so the substrate-tie strap was `clean` there with its
pSD coincident with its Activ while the PDK's own deck (IHP-Open-PDK v0.3.0
`libs.tech/klayout/tech/drc/run_drc.py`) failed it on `pSD.c1` (0.03 um pSD
enclosure of P+Activ; 4 markers) and `Cnt.g2` (0.09 um pSD overlap of Cont; 2)
-- in every earlier record that draws the strap, each of which now carries an
`Erratum` (the last of them: `2026-12-10-t062418-3d7836c`, RX, and
`2026-12-10-t021848-478e969`, TX). The strap draws its pSD 0.03 um outside its
Activ, and `scripts/analog-foundry-drc.sh` runs the foundry deck on every
routed cell (`run_drc.py --run_mode=flat --no_density --mp=1`) into
`<cell>/foundry-drc.report.json`: each marker with its rule, deck and
geometry, the main table and the `sg13g2_maximal` runset counted apart.
The first records with this check, `2026-12-10-t073213-746309f` (RX) and
`2026-12-10-t073249-746309f` (TX), show `pSD.c1` and `Cnt.g2` at 0 on all nine
routed cells. Issue #363 cleared the remaining `LU.b` (latch-up tie distance)
and `3.1 <layer>_Offgrid` markers on the CMOS cells.

The script checks only the newest record of each selected partition. It reuses
each existing report as-is and runs the deck only for cells missing a report.
After recording any new reports, it exits 1 if any cell has a nonzero count
in `rule_counts.main` and names the cell and the rules that fired. An empty
or all-zero main table passes. The `sg13g2_maximal` counts are informational.
A foundry-deck report records its GDS hash. Reusing it trusts that binding.

The recipe for the next cell (what worked, in order):

1. **Floorplan**: two rows of `klt gen` device blocks in columns — nfets in
   row A, pfets (and the well-tie strap) in row B above a channel; a supply
   trunk on each side of the rows; long passives above/below the trunks.
   Body ties: `layout_common.draw_tie_strap` draws the pSD/nSD-marked Activ
   the curated deck derives substrate/well ties from (mos_array has no bulk
   port at klt 0.10.0, as at 0.9.0), the substrate tie's pSD enclosing its Activ by 0.03 um
   as the foundry deck requires (issue #359), and `overlay_nwell_merge` merges
   the pfet wells with the well-tie strap; `assert_ties` fails the build if a
   tie sits on the wrong side of a well. An inverter's shared gate: `mos_array`
   draws the gate
   pad at the device top, so between an nfet and the pfet above it the gate
   net would have to detour around the pfet's S/D landings; place the pfet
   with gen-compose `orientation: mirror_y` (as `ffe_en` does) and the two
   gate pads face each other, one straight vertical
   (`layout_common.composed_pin` and `bbox_um` take the block's orientation).
2. **HBT terminals** (`layout/analog/hbt-landing/records/2026-12-05-f99fd49`,
   klt 0.9.0; re-read at the pin in
   `records/2026-12-21-t025315-260b9f1`): the `npn13G2` block's three ports
   are 0.16 um Metal1 pads in one column, and the emitter's own Metal2 bar
   sits 0.24 um from the C pad and 0.235 um from the B pad. A planned metal2
   leg onto C or B is rejected at both klt versions (`metal2.space.1` against
   the block's own geometry); the leg onto E was drawn at 0.9.0 as a via drop
   inside the foundry cell's via array (8 `via1.space.1` markers) and is
   rejected at the pinned 0.10.0 (`via1.space.1` against the block's own via
   cuts, 18 nm away -- the via-crowding check of upstream PR #5399, verified
   at the pin in `pin-records/2026-12-21-t025050-260b9f1`). What works:
   before composition, extend the C and B pads with a
   Metal1 stub (0.40 um tall, so a 0.19 um via keeps its enclosure) to a port
   clear of the bar, and declare the emitter port on the bar's own Metal2;
   all three legs then draw and the deck is `clean`. For a cell, use
   `layout_common.hbt_terminal_bridges` (as `gen_tx_core.Plan` does): it
   draws a Metal1 bridge across every column's C pads and B pads and a Metal2
   bridge across the emitter bars (one node per terminal for the whole block,
   asserted to be one chain over the foundry pads), and replaces the block's
   ports with `C_W`/`C_X`, `B_W`/`B_X`, `E_W`/`E_X` at its west and east ends,
   plus north stubs on C and south stubs on B between columns for a base or
   collector pin. A leg leaves an end the way its terminal sits (C up, B
   down, E sideways) so it crosses no other terminal's landing; a plan that
   routes to both ends of a C or B bridge names that leg on `layer_role:
   "metal"`, drawn on the bridge. An HBT-only cell carries the substrate strap
   alone (`default_tie_blocks(well=False)`) and its tie count excludes the
   foundry cell's own full-cell pSD (`assert_ties(exclude=...)`).
3. **Plan**: every net gets `layer_role` + `legs[]` (`from_pin`/`to_pin`,
   `waypoints_um` through free corridors). Two planes suffice for these
   cells: put the nets whose trunks must *cross* row-spanning verticals on
   the other plane from them. Supply rails: one leg anchors the trunk (tie
   strap → first device), every other device joins pin-to-trunk. A net with
   one terminal (a cell port on a single pin) is listed with no legs: nothing
   to route, but the plan must name every netlist net. Pass the subckt
   (`compose_routed_cell(..., subckt=spec)`) so the plan is checked against
   the netlist before anything is composed (`assert_plan_is_netlist`).
   `layout_common.assert_plan_followed` fails the build unless the response
   draws exactly the planned legs: a rejected leg, a router-substituted leg
   and a planned leg missing from the response are all defects.
4. **Pad geometry (what did not work)**: `mos_array`/`res_array` port pads
   are Metal2. (a) A trunk lane offset from the pad centre it feeds draws a
   sliver facing the pad edge — 0.02–0.06 um `metal2/metal3.space.1` markers;
   put trunk lanes **exactly on pad centres** (TX co-aligns each column's
   pfet so its pads share the nfet's x). (b) A supply leg that runs
   horizontally *at pad level* to its drop lane collides with the
   neighbouring S/D pad at the same y; drop vertically off the pad first,
   then run at rail level. (c) A seeded leg whose staircase crosses or
   approaches an already-drawn net (< spacing) is rejected and the router
   silently re-plans that net — the net still reports `routed`, the rejected
   leg carries `reason` in `compose.response.json`; `assert_plan_followed`
   now fails the build on it. Fixes that worked: RX `tl` runs below row A
   because the channel route would cross the vdd feed on one layer; TX `out`
   leaves its D pad sideways to a lane clear of `o1`'s G landing. All three
   posted as generic data points on `2AMLogic/klayout-tools#1962`
   ([comment](https://github.com/2AMLogic/klayout-tools/issues/1962#issuecomment-7054026274),
   2026-11-21).
5. **Evidence**: run the partition's regen script (new dated record), then
   `scripts/analog-lvs-regen.sh` (DRC + LVS into the record; a cell listed in
   `ANALOG_DRC_CELLS` -- an HBT cell, until an engine at the pin extracts
   `npn13G2` -- is gated on DRC alone and keeps its LVS run for information),
   then `scripts/analog-foundry-drc.sh` (the IHP foundry deck per cell, into
   the same record, reusing existing reports and gating on every main-table rule),
   then the negative controls on scratch copies (never committed as evidence),
   then `scripts/check-analog-lvs-fresh.sh`. For a cell without an LVS
   verdict, run the drawn-metal gate's negative controls on scratch copies
   too (an open, a short) and read the extracted net count against the
   reference. Fold `options.combine_devices: true` into the LVS request when
   the netlist uses `ng>1` fingers or drawn resistors (they extract
   per-primitive), and `options.compare_parameters` naming the drawn
   resistor's class (W, L): the default request pairs a resistor on topology
   alone. A multi-segment `res_array` falls short of the netlist length by its
   grid-snap remainder and so also needs an `options.parameter_tolerance`
   just above it (the TX script's header has the `ffe_en` arithmetic). The
   resistance is still not compared.


## DRC, T1 item 3 (#26)

`klt drc --deck sg13g2` (klayout-tools 0.9.0 via `uvx`) checked each partition's committed GDS using the curated deck with content hash `sha256:1c95db40596afc5412e216009bcf0b775d1d74895b32738447eccbc76336dd15`. Reports sit beside the GDS they checked (`drc.json`); `provenance.input.content_hash` equals the GDS sha256. A GDS-changing fix must go into a new dated record with a regenerated report, never an edit of an old record. Spec is PROPOSED (#2): nothing here is a measurement. The deck's coverage has known gaps: it transcribes no pSD-enclosure rule (`pSD.c1`, `Cnt.g2`; 2AMLogic/klayout-tools#7640), which let every routed cell's body-tie strap fail the PDK's own deck while its per-cell report read `clean` (issue #359, "The foundry rule deck" above).

Since #425 the pin is klayout-tools 0.10.0, whose curated deck is a third revision (`sha256:9ba87a3f12dbc2349064c47b6805ba9166b0cec1d09e807789f754f81222e3d1`). Every report in this section and every committed per-cell `drc.json`/`drc.report.json` stays the 0.9.0-deck reading it records; none was re-graded in place. The exceptions are the current analog top report (#456) and the digital reports of `2026-12-24-t060842-d30eb10` and `2026-12-25-t233012-b990901`: issues #451 and #462 re-routed the partition, and each `drc.json` was run at the 0.10.0 pin, where the stream is `clean` under the six added rules as well. The 0.10.0 deck newly checks `cont.ongrid.1` and the `metal*.enclosing.{cont,via*}.1` upper-landing enclosures, and declares `pSD.c`, `pSD.c1`, `pSD.d`, `pSD.d1` as unchecked instead of omitting them (`Cnt.g2` is still not mentioned). Re-read under it, the committed TX and RX routed cells are `clean`; the historical `2026-12-11-t024451-9d0c761` `pad_esd` and `rx_term_pad` carry their #369 `cont.ongrid.1` markers (8 and 16), while the current `2026-12-11-t114105-f595801` `rx_term_pad` is `clean` (0) and its `pad_esd` still has 8; the routed analog top of `2026-12-11-t120604-6820176` keeps its 13 markers and gains the same 8 `pad_esd` `cont.ongrid.1` markers (21, 62 -> 68 rules checked), so item 3 analog stayed `violations` on that top either way; #456 replaced it (table below). Readings, rule counts and the generator delta: [pin record](pin-records/2026-12-15-t184800-4d8b847/record.md).

| Partition | Report | status | violations |
|---|---|---|---|
| digital | `layout/digital/records/2026-12-25-t233012-b990901/drc.json` (0.10.0 deck) | `clean` | 0 |
| analog | [2026-12-31-t075815-30b4148a/drc.json](analog/top/records/2026-12-31-t075815-30b4148a/drc.json) (0.10.0 deck) | `clean` | 0 |
| analog (superseded, placed-only top) | `layout/analog/top/records/2026-11-12-0193777/drc.json` | `clean` | 0 |

The table is partition-level only (the digital and analog-top GDS): per-cell reports sit in their own records, e.g. the `pad_esd` and `rx_term_pad` DRC reports in `layout/analog/pads/records/2026-11-12-fc8a7fa/`, summarised in the `analog/pads/` entry above.

**Digital** is routed by `klt place-and-route`; `clean` means no violations under this deck's scope and coverage below, graded `met` by `klt signoff`.

**Analog.** The manifest pins `3.analog` to the routed assembly [`2026-12-31-t075815-30b4148a`](analog/top/records/2026-12-31-t075815-30b4148a/record.md) (#520; before it #336 and #475, markers cleared in #456): `clean`, 0 markers, no waiver, under the pinned deck. The record names the cause of each of the 21 markers the superseded `2026-12-11-t120604-6820176` top carried under this deck, and its negative controls. The November clean result covers the placed-only top, before per-cell RX routing and the new top interconnect.

The previous analog record (`2026-11-11-6b21302`, 830 violations, report kept) was not a deck false positive. Two layout defects caused it, fixed in `analog/rx/gen_rx_cells.py` and a new RX record plus a new top record (old records untouched):
1. `clk_buf_quad`'s mirrored `b` devices overlapped their `a` partners: `gen-compose` `mirror_x` flips x (GDS `m90`), so a block placed at origin `x` occupied `[x - w, x]` (4 `gatpoly.space.1` and 4 `metal1.space.1` markers).
2. `gen-compose` routing dropped via1/metal1 stubs inside the `npn13G2` cell's own via array, 15 nm from existing vias (826 `metal1/metal2/via1.space.1` markers, attributed to the foundry cell as `source_cell`). The same cells unrouted, and a single HBT device alone, are clean. Gap filed at `2AMLogic/klayout-tools#5398`, which closed as completed 2026-11-12 via upstream PR #5399 — first released in `v0.9.2` and in this repo's pin since #425 (0.10.0). At 0.10.0 none of the current route plans triggers that rejection ([pin record](pin-records/2026-12-15-t184800-4d8b847/record.md)). The rejection itself is verified at the pin (#194, [pin record](pin-records/2026-12-21-t025050-260b9f1/record.md)): on upstream #5399's minimal case, a 1 x 2 `npn13G2` block with `Q1_E`–`Q2_E` routed on metal2 and the same block GDS at both klt versions, klt 0.9.0 reports the net `routed` and the composed cell carries 16 `via1.space.1` markers from two drawn via1 drops inside the foundry via arrays, while klt 0.10.0 (tag `v0.10.0`, `9152898a2cde`, which contains fix commit `70b93f22`) lists the net in `unrouted_nets` with the `via1.space.1` via-cut reason and leaves the composed cell `clean`; this repository's own `plain` landing probe reads the same way at the pin ([re-run](analog/hbt-landing/records/2026-12-21-t025315-260b9f1/record.md)). The underlying routing gap remains open (`klayout-tools#1962`, as of 2026-11-15). This corrects the earlier "possible deck false positive" reading (`klayout-tools#5386`, closed with the cause unverified, measured 0 markers on bare foundry cells).

**Negative control.** The [November placed-only record's control](analog/top/records/2026-11-12-0193777/drc-negative-control.json) ran the same deck on the preceding analog top. It detected all 830 violations (`gatpoly.space.1`, `metal1.space.1`, `metal2.space.1`, `via1.space.1`).

**KLayout version.** The current digital and analog reports both used 0.30.14 (the digital reports up to 2026-11-21 used 0.30.13). Both record `klayout_version_mismatch: true`. Per the `klayout-tools` docs (PR 5395), engine-dependent report details such as `rules_skipped` and category counts can differ from those of the tested version.

### Coverage, quoted verbatim from each report

**digital**
- `coverage.layers_in_stream_without_rules`: `["8/2", "8/25", "30/2", "30/25", "134/2", "134/25", "189/4"]`
- `coverage.rules_skipped`: `["metal5.enclosing.mim.1", "mim.enclosing.topvia1.1", "nwell.enclosing.nactiv.1", "nwell.enclosing.nactiv.dig.1", "nwell.enclosing.nactiv.hv.1", "nwell.space.nactiv.1", "nwell.space.nactiv.dig.1", "nwell.space.nactiv.hv.1"]`
- `coverage.deck_scope`: `["Act", "Cnt", "Cont upper-landing containment (curated)", "Gat", "M1", "M2", "M3", "M4", "M5", "MIM", "NW", "Offgrid", "TM1", "TM2", "TV1", "TV2", "V1", "V2", "V3", "V4", "Via1 upper-landing containment (curated)", "Via2 upper-landing containment (curated)", "Via3 upper-landing containment (curated)", "Via4 upper-landing containment (curated)", "pSD"]`

**analog**
- `coverage.layers_in_stream_without_rules`: `["8/1", "8/2", "9/0", "10/1", "10/2", "24/0", "26/0", "28/0", "30/1", "33/0", "41/0", "51/0", "67/1", "67/25", "99/30", "99/31", "111/0", "126/1", "128/0", "129/0"]`
- `coverage.rules_skipped`: `[]`
- `coverage.deck_scope`: `["Act", "Cnt", "Cont upper-landing containment (curated)", "Gat", "M1", "M2", "M3", "M4", "M5", "MIM", "NW", "Offgrid", "TM1", "TM2", "TV1", "TV2", "V1", "V2", "V3", "V4", "Via1 upper-landing containment (curated)", "Via2 upper-landing containment (curated)", "Via3 upper-landing containment (curated)", "Via4 upper-landing containment (curated)", "pSD"]`
