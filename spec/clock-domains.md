# Clock domains and stage boundaries (evidence gate G3, row R2)

**Status: evidence index for a PROPOSED spec.** This is the per-stage clock-domain
list for [issue #241][g3]. Evidence gate G3 for R2 asks for the clock, data
rate and circuit family of each TX and RX stage, plus a PVT, post-layout STA
or SPICE record for each CMOS stage clocked at ≥1.25 GHz and each converter. It does not assign
the stages DR-008 leaves open, does not relax R2 or DR-001, and is not a decision
record. A conflict named here is resolved by a new decision record, not by editing
this file's findings. The original index cites line numbers at `f9dd877`. The 2026-11-26
update in PR #254 includes the TX rate decision and converter layout records
present at `1907cd5`. All timing figures come from simulation.

[g3]: https://github.com/2AMLogic/sg13g2-serdes/issues/241

**Stage-assignment pointer (2026-12-19, PR #346; updates the 2026-12-08
pointer).** [DR-008 decision 1](decisions/DR-008-stage-boundaries.md), ratified
by the 2026-12-06 ruling on #253 subject to current ratification keys, assigns
TX and RX S4 to S1 and the divider chain to HBT CML, with level converters
at the word boundary. At the proposed 16:1 rate that boundary carries 32 RX
sample wires (16 data, 16 edge), 16 TX data wires and the word clock. The
625 MHz rate and its CMOS timing feasibility remain proposed. The historical
rows from PR #254 (merged 2026-12-08) are retained below, with dated corrections
to their family, converter-placement and wire-count findings. The S1 to S3
circuits, divider, word-boundary converters and timing evidence remain open.
The current R2 boundary-check answer is in [Gate G3 status](#gate-g3-status).

**R2 evidence gate G3 is open on [#238][r2-tracker].** The [gate table](#gate-g3-status)
lists the outstanding evidence. The TX S4 CML mux and RX CML samplers use a 5 GHz clock.
No implemented **CMOS serializer or deserializer stage** is clocked at or above
1.25 GHz. R2 assigns the 5 GHz clock path to HBT CML. Whether that clause
covers the CMOS squarer inside the TX mux remains open. The RX converter is
combinational and drives 5 Gb/s per wire into an unimplemented deserializer.
Both converters lack timing requirements and extracted timing results. The latch-driven RX
`d0` path misses its first-look bounds at 43 of 45 schematic corners even with
favourable half-rate input timing. The 2 archived passes are not numerically
verified: the 90 % rise time at one of them crosses 100 ps at a finer
transient step, so the pass count is inconclusive. The 625 MHz TX clock-converter report labels
all 45 corners “pass” with zero measurement limits. The TX mux with 8 µm
second-inverter NMOS devices missed switching at two slow, low-supply corners
with 0.4 Vpp per clock input. The [December 31 sizing record](../sim/tx/records/20261231-074500-30b4148a-mux-inv1/record.md)
covers the later cell with ideal clock drive.

## Rates

DR-001 targets 10 Gb/s using a 5 GHz half-rate clock. One unit interval
(UI) is 100 ps. A 2:1 stage clocked at *f* (DDR, both edges)
takes wires at *f* Gb/s and produces wires at 2*f* Gb/s. DR-008's stage table
counts the same way. The 16-bit word moves at 5 GHz / 8 = 625 MHz, 1.6 ns per
word, 625 Mb/s per wire. "Clock" and "data rate per wire" are separate columns
below because a CMOS stage at a 2.5 GHz DDR clock carries 5 Gb/s per wire
while the 625 MHz word registers carry 625 Mb/s per wire (one bit per clock,
not DDR): the clock says what the standard cells must toggle at, the wire
rate says what the converter must pass. Qualifying R1 requires the complete
link to achieve R15's extrapolated BER ≤10⁻¹² over R14 (CH-A) at that rate.
The internal S4 clock-swing screens qualify neither the 10 Gb/s lane nor its
proposed 5 Gb/s fallback.

## TX stage list

Instances are in [`design/tx/netlists/tx_top.spice`](../design/tx/netlists/tx_top.spice);
`tx_word` is in [`rtl/serdes_digital_top.v`](../rtl/serdes_digital_top.v).

| Stage | Instance | Clock | Data rate per wire, in -> out | Circuit | DR-001 | DR-008 | Status |
|---|---|---|---|---|---|---|---|
| S4, 2:1 to the line | `Xmux_main` (L25), `Xmux_post` (L26), cell [`mux2to1_cml`][mux-cell] | 5 GHz, `ckp/ckn` | 5 -> 10 Gb/s; four 5 Gb/s differential inputs: `da`, `db` (even/odd UI) and `dpa`, `dpb` (the same two delayed by one UI) | HBT CML data pairs. On each clock leg, two CMOS inverter stages drive a MOS tail gate (`sqa` → `XMTa`, `sqb` → `XMTb`) | decisions 2 and 3 assign the final 2:1 mux to CML | S4 "consistent" for the data path | implemented. **Clock-path conflict with [R2](target-spec.md)**, which specifies HBT CML at 5 GHz and CMOS ≤625 MHz |
| S3, 4:2 | none | 2.5 GHz | 2.5 -> 5 Gb/s; must deliver the four streams above | CML proposed (B1) | 16:1 table: last two stages CML; decision 3: CMOS below 625 MHz | **conflict** (DR-001 prose vs R2; B1 proposes CML) | not implemented |
| S2, 8:4 | none | 1.25 GHz | 1.25 -> 2.5 Gb/s | unassigned (B1 proposes CML) | its 8:1 row calls 1.25 GHz "too fast for the CMOS standard cells" | **gap** (unassigned) | not implemented |
| S1, 16:8 | none | 625 MHz | 625 Mb/s -> 1.25 Gb/s | unassigned (B1 proposes CML) | silent; the RTL port comment says "to the CML serialiser, 625 MHz" | **gap** (unassigned) | not implemented |
| Word, TX | `tx_word[15:0]`, output of `u_lb` (`serdes_digital_top.v` L23, L68) | 625 MHz, `clk` | 16 wires at 625 Mb/s | CMOS standard cells | decision 3 and 4 | "Word: CMOS, assumption" | implemented (RTL, synthesized, routed) |
| TX clock converter | `Xlvl` (L31), cell `tx_lvl_cml2cmos` | 625 MHz on `ckdp/ckdn` under proposed B1 | n/a (clock), output `ckd_cmos` | thin-oxide MOS | decision 3: boundary at "the first divided clock" | B1 proposes conversion at the word clock | implemented; intended connection to `serdes_digital_top.clk` unwired |
| TX word-data converter | none | 625 MHz | 16 x 625 Mb/s, CMOS -> CML | proposed | decision 3 leaves it "a design item" | B1 item 1 | **proposed only**, no implementation |

**2026-12-19 correction (PR #346).** The TX S3 "conflict" between DR-001
prose and R2, and S2/S1 "gap (unassigned)" entries above are superseded by
DR-008 decision 1 and the reconciled DR-001 decision 3. S3 (2.5 GHz), S2
(1.25 GHz) and S1 (625 MHz) are assigned HBT CML and remain unimplemented.
The TX clock and word-data converter placements are at the word boundary,
superseding the quoted "first divided clock" and proposed-only placement
wording. The 625 MHz rate remains proposed. The clock converter connection
is unwired and the word-data converter circuit remains missing. S4's
implemented CMOS squarers still conflict with the R2 clock-family assignment.

**2026-11-26 (PR #254).** The [proposed TX clock decision][tx-rate] identifies
the word-clock input of the digital partition as the consumer, conditional on
DR-008 B1. The divider and top-level connection remain to be implemented.

[tx-rate]: decisions/DR-014-ckd-cmos-rate.md
[tx625]: ../sim/tx/records/20261123-035024-5214c04-mos/record.md
[tx2500]: ../sim/tx/records/20261110-224611-4092fc2-mos/record.md
[mux-cell]: ../design/tx/netlists/mux2to1_cml.spice
[mux-report]: ../sim/tx/records/20261123-211956-ee22e3c-vce/tx_mos_mux2to1_cml.report.json
[mux-pins]: ../sim/tx/records/20261123-211956-ee22e3c-vce/record.md
[cold-mux]: ../sim/tx/records/20261203-192946-4dd9cdc-cold-ckswing/record.md
[rx-layout]: ../layout/analog/rx/records/2026-11-23-9f3e17c/record.md
[tx-layout]: ../layout/analog/tx/records/2026-11-23-4e3c174/record.md

The two S4 muxes are the two FFE taps, not two stages in series: `Xmux_main`
feeds the main tap through `Xpre_main`, `Xmux_post` feeds the post-cursor tap
through `Xpre_post`, and `driver_ffe` sums them. That is why `tx_top` needs
four 5 Gb/s inputs and not two. [`design/README.md`](../design/README.md)
"Interface requirements on other partitions" states the same: the serializer
must supply the even/odd streams and their one-UI-delayed copies, and `rtl/`
produces neither today.

## RX stage list

Instances are in [`design/rx/netlists/rx_top.spice`](../design/rx/netlists/rx_top.spice);
the word ports are in `serdes_digital_top.v` (L24, L25).

| Stage | Instance | Clock | Data rate per wire, in -> out | Circuit | DR-001 | DR-008 | Status |
|---|---|---|---|---|---|---|---|
| Samplers (S4 mirror) | `Xlat_d0`, `Xlat_d180`, `Xlat_e90`, `Xlat_e270` (L25, 27, 29, 31), cell `latch_cml`, clocked by `Xclk` `clk_buf_quad` (L24) | 5 GHz, four phases 0/90/180/270 | 10 -> 5 Gb/s on each of four wires (`qp/qn_d0`, `_d180`, `_e90`, `_e270`) | HBT CML | decision 2 and 3: four sampling latches | S4 "consistent" | implemented |
| RX converter, data and edge | `Xlvl_d0`, `Xlvl_d180`, `Xlvl_e90`, `Xlvl_e270` (L26, 28, 30, 32), cell `lvl_cml2cmos` | none (combinational) | 5 -> 5 Gb/s CMOS on each of `d0`, `d180`, `e90`, `e270` | thin-oxide MOS | decision 3: boundary at "the first divided clock" (2.5 GHz) | **conflict**: B1 item 1 puts the RX converter at the 16 x 625 Mb/s word | implemented at 5 Gb/s |
| S3 mirror, 1:2 | none | 2.5 GHz | 5 -> 2.5 Gb/s on each of the four wires | unassigned | decision 3 puts the boundary at the first divided clock | B1 proposes CML; following the implemented converter would require CMOS at 2.5 GHz, in conflict with R2 | not implemented |
| S2 mirror, 1:2 | none | 1.25 GHz | 2.5 -> 1.25 Gb/s | unassigned | 1.25 GHz family unspecified | B1 proposes CML | not implemented |
| S1 mirror, 1:2 | none | 625 MHz | 1.25 Gb/s -> 625 Mb/s | unassigned | 625 MHz stage family unspecified | B1 proposes CML down to the word boundary | not implemented |
| Word, RX | `rx_data_word[15:0]`, `rx_edge_word[15:0]` (`serdes_digital_top.v` L24, L25) | 625 MHz, `clk` | 32 wires at 625 Mb/s (16 data, 16 edge) | CMOS standard cells | decision 3 and 4: a 16-bit word; the edge samples are not mentioned | "Word: 16 wires"; the 16 edge wires are not addressed | implemented as RTL ports; fed by a bench model only |

**2026-12-19 correction (PR #346).** The RX converter's quoted DR-001
first-divided-clock placement and DR-008's quoted 16-wire word are
superseded. Decision 1 places the converters after the HBT CML S1 mirrors:
32 CML-to-CMOS sample-wire converters (16 data, 16 edge) plus the word clock
at the proposed 625 MHz boundary. S3, S2 and S1 mirrors are assigned HBT CML,
superseding their "unassigned" and "B1 proposes CML" cells. The conflict with
the implemented four sampler-output converters at 5 Gb/s persists. Building
CMOS stages behind those converters would violate the chosen partition.
The CML deserializer and 32 word-boundary sample-wire converters remain
unimplemented.

The implemented RX stops at the converter outputs. Four 5 Gb/s streams hold the
10 Gb/s data and the 10 Gb/s edge samples (one sample per 200 ps per latch);
the RTL needs 32 bits per 1.6 ns, which is three 1:2 stages per stream. No
circuit in `design/` or `rtl/` performs them: the deserializer is a bench
model in `rtl/tests/test_top.py` (`rtl/README.md`, "Scope").

## Dividers and clocks

| Item | Where | Frequency | Status |
|---|---|---|---|
| 5 GHz clock, TX | `ckp/ckn`, input port of `tx_top` | 5 GHz | from outside the block (`spec/clock-requirement.md`) |
| 5 GHz clock, RX | `ck0/ck180/ck90/ck270`, input ports of `rx_top` | 5 GHz, four phases | from outside the block |
| Divider chain 5 -> 2.5 -> 1.25 -> 0.625 GHz | none in `design/` or `rtl/` | | **gap** (DR-008 table, unassigned) |
| `ckdp/ckdn` | input port of `tx_top` | 625 MHz in the current bench | final CML divider output under proposed B1 |
| `ckd_cmos` | output port of `tx_top` | follows `ckdp/ckdn` | intended to drive the RTL word clock `clk` under B1; currently unwired |
| `clk` (word clock) | `serdes_digital_top.v` L12 | 625 MHz | no divider produces it in the committed design |

**2026-12-19 correction (PR #346).** The divider "gap (DR-008 table,
unassigned)" is superseded. Decision 1 assigns the entire 5 -> 2.5 -> 1.25 ->
0.625 GHz divider chain to HBT CML. It places `ckdp/ckdn` at the final CML
divider output and the TX clock converter at the word boundary (also the
placement in the converter mapping and evidence tables below). The proposed
16:1 rate entails 625 MHz clock conversion. The divider and top-level
connection remain unimplemented.

**2026-11-26 (PR #254).** The [TX clock decision][tx-rate] places
`ckdp/ckdn` after the last divide-by-two. The 2.5 GHz node is an intermediate
divider output under this proposal.

## Converter mapping

Each record is attributed to the one path it exercises.

| Converter | Instance, cell | Direction and signal | Rate | Record | What the record covers |
|---|---|---|---|---|---|
| TX clock | `Xlvl`, `tx_lvl_cml2cmos` (`tx_top.spice` L31) | CML -> CMOS, `ckdp/ckdn` -> `ckd_cmos` | 625 MHz under proposed B1 | [625 MHz sizing run][tx625], [2.5 GHz margin run][tx2500], request `tx_mos_tx_lvl_cml2cmos` | clock conversion with an ideal CML source at both rates |
| RX data and edge | `Xlvl_d0`, `Xlvl_d180`, `Xlvl_e90`, `Xlvl_e270`, `lvl_cml2cmos` (`rx_top.spice` L26 to L32) | CML -> CMOS, latch outputs `qp/qn_*` -> `d0`, `d180`, `e90`, `e270` | 5 Gb/s per wire | [`sim/rx/records/20261123-025944-cd608e7-mos`](../sim/rx/records/20261123-025944-cd608e7-mos/record.md), request `lvl_cml2cmos` | one instance (`Xlvl_d0`'s configuration: latch clocked by `b0/b180`) driven by the latch it loads, into 20 fF. The half-rate input settles before the sample aperture. The opposite data phase (`d180`) has no run. At a transition the settled `d0` case gives an optimistic bound on the Alexander edge samplers’ available swing and settling margin (`e90/e270`). |
| TX word data | none | CMOS -> CML at the 16 x 625 Mb/s word boundary (DR-008 B1 item 1) | 625 Mb/s per wire | none | **no implementation** at `f9dd877`: no CMOS-to-CML cell exists under `design/`, and no bench drives one |

**2026-11-26 (PR #254).** The November 23 TX record exercises `Xlvl` at the
proposed rate. The November 10 runs exercise the same clock path at four times
that rate. The TX word-data converter still has no implementation or record.

## Evidence per implemented row

The gate asks for a PVT, post-layout STA or SPICE record for each CMOS stage
clocked at >= 1.25 GHz and for each converter. "First-look bounds" are not
requirements: they are the limits a request declares so its corners grade, and
they are stated where used.

| Row | Record | Stimulus | Load | Corner set | Parasitics source | Simulation result | Applicable requirement | Verdict |
|---|---|---|---|---|---|---|---|---|
| TX S4 clock squarer (CMOS at 5 GHz) | [Current-load mux report][mux-report] and [input hashes][mux-pins] | ideal complementary 5 GHz clock, 0.4 Vpp per side | mux collector resistors return through `vlm` and `XRSm`. Mux drives predriver input, 20 fF on each predriver output | 5 MOS x 3 V x 3 T = 45 | schematic | `sq_a_max − sq_a_min` over 6–10 ns gives 0.261–1.349 Vpp across 45/45 corners. At `ss_wcs/1.080V`, differential mux output is 4.1 mVpp at −40 °C and 31.2 mVpp at 27 °C | R2 clock-family conflict. Internal swing and timing limits unspecified | **Functional failure at both corners**. Output misses the ±30 mV crossings used for edge timing. The [per-corner output peaks][mux-pins] include both errored corners |
| TX S4 squarer, historical direct-to-`vdd` load | `sim/tx/records/20261110-224611-4092fc2-mos`, `tx_mos_mux2to1_cml` | ideal complementary 5 GHz clock, 0.4 V per side (an assumption) | predriver input + 20 fF | 5 MOS x 3 V x 3 T = 45 | none (schematic) | `sqa` high 0.525 to 1.335 V, low -0.014 to 0.264 V; at 3 corners (`ss_wcs/1.080V/-40C`, `ss_wcs/1.080V/27C`, `fs_typ/1.080V/-40C`) its swing is under half of vdd | none (the clock requirement does not reach inside the cell) | partial: ideal clock, no limit, 36/45 pass, 7 fail, 2 error. **Historical load only** (see the 2026-12-03 correction below) |
| TX clock converter `Xlvl`, proposed B1 rate | [625 MHz run][tx625], `tx_mos_tx_lvl_cml2cmos` | ideal complementary CML clock, 625 MHz (1.6 ns), 300 mV single-ended, 20 ps edges | 20 fF (assumed) | 45 (5 MOS x 3 V x 3 T, ganged HBT/CAP/RES) | schematic | 45/45 reported “pass” with no limit declared. Output high 1.087 to 1.349 V, low −0.035 to −0.015 V, delay 60.557 to 215.461 ps, current 0.20 to 0.49 mA. Duty unavailable at all 45 corners because the paired edges fall in different cycles | none defined for `ckd_cmos` | partial; actual load, same-cycle duty and extracted timing remain open |
| TX clock converter `Xlvl`, 4× rate margin | `sim/tx/records/20261110-224611-4092fc2-mos`, `tx_mos_tx_lvl_cml2cmos` | ideal complementary 2.5 GHz, 300 mV single-ended, vdd-referenced CML, 20 ps edges | 20 fF | 45 (MOS corner ganged with HBT/CAP/RES) | none (schematic) | 45/45 "pass" with no limit declared: duty 27.3 to 39.2 % (typ 34.8 %); delay LH 113.7 to 210.4 ps, HL 59.6 to 129.3 ps from the input zero crossing to vdd/2; output high 68 to 101 % of vdd; Idd 0.23 to 0.56 mA | none defined for `ckd_cmos`; the +/-1 % duty in `clock-requirement.md` is on the 5 GHz clock this block receives, not on this output | archived 2.5 GHz margin data |
| RX latch and converter, `Xlvl_d0` configuration | `sim/rx/records/20261123-025944-cd608e7-mos`, `lvl_cml2cmos` | driven by `latch_cml`: ideal 5 GHz four-phase clock, opposite ±10 mV per data leg (±20 mV differential, 40 mV peak to peak). Half-rate 1010 at `dp/dn`, 200 ps/bit (400 ps period), settled throughout the sample aperture. Latch output swing 0.29 to 1.14 V differential. Single-ended `qp` midpoint 0.07 to 0.30 V below vdd | 20 fF (assumed) | 45 (MOS corner ganged with HBT/CAP/RES) | schematic, no extracted RC | 2/45 inside the first-look bounds at the archived default step, **not numerically verified** (the pass count is inconclusive; see the timestep sensitivity below). In 10 of the 43 misses the latch also falls short of its decision level | none defined (DR-008 item 3: "not sized, simulated or specified") | **latch-to-CMOS path fails its first-look bounds at 43/45**; optimistic `d0` sizing screen at half input rate. The two archived passing points are timestep-sensitive and do not establish line-rate operation |
| CMOS serializer/deserializer stage clocked >= 1.25 GHz | none exists | | | | | | | open: S3 and S2 of the RX deserializer would be CMOS at 2.5 and 1.25 GHz if built behind the implemented converter; they are not built |
| TX word-data CMOS -> CML | no cell | | | | | | | open: not implemented |

**2026-12-19 correction (PR #346).** The CMOS serializer/deserializer row
describes a hypothetical continuation behind the implemented sampler-output
converters. That S3/S2 CMOS alternative at 2.5/1.25 GHz conflicts with the
CML family assignment in decision 1. Actual CML stage timing evidence,
the S4 clock squarer conflict and the converter evidence gaps remain open.

**2026-11-26 (PR #254).** The [RX layout][rx-layout] and [TX layout][tx-layout]
each record DRC `clean` and LVS `match` for the converter cell. Both timing
benches use schematic netlists and an assumed 20 fF output load. Neither
timing run includes parasitics extracted from the routed cell.

**2026-12-03 correction (PR #254, Judge review of `caa371b`).** Two entries
in the evidence table above overstated what the archived records cover. The
archived results stand as historical evidence; the claims are qualified here.

- *TX S4 squarer row.* The 36 pass / 7 fail / 2 error count and the `sqa`
  extrema come from a mux whose two output resistors returned directly to
  `vdd`. The implementation returns them through `XRSm` and `vlm`. The
  2026-12-01 erratum in the cited record identifies the old-load `sq_a`
  table. The December 4 correction below adds the current-load swing record.
  Internal timing remains open (DR-015 owner #308). Separately, the
  0.4 Vpp-per-side figure in DR-015 and `clock-requirement.md` is a proposed
  lower bound on the mux **input** clock; the **internal** `sqa` timing and
  swing limit is unspecified.
- *RX converter rows.* The earlier wording "one covers four" is withdrawn.
  The simulated configuration is the d0-phase sizing bench (`lvl_cml2cmos.sp`:
  one `Xl` on `b0/b180` driving one `Xlvl` into 20 fF). In `rx_top.spice` four
  latches share `dp/dn` and use four clock phases; at 5 GHz the `e90` sampling
  phase is 50 ps from `d0` relative to the same data transition. Reuse of the
  cell design is established; equivalence of latch-output swing and hold-edge
  delay across the four alignments is not, and stays open unless equivalent
  stimulus and loading are demonstrated.

**2026-12-04 correction (PR #254, EE review of `a450d42`).** The November 23
TX deck and mux netlist match the [archived hashes][mux-pins]. Even at the
minimum-swing corner, the [report][mux-report] contains both `sqa` extrema
(0.524579 V high and 0.263562 V low). The RX column formerly called “q CM”
averages the maximum and minimum of `qp` over 2–3 ns. The run did not record
the pair's instantaneous common mode, `(v(qp) + v(qn)) / 2`.

**2026-12-04 correction (PR #254, review of `f26c50e`).** The missing TX
edge times coincide with a collapse in differential mux output. At the cold
`ss_wcs/1.080V` corner the second inverter drives the `XMTa` gate between
0.264 and 0.525 V. A [tail-current probe][cold-mux] on the production cell
finds only 7.21 and 6.76 µA in the two degenerated tails at 0.4 Vpp per
input. That underdrive prevents the HBT pairs from steering enough current.
The probe establishes this mechanism at −40 °C. The 27 °C point also misses
the output crossings. Internal timing and extracted behavior remain open.

**2026-12-06 correction (PR #254, EE review of `da27fc5`).** The 45-point
SPICE grids above pair each MOS corner with one HBT/passive corner. The
[specified mixed-stage PVT-full grid](target-spec.md) crosses five MOS and
three HBT families at three supplies and three temperatures (135 points).
Both RX passes use `mos_ff` paired with `hbt_bcs` at 1.320 V. The counts
describe only the simulated subset.

### RX converter record, read

The [bench](../sim/rx/lvl_cml2cmos.sp) alternates `dp/dn` every 200 ps.
For example, the 20 ps transition beginning at 2.250 ns finishes before
the roughly 100 ps sample aperture that ends at the typical 2.415 ns hold
edge. The [latch](../design/rx/netlists/latch_cml.spice) tracks through
the sample pair on `clkp` and regenerates through the cross-coupled pair
on `clkn`. In the receiver, all four latches track the same 10 Gb/s CTLE
output. At lock, a data decision at the eye centre is only about 50 ps
after a crossing on alternating line data. A 5 Gb/s output sample stream
therefore does not justify driving the latch input at 5 Gb/s.

Under [DR-001 decision 2](decisions/DR-001-architecture.md), `d0/d180`
sample alternate eye centres. Only `d0` was simulated. On a transitioning
bit the Alexander edge samplers (`e90/e270`) close near zero differential.
With equal loading and clock amplitude, the settled `d0` case is an optimistic
upper bound on available decision swing and settling margin at those crossings.
Regeneration from a smaller differential can take longer. The record supplies
no per-edge delay, metastability distribution or line-rate pass count.

First-look bounds in `sim/rx/lvl_cml2cmos.request.json`: `d0` reaches 90 % of
vdd rising and 10 % of vdd falling within 100 ps of the clock edge that closes
the latch's sample phase (half the 5 GHz period, the `latch_regen` limit). All
45 corners ran on the batch fleet (job `klt-sim-0b9e4e0f9fe7`, 0 error).
The following values use the archived transient settings (`2p 3n`). At 26
corners the output maximum exceeded vdd, by up to 34.4 mV. The typical-process
1.200 V, −40 °C point stopped only 20.3 mV below the 90 % threshold.
The revised request sets a 0.5 ps maximum step. A step-convergence check and
a new fleet grade are needed before using near-threshold results as margin.

**Timestep sensitivity (PR #254 review, 2026-12-06).** Single-corner replays
(klt 0.9.0, ngspice 47, IHP v0.3.0, this deck) change only the transient
maximum step. The timing criterion itself flips while the output peak stays
above 90 % of vdd. Hold edge to 90 % rising:

| Maximum step | `ff_bcs/1.320V/-40C` | `ff_bcs/1.320V/27C` |
|---|---:|---:|
| archived default (`2p 3n`) | 93.1166 ps | 91.0826 ps |
| 0.5 ps | 94.7242 ps | 92.4757 ps |
| 0.25 ps | 96.2904 ps | not run |
| 0.125 ps | 98.4754 ps | 96.6734 ps |
| 0.0625 ps | **101.224 ps (fails 100 ps)** | solver stopped at initialization |
| 0.03125 ps | solver stopped at initialization | not run |

The delay grows monotonically as the step shrinks and the solver fails before
a converged value appears, so the converged grade at both corners is **unknown**.
The historical count is therefore "2 of 45 at the archived default step,
inconclusive", not a verified pass count, and the full grid was not regraded.
The 43 misses are not claimed to be converged either. G3 stays open.

- 14 corners: the output never rises above vdd/2. Eleven are at 1.080 V (all
  five process corners at -40 C, four at 27 C, and `ss_wcs` and `fs_typ` at
  125 C); three are at 1.200 V (`ss_wcs` and `fs_typ` at -40 C, `ss_wcs` at
  27 C). At 10 of these 14, neither differential latch extremum
  (`lvl_q_max_v`, `lvl_q_min_v`) reaches the corresponding +0.25 or −0.25 V
  decision level used by [the latch bench](../sim/rx/README.md). At the other
  four, the latch reaches both levels and the converter still misses vdd/2.
  At `ss_wcs/1.200V/27C`, for example, the latch swings 0.62 V and the
  converter stops at 0.274 V. In total, 33 of the 43 failing paths reach
  both latch decision levels.
- 4 corners: the output crosses vdd/2 but the rising edge stops under 90 % of
  vdd (`tt_typ/1.200V/-40C` reaches 1.060 V, 88 %).
- Of the 27 corners that reach 90 %, the time from the hold edge is 86.4 ps
  (`ff_bcs/1.320V/125C`) to 210.2 ps (`ss_wcs/1.200V/125C`); 24 are over 100 ps.
  Of the 31 that reach 10 % after switching high, 66.7 ps (`ff_bcs/1.320V/-40C`) to 185.8 ps
  (`sf_typ/1.080V/125C`); 18 are over 100 ps.
- 2 of 45 are inside both bounds with full levels at the archived default
  step (historical, not numerically verified; see the timestep table above):
  `ff_bcs/1.320V/-40C` and
  `ff_bcs/1.320V/27C`. At 1.080 V and at 1.200 V, 0 of 15 each.
- Typical, `tt_typ/1.200V/27C`: output 1.215 V high, -0.030 V low; 158.4 ps
  from the hold edge to 90 % rising and 114.1 ps to 10 % falling; the output
  is high for 158.7 ps and low for 241.2 ps per 400 ps where the input is
  200/200. The 0.443 mA is the current through the one converter's supply.
  The converter draws 0.171–0.671 mA across the grid.
  R16 needs total TX, RX, CDR and pad power over PRBS-31, excluding the clock
  source.

Pulse widths at vdd/2 show distortion even at the two passing corners:
174.3/225.7 ps (−40 °C) and 190.0/210.0 ps (27 °C), high/low respectively.
Of the 27 corners reaching both rail bounds, the largest departure of either
width from 200 ps is 53.9 ps (`fs_typ/1.320V/-40C`). Four more have vdd/2
crossings with incomplete rail swing, including 74.7/325.1 ps at
`fs_typ/1.200V/27C`. The other 14 have no complete pulse.

For the current unretimed boundary, the latch holds each sampled value for
half of a 5 GHz cycle, or 100 ps. A receiver sampling by the end of hold
needs the latch-to-CMOS settling time **plus downstream setup and clock
margin** to fit that window. The bench allocates all 100 ps to reaching
90 % or 10 % of vdd. The deserializer sampling phase, setup time, input
thresholds and minimum high/low widths still need definition before that
screen can grade the interface.

## Word-clock domain, 625 MHz

The word domain is the one CMOS clock domain with post-route evidence. The
table records the November route from the bounded closure round in #197.
From `corners[]` of the in-flow report
[`layout/digital/records/2026-11-21-eec180f/report.json`](../layout/digital/records/2026-11-21-eec180f/report.json)
(`name`, `setup_slack_ns`, `hold_slack_ns`; `timing_status: constrained` in
every corner; `clock_skew_ns` 0.09047, `interconnect_corner: nom`,
`spef_sta: null`, i.e. the record's "ideal clocks, global-routing RC
estimates" model):

| corner | setup slack (ns) | hold slack (ns) |
|---|---|---|
| `fast_1p32V_m40C` | +0.63951 | +0.13524 |
| `fast_1p65V_m40C` | +0.92507 | +0.09988 |
| `slow_1p08V_125C` | **-0.73221** | +0.31988 |
| `slow_1p35V_125C` | +0.13260 | +0.20860 |
| `typ_1p20V_25C` | +0.13280 | +0.20191 |
| `typ_1p50V_25C` | +0.62616 | +0.13953 |

Setup is met at five corners and missed at slow 1.08 V / 125 C (TNS -108.556
ns there; the report's top-level `setup_violation_count` is 394). Hold is
positive in all six.
The 1.6 ns period is a synthesis constraint from the PROPOSED spec, not a
ratified number. The +0.014 ns pre-layout figure of DR-005/DR-006 is
historical. The slow-corner miss belongs to the routed word logic.

### Conditional CMOS timing estimate for S2 and S3

The [GF180 serializer decision][gf-floor] budgets launch clock-to-Q, capture
setup and adverse clock skew before adding mux delay. For an SG13G2 example,
take two `sg13g2_dfrbpq_1` flops from the [v0.3.0 PDK](../sim/pdk.json),
in `sg13g2_stdcell_slow_1p08V_125C.lib`. At the first table entries
(18.6 ps clock and data slew, 1 fF Q load), rising Q takes 0.241692 ns
(`CLK→Q/cell_rise`) and rising D setup takes 0.190725 ns
(`D/setup_rising/rise_constraint`). With zero skew this path needs
0.432417 ns before mux and routing delay.

| Candidate CMOS path | Time between launch and capture | Time left after 0.432417 ns |
|---|---:|---:|
| S2, 1.25 GHz, same edge on successive cycles | 0.800 ns | +0.368 ns |
| S3, 2.5 GHz, same edge on successive cycles | 0.400 ns | −0.032 ns |

Opposite-edge transfers with 50 % duty would have 0.400 ns at S2 and
0.200 ns at S3. Even the full-cycle S3 example misses before a mux, and S2
still needs its logic, loading and skew budget. This estimate applies to
the named cells, transitions and table point. The choice among flops,
transparent latches or custom CML, and the launch/capture phases, is open
in #253. A stage assignment needs a mapped path at its actual slew and load
or transistor-level timing for the custom stage.

**2026-12-19 correction (PR #346).** The conditional CMOS estimate above
remains evidence for the earlier alternatives. Decision 1 settles the
family choice in favour of HBT CML. The CML stage circuitry, launch/capture
phases and transistor-level timing at actual load remain to be determined.

[gf-floor]: https://github.com/2AMLogic/gf180-tmds-tx/blob/996de156ee37bc626cf3a58c941afd09b8a2b221/spec/decisions/0014-serializer-rate-ceiling-and-microarchitecture.md

The standalone `klt sta` report beside it, `sta-corners.json`, is a different
model (`clock_mode: ideal`, `geometry_source: routed`, no SPEF, no wire-load
model, no clock uncertainty). Its per-corner worst setup slack, over the
constrained endpoints only, is -0.47660 ns at `slow_1p08V_125C` (217 violating
endpoints, TNS -39.1535 ns) and +0.28679, +0.28402, +0.73045, +0.73587 and
+0.99410 ns at the other five corners; the worst path is
`u_pd/_699_/Q -> u_pd/_721_/D` at all six. **Disclosure (#239):** in every one
of the six corners `constraint_completeness.status` is `incomplete`,
`unconstrained_endpoints.count` is 43 (top-level output ports such as
`eye_ph_off[*]`, `eye_smp_off[*]`, `pi_code[*]`, which carry no setup check in
that model) and `unclocked_registers.count` is 0 (no register escapes the
setup check). A violating-endpoint count from that report is taken over the
constrained set only, and nothing here attributes the 217-versus-394
difference between the two models.

## Gate G3 status

[Issue #241][g3] closed on 2026-12-08 when PR #254 delivered the inventory.
The parent [#238][r2-tracker] tracks the remaining R2 stage and converter evidence.
The [validation plan](validation-plan.md#4-bounded-validation-and-resource-plan)
uses G2 for the word-boundary seam and G3 for 625 MHz digital timing.

[r2-tracker]: https://github.com/2AMLogic/sg13g2-serdes/issues/238

| G3 asks for | Evidence through 2026-12-06 (stage assignment updated 2026-12-19) | Closes it? |
|---|---|---|
| A per-stage clock-domain list | this document; every row traced to a netlist or RTL line | yes |
| Record for each CMOS stage at >= 1.25 GHz | No implemented CMOS serializer/deserializer stage is clocked that fast. The TX S4 CMOS squarer operates at 5 GHz in conflict with R2. The [current-load report][mux-report] gives `sqa` swing at all 45 corners (minimum 0.261 Vpp). At `ss_wcs/1.080V` the differential mux output collapses to 4.1 mVpp at −40 °C and 31.2 mVpp at 27 °C. Both miss the ±30 mV crossings. The combinational RX converter carries 5 Gb/s per wire | partially, schematic only |
| Record for the level converter | TX clock converter: 45/45 reported “pass” with no limit declared at 625 MHz, duty unavailable in 45/45; archived 2.5 GHz margin data; RX converter: half-rate `d0` screen misses at 43/45 paired corners; the 2 archived passes flip to a fail at a finer timestep (inconclusive). The edge phases have less decision margin at crossings. Line-rate phase results are missing; TX word-data converter: no cell | no |
| Post-layout | both converter layouts pass DRC and match LVS. Converter timing uses schematic netlists with an assumed 20 fF load | no |
| A requirement to grade against | RX has a 100 ps hold-window budget at this boundary. Downstream setup, pulse-width tolerance, actual load and the TX clock output limits remain unspecified (DR-008 item 3) | no |
| The 1.25 GHz and 2.5 GHz stages assigned | **2026-12-19 (PR #346):** DR-008 decision 1 assigns S4 to S1 in TX and RX, and the entire divider chain, to HBT CML. The word-boundary converters include 32 RX sample wires, 16 TX data wires and the word clock at the proposed 16:1 rate. The earlier S3 conflict, S2/S1 and divider gaps and omitted edge wires are superseded | **yes, assignment only** |
| 625 MHz word domain | in-flow post-route STA: five of six corners meet setup, slow 1.08 V misses (#197) | no |

Decision 1 settles the stage assignment, converter placement and wire count.

- **R2 evidence.** [#238][r2-tracker] calls for tracing each implemented stage
  to R2 and grading extracted converter timing at the intended driver, load
  and PVT corners against defined limits. Whether the 5 GHz clock-path clause
  covers the two CMOS inverters per phase inside TX S4 remains an
  [open operator question](https://github.com/2AMLogic/sg13g2-serdes/pull/346#issuecomment-8203396585).
- **Circuit implementation.** The [#253 remainder](https://github.com/2AMLogic/sg13g2-serdes/issues/253#issuecomment-7491648277)
  holds the staged rework after the decision record lands. The CML S1–S3
  circuits, divider chain and word-boundary data converters are missing.
- **Digital timing.** [#197](https://github.com/2AMLogic/sg13g2-serdes/issues/197)
  closed on 2026-11-23 after its bounded closure round. The [December 25
  route](../layout/digital/records/2026-12-25-t233012-b990901/record.md)
  still misses setup by 0.65182 ns at `slow_1p08V_125C`. The operator's
  disposition of the validation plan's G3 stop condition is an
  [open roadmap question](../ROADMAP.md#open-direction-questions).

**Open work as of 2026-12-06 (PR #254)**

1. For #251, characterize converter sizing with a defined input swing and
   common mode. Repeat with a 10 Gb/s CTLE waveform, hold edges at the data
   eye centres and edge crossings, and the independent MOS × HBT grid. The
   CDR samplers also need mismatch Monte Carlo for input offset and decision
   time near the crossings (R8/R11). The [RX cell](../design/rx/netlists/lvl_cml2cmos.spice)
   uses a 4 µm input pair and mirror. Its tail transistor (W/L = 2 µm /
   0.5 µm) has its gate tied to vdd. The
   [TX clock cell](../design/tx/netlists/tx_lvl_cml2cmos.spice) uses an
   8 µm pair and mirror, a resistor-referenced NMOS current mirror for
   the tail, and a different output buffer. Its 625 MHz run uses an ideal clock and declares no measurement limits. Isolating the bias effect requires matched stimulus and
   loading. At the selected RX boundary, specify levels, settling time and
   allowed pulse-width distortion at the downstream sampling load.
2. Where the RX converter sits is undecided: DR-001 decision 3 says the first
   divided clock, DR-008 B1 says the 625 MHz word, the netlist says the latch
   output. Until a decision record settles it, the stages behind it cannot be
   assigned, and if it stays at the latch output the first deserializer stage
   is CMOS at 2.5 GHz, which R2 does not allow today (#253).
3. Under the [proposed B1 rate assignment][tx-rate], measure same-cycle duty
   at 625 MHz, characterize the converter with its actual driver and load, and
   connect `ckd_cmos` to `serdes_digital_top.clk`. The [625 MHz record][tx625]
   covers ideal-input delay, output levels and current. The [2.5 GHz
   record][tx2500] supplies margin data only.
4. Neither converter has post-layout evidence; neither has a load that is
   known rather than assumed (20 fF).
5. The divider chain and the TX word-data converter are not implemented; the
   TX serializer stages S1 to S3 are not implemented.
6. DR-008's 16-wire word does not account for the RX edge word (16 more
   wires at 625 Mb/s).
7. Verify TX S4 tail steering and mux output crossings across PVT with
   the delivered clock and extracted load. The [cold-corner bench][cold-mux]
   found that the production cell first met its ±33 mV switching screen at
   0.641 Vpp per input on a 1 mV grid. Its 6 µm inverter trial met that
   screen at 0.400 Vpp at this corner. Adopting a sizing change requires
   full-PVT and layout verification.

**2026-12-19 correction (PR #346).** Open-work item 2's undecided RX
converter placement is settled at the word boundary, and item 6's missing
edge-wire count is settled at 16 additional wires (32 sample wires total).
Item 3's word-clock placement follows decision 1, with the 625 MHz rate
still proposed. The circuit rework on #253 and the remaining implementation
and evidence obligations above stay open.

**2026-12-29 correction to item 7 (issue #336).** The "production cell" above is
the earlier 8 µm one. Commit `5689840b` (PR #491) adopted the 6 µm second
inverter, with TX layout record
[`2026-12-27-t192607-5689840b`](../layout/analog/tx/records/2026-12-27-t192607-5689840b/record.md).
The adopted cell passes the ±33 mV screen at 0.400 Vpp per input at all 45
sampled [schematic corners](../sim/tx/records/20261227-162959-0ad7e272-mux-w6-pvt/record.md).
Item 7 stays open: the delivered clock and extracted load are not verified.

## Conflicts, unassigned and proposed rows

- **Conflicting**: TX S4 (CMOS squarers on the 5 GHz clock path assigned to HBT
  CML by R2); TX S3 (DR-001 prose CML versus R2 unassigned, B1 proposes
  CML); RX converter (implemented at 5 Gb/s per wire, B1 places it at
  625 Mb/s).
- **Unassigned**: TX S2 and S1; the divider chain; RX S3, S2 and S1 mirrors;
  the RX edge word's 16 wires.
- **Proposed only**: the TX clock rate assignment and connection to the 625 MHz digital word clock ([TX clock decision][tx-rate], conditional on B1); TX word-data CMOS -> CML converter (DR-008 B1 item 1);
  option B3 (32:1, 312.5 MHz word).

**Current classification (2026-12-19, PR #346).** The TX S4 clock-squarer
conflict and the implemented RX sampler-output converter placement conflict
remain. The historical S3 family conflict and TX/RX S2/S1, RX S3, divider
and RX edge-word assignment gaps above are resolved by decision 1. The TX
clock and word-data converter placements are assigned at the word boundary.
The 625 MHz rate, converter specification and implementation, and B3
fallback remain open or proposed under DR-008 decisions 2 to 4.

## Conventions

Records cited here are append-only; a correction to one is a dated `Erratum`
paragraph at its end, and a correction to a finding here is a dated paragraph
under the table it corrects, citing the commit or PR. A new run goes in a new
record directory and this file is updated to cite it; nothing above is edited
to match a later result.
