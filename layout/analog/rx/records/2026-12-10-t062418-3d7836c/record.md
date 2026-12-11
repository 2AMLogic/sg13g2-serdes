# RX core record, 2026-12-10 (source commit 3d7836c, directory `t062418`)

Append-only. Re-run with `layout/analog/rx/regen.sh` into a new dated directory
(`records/<date>-t<HHMMSS>-<sha>` from this record on: the time infix keeps
generation order equal to name order), then `scripts/analog-lvs-regen.sh rx`
for the per-cell evidence. Supersedes `2026-12-10-9b43288` as the newest RX
record. New here: `clk_buf_quad` is composed from an explicit per-net route
plan (issue #127, `gen_rx_cells.build_clk_buf_routed`). `latch_cml` and
`lvl_cml2cmos` keep their plans: this record's GDS draws the same geometry as
`2026-12-10-9b43288` (per-layer XOR empty for both) and their DRC (+ LVS for
`lvl_cml2cmos`) evidence is re-run here. `ctle` is unchanged from the earlier
record: placed and labelled, routing partial, nets with an HBT terminal
unrouted -- it stays with #127.

## `clk_buf_quad` (20 devices, 10 ports, 18 nets)

Two chains, I at the west and Q a pure translation of it 49.3 um east; each is
two rows of one differential pair (`XQa | XQb`, 6 um apart), stage 1 at y = 0
and stage 2 at y = 14, both centred on the chain's x. Each tail resistor sits
below the gap between its pair; the four loads sit above the rows, the outer
pair (`RL*1a`, `RL*1b`) beside the chain's outer lanes and the inner pair
(`RL*2a`, `RL*2b`) beside stage 2's collector verticals, the b side the mirror
image of the a side. The substrate tie is below chain I's first tail. Cell
bbox `[-5.74, -12.47, 91.84, 26.73]` um.

Planes: metal2 = the emitter nets (the pair's emitters joined across the gap
on the emitters' line, one drop at the gap centre to the tail), the m lanes
2.4 um outside each chain (stage 1's collectors up to stage 2's bases and to
the outer loads) and the stage 2 collectors (one node on the C bridge from
the `C_W` / `C_X` port to its north stub, then up the stub to the inner load);
metal3 = vdd (one run at y 26.52 through the inner loads' vdd pads, the outer
loads' pads risen onto it) and vss (a vertical 2.4 um east of each chain's gap
centre, one leg at every tail's vss pad and at the tie). No two metal2 nets
cross, and neither metal3 run meets another.

Pins: `b180`, `b0`, `b270`, `b90` on stage 2's `C_W` / `C_X` (the west and
east edges of the rows); `ck0`, `ck180`, `ck90`, `ck270` are single base
terminals labelled on their device port (nothing to route); `vdd` on
`RLi1a.R0_A`, `vss` on `TIE_VSS.TAP`.

| Item | `clk_buf_quad` |
|---|---|
| Nets / devices / ports | 18 / 20 / 10 |
| Nets routed / pin-only | 14 / 4 |
| Legs planned / drawn | 35 / 35 (0 unrouted, 0 router-substituted) |
| Planes | metal2: `ti1`, `ti2`, `tq1`, `tq2`, `min`, `mip`, `mqn`, `mqp`, `b180`, `b0`, `b270`, `b90`; metal3: `vdd`, `vss` |
| Route length | vss 158.4, vdd 103.6, `min` / `mip` / `mqn` / `mqp` 42.6 each, the emitter nets 19.6 each, the outputs 15.8 each (um) |
| Plan is the netlist | 20 devices, 48 terminals, 18 nets, 10 ports |
| Placed blocks | 21, 0 overlapping pairs |
| Drawn-metal gate | 18 nets, 53 pins, 18 components (no open, no short) |
| Substrate ties / well ties | 1 / 0 |
| DRC `klt drc --deck sg13g2` | `clean`, 0 violations over 24 rules (bound to the GDS by hash) |
| LVS `klt lvs` | `mismatch`, informational (see below) |

`clk_buf_quad.gds` sha256
`21ae51ad7307962705f4e4fcf61a804a3076550d8cad08560260b01e2ac97c6f`.

## What stands in for an LVS match

As for the other HBT cells: no engine at the klt 0.9.0 pin extracts
`npn13G2`, so `clk_buf_quad/lvs.report.json` is written for information only
and gates nothing (`ANALOG_DRC_CELLS` lists the cell; `analog_drc_verify` is
its gate). Stand-ins, in `compose_routed_cell`:

1. `assert_plan_is_netlist` (20 devices, 48 terminals, 18 nets, 10 ports: the
   plan is the netlist, terminal by terminal).
2. `assert_plan_followed` (every planned leg drawn as planned).
3. `assert_blocks_disjoint` (new with this record: no two placed blocks' drawn
   geometry overlaps on any drawing layer).
4. `metal_components` + `assert_nets_connected` (the drawn metal is the net
   list).

The plan is read off the netlist rather than named: `build_clk_buf_routed`
takes each device's nets from the subckt and asserts the shape it was written
for (a pair on one emitter net into its tail, each collector into its load,
stage 2 steered by stage 1's collectors). A netlist that changes shape (for
example #278's series returns) is refused, not mis-routed.

**Why the third gate exists.** A draft of this plan placed two loads of
different chains 1.02 um apart (`RLq1a` over `RLi1b`). Their GatPoly and
Metal1 pads did not touch, so only the resistor bodies overlapped, on layers
the curated deck has no rule for (24/0, 111/0, 128/0, listed under
`layers_in_stream_without_rules`). The draft passed the other three gates,
`klt drc --deck sg13g2` and the PDK's own rule deck. The new gate reads every
placed block's shapes back from the composed GDS and refuses it. All nine
previously routed cells pass it unchanged.

## Negative controls (scratch copies of this record's GDS; not committed)

Drawn-metal gate (`metal_components` + `assert_nets_connected`, the plan read
back from this record's request; 84 conductor nodes as drawn), each with the
same copy through `klt extract --deck sg13g2`, an engine independent of the
gate's union-find:

- **Open.** Subtract a 2 x 1 um window from the Metal3 `vss` vertical between
  the tie and the first tail: `vss: its 5 pins lie on 2 metal components`;
  the extraction has 19 nets for 18 (`Rti1` and `Rti2` on an unnamed net).
- **Short.** Insert one Metal2 bar between the `min` lane and `b180`'s
  vertical: `b180 is shorted to min at XQi2a.C_W; ... at RLi2a.R0_B`; the
  extraction has 17 nets, the two merged as `b180|min`.
- **Overlapping blocks.** Put `RLq1a` back where the draft had it, 1.02 um
  east of `RLi1b`'s west edge, so that only the two bodies overlap:
  `placed blocks overlap: RLi1b and RLq1a overlap on 24/0 over 0.412 um^2;
  ... 111/0 ...; ... 128/0 ...`. The same copy passes the drawn-metal gate
  and `klt drc --deck sg13g2` (`clean`, 0 violations); the PDK's deck reports
  50 markers, the device generators' own (below); the extraction has 11
  resistors for 12, the two bodies drawn as one.

`klt lvs` on the same copies (layout-side counts, nets / devices): as drawn
18 / 12, open 18 / 11, short 17 / 11, overlapping blocks 18 / 11. Not a
verdict, but each perturbation moves it.

DRC (`klt drc --deck sg13g2`, the record's own request):

- Copy every top-level Via1 shape 0.10 um east: `violations`, 37
  `via1.width.1` markers -- one per via polygon -- so `clean` is not vacuous
  for this deck on this GDS.
- Move every top-level Via1 shape 0.20 um east: `violations`, 32
  `metal1.enclosing.via1.1` markers.

Plan gate (`test_layout_common.py`): this record's request and response are
replayed by the committed-record tests (legs drawn are the legs planned, a
leg cut from the response is named, the plan is the netlist, no two blocks
overlap).

## The PDK's own rule deck (informational, not a verdict)

IHP-Open-PDK v0.3.0's `run_drc.py` (KLayout 0.30.12, `--run_mode=flat
--no_density --mp=1`) on `clk_buf_quad.gds`: 54 markers, none on a metal,
via, pin or grid rule. Main rule set, 6: `pSD.c1` x 4 and `Cnt.g2` x 2, all in
the substrate-tie strap -- the bare `tie_vss.gds` gives the same 6 (filed as
#359). Residual rule set (which the PDK marks as not verified or tested), 48:
`Rsil.a`, `Rsil.f` and `Rsil.e` x 2 on each of the 12 default resistor
bodies -- the bare `Rti1.gds` gives the same 4. The bare `XQi1a.gds` and
`XQi2a.gds` give 0. So the routing of this record adds no marker under the
PDK's deck. The committed `latch_cml.gds` gives 22 = 4 x 4 + 6 on the same
terms. This repo's DRC verdict is the curated deck with its coverage
disclosure; the two decks are not interchangeable.

## Not claimed

The plain `R` devices of `rx_top.spice` are drawn as default `res_array`
bodies, as in every earlier RX record: their SPICE values are not drawn (each
extracts as a 2.0 x 0.42 um `rsil` of 54 ohm; the netlist says 85, 100 or 225
ohm). No extraction, capacitance, or 5 GHz claim (#94); no T1 item 4 (analog)
claim -- partition-level LVS is #128.

## The other cells

`lvl_cml2cmos`: DRC `clean`; LVS `match`. `latch_cml`: DRC `clean`, no LVS
verdict at the pin (plan gates: 10 devices, 26 terminals, 12 nets, 8 ports;
12 nets, 29 pins on 12 components; 11 blocks, 0 overlaps). `ctle`: unchanged,
no routing claim. Both partitions' nine routed cells were regenerated with
the new gate through the committed generators: geometry identical to the
committed records (per-layer XOR empty), ctle's and the two other RX cells'
`summary.json` entries unchanged except for the new `placement` digest.

## What is not routed here

`ctle`, the pad cells, the top-level interconnect and the core-to-pad seam
stay with #127; partition-level LVS stays with #128. The item-2 attestations
are not regenerated in this record.

Provenance: klt 0.9.0 (the repo pin, `5dbbad05`), KLayout 0.30.14 against the
tested 0.30.12 (`klayout_version_mismatch: true`; verdicts unaffected), deck
content hash
`sha256:1c95db40596afc5412e216009bcf0b775d1d74895b32738447eccbc76336dd15`.

## Erratum (2026-12-10, PR #365)

The section on the PDK's own rule deck above already counts the `clk_buf_quad`
markers and files them as #359; what it leaves unsaid is the standing of the
`clean` beside them.

Every DRC `clean` above and in this record's `drc.report.json` files is a `klt
drc --deck sg13g2` verdict and held only under that curated deck, which
transcribes none of the foundry's implant-enclosure rules. Under the PDK's own
deck (IHP-Open-PDK v0.3.0 `run_drc.py`, main table, `--run_mode=flat
--no_density --mp=1`) the substrate-tie strap this record draws in
`clk_buf_quad`, `latch_cml` and `lvl_cml2cmos` -- pSD coincident with its Activ
-- fails `pSD.c1` (min. pSD enclosure of P+Activ in PWell, 0.03 um; 4 markers)
and `Cnt.g2` (min. pSD overlap of Cont on pSD-Activ, 0.09 um; 2 markers):
re-measured 2026-12-10, 4 + 2 on each cell named. The same run reports further
main-table markers on the CMOS cells among them (`LU.b`), tracked in #363.

The original text and the reports above are left as written. The strap now
draws its pSD 0.03 um outside its Activ (commit 746309f, PR #365), and the records
`layout/analog/rx/records/2026-12-10-t073213-746309f` and
`layout/analog/tx/records/2026-12-10-t073249-746309f` re-record these cells
with a `foundry-drc.report.json` beside the curated reports: `pSD.c1` and
`Cnt.g2` at 0.

**Erratum (2026-12-11, commit 3e290fe).** This record pins `design/rx/netlists/lvl_cml2cmos.spice` at SHA-256 `802fe8bcc7f3bb904d6b716b04c920826d3ad6d0f53f5d9a2e7f9d8612226175`. The revised converter at `3e290fe` has SHA-256 `bf35af1ab41c1963d609a56333486401e582b6fdbfc6b15d0d7bd05072ebed35`. The LVS report compares the archived layout with the original MOS reference. The HBT pair, collector loads and CMOS inverter need a new layout and physical verification.
