# TX core record, 2026-12-08 (source commit be27689)

Append-only. Re-run with `layout/analog/tx/scripts/tx-core-regen.sh` into a new
dated directory, then `scripts/analog-lvs-regen.sh tx` for the per-cell
evidence. Supersedes `2026-12-05-d39b1a3` as the newest TX record. New here:
the HBT cells `bias` and `predriver` are routed from explicit per-net route
plans (issue #127), each with DRC evidence; no engine at the pin extracts
`npn13G2`, so they have no LVS match and the gates that stand in for it are
recorded below. `tx_lvl_cml2cmos` and `ffe_en` keep their plans: this record's
GDS draws the same geometry as the 2026-12-05 record (same polygon count, area
and bbox on every layer; the streams differ only by their timestamp), and
their DRC + LVS evidence is re-run here. `mux2to1_cml` and `driver_ffe` are
shelf-packed as before: **placement and pins only, no routing**, geometry
unchanged from the 2026-12-05 record.

## `bias` and `predriver`: the plans

Both cells compose through `gen_tx_core.Plan`: every `npn13G2` block goes
through `layout_common.hbt_terminal_bridges` first, every net is an explicit
plan, and three gates run before the GDS is published.

**HBT terminal bridges.** `klt gen bjt_array` (npn13G2) exposes each column's
C, B and E as a 0.16 um Metal1 pad, with the emitter's own Metal2 bar 0.24 um
from the C pad. Before composition the generator draws, into the block's own
GDS: a Metal1 bridge across every column's C pads, one across the B pads, and
a Metal2 bridge across the emitter bars (the foundry via array joins each bar
to its E pad). It asserts the foundry pad pattern column by column before
drawing, then that each bridge is one polygon chain over every pad it must
carry and that every emitter pad reaches its Metal2 bar through a via. The
block's ports are then, per terminal: `C_W`/`C_X`, `B_W`/`B_X` (Metal1, at the
block's west and east ends) and `E_W`/`E_X` (the emitter Metal2), plus the
stubs a plan asks for -- `B_S1` here, a Metal1 stub south of the base bridge
in the gap between the second and third columns (0.40 um wide, reaching 1.2 um
below the block, its port on Metal1). The bridge is what ties the columns of a
multi-emitter device together; the router only ever lands on a port.

**`bias`** (4 devices, 3 ports). Floorplan: the reference HBT `XQref` (1
column) at the west, the `vbn` capacitor `XCvbn` east of it, the `vdd`
resistor `XRref` above both (`mirror_x`, so its `vbn` end is its west one),
the emitter resistor `XRer` below the capacitor, the substrate-tie strap at the
south-west. An HBT-only cell has no NWell, so it carries the substrate strap
alone (`default_tie_blocks(well=False)`). Planes: metal2 = `vbn`, `er`;
metal3 = `vss`; the capacitor terminals take `vbn` up to TopMetal1 and `vss`
up to Metal5. Cell bbox `[-5.05, -16.55, 49.41, 32.8]` um.

**`predriver`** (7 devices, 7 ports). Floorplan: the input pair `XQ1` (`outn`)
and `XQ2` (`outp`), 4 columns each, with the tail `XQt` between them, one row
6 um apart; the tail resistor `XRe` below `XQt`; above, the loads `XRL2`
(`outn`, west) and `XRL1` (`outp`, east, `mirror_x`) with the `vdd` resistor
`XRS` between them; the substrate-tie strap at the south-west. Planes:
metal2 = `vss`, `e`, `et`, `outn`, `outp`; metal3 = `vl`. Each input emitter
leaves its block sideways and rises onto the tail's C bridge at the near end;
the plan names the `XQt.C_W`-`XQt.C_X` leg on the bridge itself, which is how
it tells gen-compose that the tail's four collectors are one node. The three
base pins (`inp`, `inn`, `vbn`) sit on the stubs. Cell bbox
`[-6.55, -18.8, 110.4, 30.4]` um.

| Item | `bias` | `predriver` |
|---|---|---|
| Nets / devices / ports | 4 / 4 / 3 | 10 / 7 / 7 |
| Nets drawn by planned legs | `vbn` (4 legs), `er` (1), `vss` (2): 7 legs, 0 unrouted | `e` (3), `et` (1), `vss` (1), `outn` (1), `outp` (1), `vl` (2): 9 legs, 0 unrouted |
| Single-terminal nets (cell port on one pin, nothing to route) | `vdd` | `vdd`, `inp`, `inn`, `vbn` |
| Planes | metal2: `vbn`, `er`; metal3: `vss` | metal2: `vss`, `e`, `et`, `outn`, `outp`; metal3: `vl` |
| Route length | vbn 60.4, vss 99.5, er 17.5 um | vl 146.6, vss 86.0, e 48.5, et 23.9, outp 26.9, outn 26.8 um |
| Plan is the netlist | 4 devices, 9 terminals, 4 nets, 3 ports | 7 devices, 17 terminals, 10 nets, 7 ports |
| Drawn metal | 4 nets, 11 pins on 4 components | 10 nets, 19 pins on 10 components |
| Body ties | 1 substrate tie, 0 well ties, 0 NWell | same |
| DRC | `bias/drc.report.json`: `status: clean`, bound to `bias.gds` | `predriver/drc.report.json`: `status: clean`, bound to `predriver.gds` |
| LVS | `bias/lvs.report.json`: `mismatch` by construction (below) | `predriver/lvs.report.json`: same |

## The three gates (what stands in for LVS on an HBT cell)

`klt lvs` at the pin cannot match an HBT cell: the reference's `npn13G2` call
is unresolved and the layout side extracts no HBT
(`layout/analog/hbt-recognition`). Neither the leg gate nor the connectivity
gate reads the netlist, so on their own they prove only that the metal is the
plan. The generator therefore runs, in order:

1. **The plan is the netlist** (`layout_common.assert_plan_is_netlist`, before
   anything is composed): every netlist device is placed, each of its drawn
   terminals sits on the node the netlist gives it (`call_nodes` against
   `NETLIST_TERMINALS`), no net is planned that the netlist lacks or left
   without a pin, each subckt port is a cell pin on its own net, and each tie
   strap taps its rail. This now runs on the two CMOS cells too, and passes
   with their existing plans (`tx_lvl_cml2cmos` declares its two
   single-terminal gate nets so its plan lists every netlist net; its compose
   request is unchanged).
2. **The legs drawn are the legs planned** (`assert_plan_followed`): 0
   unrouted legs in both `compose.response.json`; a rejected, substituted or
   missing leg fails the build.
3. **The drawn metal is the net list** (`metal_components` +
   `assert_nets_connected`, on the composed GDS before it is rewritten): a
   union-find over the merged conductors of Metal1..Metal5 and TopMetal1,
   joined only where a via cut overlaps both neighbouring planes. Every pin
   of a net sits on one component, and no component carries two nets' pins.

What these gates do not check: the device parameters (they come from the same
netlist line the plan is checked against, through `gen_params`), the
resistance or capacitance of a drawn device, and parasitics.

## LVS on the HBT cells: a mismatch by construction, and what the run still says

`bias/lvs.report.json` and `predriver/lvs.report.json` are written for
information only and gate nothing (`scripts/analog-cell-evidence-lib.sh`
holds these cells to `analog_drc_verify`; they move to the LVS-gated list
when an engine at the pin extracts the device). Both report `mismatch`:
`reference.unresolved_subckt_call` (`QREF`, `XQ1`, `XQT`, `XQ2` call
`NPN13G2`, not defined to the engine), so the circuit cannot be paired and
every anchored pin hint is rejected. The extracted layout has as many nets as
the reference -- 4 against 4 (`bias`), 10 against 10 (`predriver`) -- and the
passives count by class on both sides (`rsil` 2/2 and `cap_cmim` 1/1; `rsil`
4/4, W and L compared). That count is not a verdict, but it is sensitive,
which the controls below show through a second engine.

## Negative controls (scratch copies of this record's GDS; not committed)

Drawn-metal gate (`metal_components` + `assert_nets_connected` on the perturbed
copy, the plan read back from this record's request):

- **Open.** Subtract a 1 x 1 um window from the `vss` trunk (Metal3 in
  `bias`, Metal2 in `predriver`) west of the resistor: `vss: its 3 pins lie on
  2 metal components` (`bias`), `its 2 pins` (`predriver`).
- **Short.** Insert one Metal1 shape across the tail's emitter pad and C
  bridge: `er is shorted to vbn at XQref.E_X; ... at XRer.R0_A` (`bias`),
  `et is shorted to e at XQt.E_W; ... at XRe.R0_A` (`predriver`).
- **The same two copies through `klt lvs`** (independent of the gate's own
  union-find): the extracted layout has 5 nets for 4 after the open and 3 for
  4 after the short (`bias`); 11 for 10 and 9 for 10 (`predriver`).

DRC (`klt drc --deck sg13g2`, the record's own request):

- Copy every top-level Via1 shape 0.10 um east: `violations`, 7 `via1.width.1`
  markers (`bias`), 12 (`predriver`) -- one per via polygon -- so `clean` is
  not vacuous for this deck on these GDS.
- Move every top-level Via1 shape 0.10 um east: still `clean`; 0.20 um:
  `violations`, 4 (`bias`) and 9 (`predriver`) `metal1.enclosing.via1.1`
  markers. The router's landings carry between 0.10 and 0.20 um of enclosure
  margin in Metal1. The deck's checked-rule list carries the lower metal's
  enclosure per via level (`metal1.enclosing.via1.1`, `metal2.enclosing.via2.1`, ...)
  and none for the metal above a via (`metal2.enclosing.via1` and the like);
  not investigated here.

Plan gate (`test_layout_common.py`): the bias plan with the emitter wired to
`vbn`, a device the plan never places, a renamed net, a tie off its rail and a
pin on two nets are each refused naming the terminal or net.

## The CMOS cells and the shelf-packed cells

`tx_lvl_cml2cmos`: DRC `clean`; LVS `match`, 9/9 devices, 9/9 nets, 5 pins
anchored. `ffe_en`: DRC `clean`; LVS `match`, 12/12 devices, 12/12 nets, 9
pins anchored, the resistor W and L compared under the 0.00002 tolerance as in
the 2026-12-05 record. Both reports are bound to this record's GDS and to
`design/tx/netlists/<cell>.spice` by hash (`scripts/check-analog-lvs-fresh.sh`
and `scripts/check-ci.sh fresh` axes 7-8 select this record). The drawn-metal
gate also runs on both: 9 nets, 28 pins on 9 components (`tx_lvl_cml2cmos`);
12 nets, 35 pins on 12 components (`ffe_en`). What the `ffe_en` match does
and does not verify is unchanged from `2026-12-05-d39b1a3/record.md`.

`mux2to1_cml` and `driver_ffe` draw the same geometry as the 2026-12-05
record (same polygon count, area and bbox on every layer): placement and pins
only, no routing, no DRC/LVS claim.

Provenance: klt 0.9.0 (`5dbbad05`, the repo pin), KLayout 0.30.14 against the
tested 0.30.12 (`klayout_version_mismatch: true`; verdicts unaffected), deck
content hash
`sha256:1c95db40596afc5412e216009bcf0b775d1d74895b32738447eccbc76336dd15`.
`bias.gds` is `9cdb0ec46d2b45481fe62ac77f3124aafb8e17369f14a9bba4392d62da3f630b`,
`predriver.gds` is
`54bb378812f973885f13f52912db0cee3013d646c15eb3180619a2076c7c6245` (sha256).

## What is not routed here

`mux2to1_cml`, `driver_ffe`, the three RX HBT cells, the pad cells, the
top-level interconnect and the core-to-pad seam stay with #127; partition-level
LVS stays with #128. The item-2 attestations are not regenerated in this
record. No claim that T1 item 4 (analog) is met.

## Erratum (2026-12-10, PR #365)

Every DRC `clean` above and in this record's `drc.report.json` files is a `klt
drc --deck sg13g2` verdict and held only under that curated deck, which
transcribes none of the foundry's implant-enclosure rules. Under the PDK's own
deck (IHP-Open-PDK v0.3.0 `run_drc.py`, main table, `--run_mode=flat
--no_density --mp=1`) the substrate-tie strap this record draws in `bias`,
`ffe_en`, `predriver` and `tx_lvl_cml2cmos` -- pSD coincident with its Activ --
fails `pSD.c1` (min. pSD enclosure of P+Activ in PWell, 0.03 um; 4 markers) and
`Cnt.g2` (min. pSD overlap of Cont on pSD-Activ, 0.09 um; 2 markers):
re-measured 2026-12-10, 4 + 2 on each cell named. The same run reports further
main-table markers on the CMOS cells among them (`LU.b`), tracked in #363.

The original text and the reports above are left as written. The strap now
draws its pSD 0.03 um outside its Activ (commit 746309f, PR #365), and the records
`layout/analog/rx/records/2026-12-10-t073213-746309f` and
`layout/analog/tx/records/2026-12-10-t073249-746309f` re-record these cells
with a `foundry-drc.report.json` beside the curated reports: `pSD.c1` and
`Cnt.g2` at 0.

## Erratum (2026-12-11, PR #378)

The IHP-Open-PDK v0.3.0 main-table rerun confirmed 4 `LU.b` and 1,168 off-grid markers in `ffe_en` and 2 `LU.b` markers in `tx_lvl_cml2cmos`.
The regenerated record clears these findings.
[PR #378](https://github.com/2AMLogic/sg13g2-serdes/pull/378) · [Regenerated TX record](../2026-12-11-t043242-c1456fd/record.md)
