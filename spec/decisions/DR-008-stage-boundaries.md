# DR-008: Serializer/deserializer stage boundaries and the 625 MHz assumption

- **Status**: **ratified for decision 1 (B1)** by the operator ruling of 2026-12-06 on
  issue #253. The ruling applies at the head that carries current EE-key approval, and
  market-key approval where the procedure requires it ("Ratification" below). Decisions 2
  to 4 stay **proposed**: the ruling does not change them, and they bound what decision 1
  establishes.
- **Date**: 2026-11-02 (decision 1 ratified 2026-12-06)
- **Decided by**: Builder agent, issue #2 (operator ruling 2026-10-19); decision 1 ratified
  by the operator, issue #253
- **Clarifies**: DR-001 decision 3 and target-spec R2. Since decision 1 was ratified it
  supersedes the stage-assignment wording of DR-001 decision 3, which is reconciled in the
  same change ("Reconciliation with DR-001" below). R2's Target cell is rewritten in the
  same change to match decision 1 (it read "HBT CML for the last 2:1 mux").

## Context (DR-001 as this record found it on 2026-11-02)

DR-001 says the serializer is "a 4-stage 2:1 tree whose last two stages are
CML", while decision 3 and R2 say "HBT CML for the last 2:1 mux ... CMOS
everything below 625 MHz". These disagree about the 2.5 GHz stage and are
silent about the 1.25 GHz stage. Level conversion is called "a design item".
DR-001 also rejects an 8:1 ratio because 1.25 GHz is "too fast for the CMOS
standard cells", which would equally exclude a CMOS 1.25 GHz stage. Those
wordings are superseded by decision 1 and DR-001 has been reconciled
("Reconciliation with DR-001").

## The stages (arithmetic on DR-001's 16:1 half-rate tree)

One unit interval is 100 ps. Every 2:1 stage is double-data-rate (DDR): it moves
a bit per wire on each edge of its clock, so on its fast side each wire carries
twice the clock rate and a bit lasts half a clock period.

| Stage | Clock (DDR) | Bit time, fast side | TX: wires in -> out, per-wire rate | RX: wires in -> out, per-wire rate | Family (decision 1) |
|---|---|---|---|---|---|
| S4 | 5 GHz | 100 ps | 2 -> 1, 5 -> 10 Gb/s | 1 -> 4 samplers, 10 -> 5 Gb/s each | HBT CML |
| S3 | 2.5 GHz | 200 ps | 4 -> 2, 2.5 -> 5 Gb/s | 4 -> 8, 5 -> 2.5 Gb/s | HBT CML |
| S2 | 1.25 GHz | 400 ps | 8 -> 4, 1.25 -> 2.5 Gb/s | 8 -> 16, 2.5 -> 1.25 Gb/s | HBT CML |
| S1 | 625 MHz | 800 ps | 16 -> 8, 625 Mb/s -> 1.25 Gb/s | 16 -> 32, 1.25 Gb/s -> 625 Mb/s | HBT CML |
| Word boundary | 625 MHz word clock | 1.6 ns | 16 CMOS-to-CML converters | 32 CML-to-CMOS converters | level converters (decision 3) |
| Word, CMOS side | 625 MHz, one bit per wire per cycle | 1.6 ns | `tx_word[15:0]` | `rx_data_word[15:0]`, `rx_edge_word[15:0]` | CMOS |
| Divider chain 5 -> 2.5 -> 1.25 -> 0.625 GHz | 5 GHz input | n/a | clocks S3 to S1 and the word clock; S4 takes the 5 GHz source directly | same division ratios (RX divider clock source open) | HBT CML |

The clock rate is not the per-wire data rate. S1 is clocked at 625 MHz, but its
input wires in the RX (its output wires in the TX) toggle at 1.25 Gb/s, one bit
every 0.8 ns; S2's fast side is 2.5 Gb/s and S3's is 5 Gb/s. Only the word
registers are single-data-rate: one bit per wire per 1.6 ns cycle. The clock
rate says what a stage's latches are clocked at; the per-wire rate says what
the stage, and behind S1 the converter, has to pass.

The RX has two pairs of sampler streams, two data and two edge, and each stream
goes 1 -> 2 -> 4 -> 8 through its three 1:2 stages. The TX has no edge
stream. With the post-cursor tap, `tx_top` feeds two S4 muxes
(`design/tx/netlists/tx_top.spice`): the main mux takes `da`/`db`, and the
post-cursor mux takes `dpa`/`dpb`, a cross-map of the same two streams: `dpb` is
`da` and `dpa` is `db` delayed by one 200 ps bit time, so the post-cursor line is
the main line one UI later. TX S3 therefore still delivers two wires at 5 Gb/s,
as the table says; the post-cursor pair is those two wires re-mapped, plus one
retiming cell for the delay. Where that retiming cell sits is part of the TX
rework, not of this record.

## Options

- **B1 (chosen, decision 1)**: CML for S4, S3, S2 and S1 (the whole 2:1 tree)
  and the divider chain all the way down to 625 MHz; the CML-to-CMOS level
  conversion (RX) and CMOS-to-CML conversion (TX) sit at the word boundary,
  matching `rtl/serdes_digital_top.v` (`tx_word`, "to the CML serialiser,
  625 MHz"). Makes no CMOS claim above 625 MHz in clock frequency or data rate.
- **B2**: CML for S4 and S3 only; S2 in CMOS at 1.25 GHz. This would save CML
  power and give an opposite-edge DDR path 400 ps before clock uncertainty.
  DR-001's rejection of a 1.25 GHz word clock was an architectural judgment.
  The 625 MHz routed result in decision 2 sets the timing of the digital word domain.
  The tree has a conditional SG13G2 estimate, not a measured bound:
  `spec/clock-domains.md` ("Conditional CMOS timing estimate for S2 and S3")
  takes two `sg13g2_dfrbpq_1` flops in `slow_1p08V_125C` at the first table
  entry (18.6 ps slews, 1 fF Q load, zero skew): clock-to-Q 0.241692 ns plus
  setup 0.190725 ns is **0.432417 ns** before mux, wiring and skew. That
  exceeds the 0.400 ns opposite-edge budget of a CMOS S2 (50 % duty) by 32.417
  ps, and leaves +0.368 ns of a 0.800 ns same-edge S2 period (S3: -0.032 ns of
  0.400 ns). It holds only for those cells, that slew, that load and that table
  point. Testing a CMOS S2 requires a mapped path with its mux, routed load,
  actual slews, launch and capture clocks, and converter timing at the seam.
  No such test is recorded. B1's choice of CML for S2 and S1 therefore rests
  on the operator's architectural judgment alone. Timing of the chosen CML
  stages also awaits their circuits and benches.

  The GF180 TMDS transmitter
  used a post-route sequential timing floor for its library and corner to set
  its serializer boundary. A proposal to move SG13G2 S2 into CMOS owes a
  corresponding timing result on SG13G2. [GF180 DR-0014](https://github.com/2AMLogic/gf180-tmds-tx/blob/996de156ee37bc626cf3a58c941afd09b8a2b221/spec/decisions/0014-serializer-rate-ceiling-and-microarchitecture.md)

  The GF12 SerDes left Architecture open in its partial ratification of
  2026-12-23. Its half-rate or quarter-rate choice and word width await a
  line rate supported by its PDK, samplers and standard cells. On SG13G2 the
  operator settled the conflicting stage assignments and converter placements
  on #253. Stage timing and the 625 MHz word rate still
  need SG13G2 evidence. [GF12 DR-001, Architecture row](https://github.com/2AMLogic/gf12-serdes/blob/5e7e131ddd63a7d604956d1017fe96c81653e4c6/spec/decisions/DR-001-partial-ratification.md#not-ratified-what-each-row-waits-on)
- **B3**: 32:1 / 312.5 MHz word (DR-001 option), relaxing the CMOS word-domain
  budget at the cost of a wider datapath. The recorded fallback (decision 4).
  It relaxes the 625 MHz word-domain overrun only. It is not a smaller B1: a
  32:1 tree is a **five-stage** tree (a fifth 1:2 stage below S1, which decision 1's
  S4-S1 text does not name), with a **fourth divider** (625 to 312.5 MHz) and a
  converter allocation of 64 RX sample wires, 32 TX data wires and the word
  clock at 312.5 MHz. On this record's counting basis B3 adds 94 cells /
  188 latch-equivalents (RX 4 x 15 cells, TX 30 muxes, 4 dividers) on top of
  the two existing TX S4 muxes, against B1's 45 / 90 added on the same basis.
  Including those two muxes, the totals are 96 cells / 192 latch-equivalents
  for B3 and 47 / 94 for B1. All of these count each divider once, shared by TX
  and RX; with a separate RX divider chain the totals are 100 / 200 for B3 (four
  more dividers) and 50 / 100 for B1 (three more). The increased cell count
  compounds the R16 power risk below. A superseding record for B3 has to cover
  all of that.

## Decision

1. **Adopt B1 (ratified 2026-12-06).** HBT CML for S4, S3, S2, S1 and the
   5/2.5/1.25/0.625 GHz clock path; CMOS from the word boundary down. The level
   converters therefore sit at the word boundary, which today is the 625 MHz
   word of the 16:1 row ("625 MHz" is that row's rate, still proposed: decision 2
   and B3, not this decision, govern it). On the TX
   they carry the 16-bit 625 Mb/s-per-wire word. On the RX they carry 32 sample
   wires with the four-phase Alexander detector of DR-001 decision 2, 16
   data and 16 edge, plus the word clock. The first draft of this item
   counted the 16 data wires only, and the ruling requires the edge samples in
   the count ("The 625 MHz boundary" below).
2. **The 625 MHz CMOS claim is a feasibility assumption.** It is not changed by
   the ruling. The timing evidence when this was written was DR-005/DR-006:
   OpenSTA, pre-layout, ideal clock, no wire load, **one corner**
   (`typ_1p20V_25C`), worst setup slack +0.014 ns at 1.6 ns after a
   restructuring that raised the CDR loop delay from 2 to 7 clocks. It does not
   cover layout parasitics, skew, other PVT corners or the level converter. Those
   records' wording is not proof of feasibility.

   *Post-route evidence (2026-12-07, current record).*
   `layout/digital/records/2026-12-07-be57ca9/` is the post-route record for the
   netlist in this tree (`rtl/synth/serdes_digital_top_synth.v`, sha256
   `90035638…`, the input hash that record names). It reports six-corner
   post-route setup slack of -0.71411 ns at `slow_1p08V_125C` (TNS -97.139 ns,
   385 violating endpoints) on the 1.6 ns clock, with hold met in all six
   corners. Its predecessor, `layout/digital/records/2026-11-21-eec180f/`
   (-0.73221 ns, TNS -108.556 ns, 394 endpoints), routed a superseded netlist
   and is **historical**; the December record says its route no longer matches
   the netlist. The sign and the open feasibility question are unchanged.
   The digital timing G3 in [the validation plan](../validation-plan.md)
   sets negative slack after one restructure round as the B3 stop condition,
   and DR-006 was that round. Its disposition belongs to the digital timing
   gate (#197), using the
   [2026-12-07 post-route record](../../layout/digital/records/2026-12-07-be57ca9/record.md).
   Decision 1 fixes where the boundary sits. Whether the CMOS side closes
   remains decision 2's question, graded by G2 and digital timing G3, with
   B3 (decision 4) as the fallback.

   *Route cited on 2026-12-25.*
   [`layout/digital/records/2026-12-24-t060842-d30eb10/`](../../layout/digital/records/2026-12-24-t060842-d30eb10/record.md)
   used the netlist with sha256 `62ea2215…`. It
   supersedes the 2026-12-07 record that the note above calls current and names
   for #197: that route no longer matches the netlist. At `slow_1p08V_125C` on
   the 1.6 ns clock, setup slack is -0.69597 ns (TNS -118.857 ns, 445 violating
   endpoints). The tool version changed along with the netlist, so the record
   does not attribute the difference. The sign and the open feasibility
   question are unchanged.

   The [subsequent route](../../layout/digital/records/2026-12-25-t233012-b990901/record.md)
   uses netlist `42e1dc83…`. At the same slow corner and 1.6 ns period,
   setup still misses by 0.65182 ns (TNS −98.687 ns, 399 violating endpoints).
3. **Level conversion is unresolved**: the CML-to-CMOS converter (RX) and
   CMOS-to-CML converter (TX) at 1.2 V are not sized, simulated or specified
   (swing, input common mode, delay variation over PVT, supply isolation between
   the CML and digital rails). The seam is the stated risk in `CLAUDE.md`; it
   gets its own gate in `spec/validation-plan.md` (G2). Not changed by the
   ruling.

   *Since written (2026-12-07).* The TX clock converter has a 625 MHz sizing
   record (DR-014, `sim/tx/records/20261123-035024-5214c04-mos/`). The 32 RX
   sample-wire converters and the TX word-data converter at 625 MHz have none.
4. **B3 stays the recorded fallback**; choosing it needs a superseding record,
   not an edit to this one.

## Ratification (2026-12-06)

The operator ruled on issue #253 on 2026-12-06 (attended `/fleet:decide` round
`20261206-r27`, question `r27-q18-ratifications`), option `b1`, effect
`proceed`:

> Ratify DR-008 B1: the whole 2:1 tree and divider chain in CML, with the
> CML-to-CMOS converters at the 625 MHz word boundary. The boundary count must
> include the 16 edge-sample wires that DR-008's 16-wire word omits. Reconcile
> DR-001 d3 and rework rx_top.spice to match. Ratification applies at a head
> carrying current EE-key approval (and market-key approval where the procedure
> requires it); if the keys are not current, re-request them, and this ruling
> stands for that head.

[Ruling](https://github.com/2AMLogic/sg13g2-serdes/issues/253#issuecomment-7473365954)
and its
[resolution record](https://github.com/2AMLogic/sg13g2-serdes/issues/253#issuecomment-7473346246).
The resolution is bound to these digests; a change to the decision or to the
proposal needs a new resolution:

```
decision=8ed594fa97e4e29e75c2c0578e098416a41d0a4d267f24090d5e7996c4fdcb96
option=b1
option-digest=899f4e0726618a410ddde1bb93c78582deb047551ba209e83425e84bf3d19e7f
scope=11d5719cfd87a82dec93eb9c330b4c3135fd8d92f21e3c1e2a4d6e3e0ce5fce8
```

1. **What is ratified.** Decision 1: the family assignment (the whole 2:1 tree
   and the divider chain in CML), the rule that the converters sit at the word
   boundary, and the boundary count for the proposed four-phase Alexander
   detector (DR-001 decision 2). That detector needs one edge sample per data
   bit at either word rate, so the RX boundary is twice the word width plus
   the word clock (32 wires at the 16:1 row). A baud-rate detector would drop
   the separate edge-sample word and would require a separate architecture
   decision. The ruling's wording "at the 625 MHz word boundary" names the
   word of the 16:1 row. Its rate remains proposed under decision 2. The
   post-route evidence misses that clock, and B3 is still the recorded
   fallback. If B3 is chosen, the boundary moves to 312.5 MHz under a superseding
   record for the rate; the family assignment, the converters-at-the-word-
   boundary rule and the one-edge-sample-per-data-bit count of decision 1 stand (the
   count becomes 64 sample wires at a 32-bit word), so choosing B3 does not
   supersede the family rule or the converter-placement rule, though it adds a
   fifth stage and a fourth divider that a superseding record must assign
   (B3 in "Options").
2. **Where it applies.** At a head carrying current EE-key approval, and
   market-key approval where the procedure requires it. Both keys are non-author
   reviews (`ratification/`); the author of the change that records the ruling
   cannot supply either, and has not.
3. **What it does not establish.** That the 625 MHz CMOS word domain closes
   timing (decision 2), that the converters are specified (decision 3), or that
   the design implements B1 ("State of the design against this record"). No
   ratified requirement is relaxed or waived.
4. **Costs stated with the ruling.** Against the wording DR-001 carried: two
   more CML stages than its 16:1 row ("last two stages are CML", S4 and S3 CML, so S2
   and S1 are added), three more than its decision 3 ("the last 2:1 serializer
   stage", S4 only, so S3, S2 and S1 are added); and two dividers moved into CML
   (2.5 to 1.25 GHz and 1.25 to 0.625 GHz), since DR-001 put the boundary at the
   first divided clock. Option `b1` in issue #253 describes "an extra CML stage
   (S1)" without naming a baseline. It also calls out more CML power (see the
   partial cell-count extrapolation below) and rework of
   `design/rx/netlists/rx_top.spice`, which converts at
   5 Gb/s today. B1's added CML stages also enlarge the HBT clock tree.

   The placement also changes the converter count, and the power table below
   excludes the converters. The RX goes from 4 converters at 5 Gb/s
   (`rx_top.spice` today) to 32 at 625 Mb/s; with the 16 TX word-data converters
   and the clock converter the lane has 49 (boundary table below). Their power
   and area are unstated here and owed to G2.

## Partial CML cell-count power extrapolation

This section extrapolates B1's CML tree and divider cost from a cell count
and the S4 mux bench's shared mux/bias/predriver supply current. Currents for
the other stages remain unmeasured. The calculation omits the enlarged
clock distribution, retiming latches, separately sized bias circuitry, all
49 level converters (32 RX, 16 TX data and one word clock), and the rest of
the lane. R16 stays ungraded and remains "proposal, not derived from a
device-level estimate yet" in `spec/target-spec.md`.

**Counting basis.** One unit throughout: a CML latch-equivalent, meaning one
differential pair stack with its tail switch. An RX 1:2 cell is two latches. A
TX 2:1 mux has two tail-switched differential pairs sharing a load, so it is
counted as two latch-equivalents as well. On that basis B1 adds:

| Group | Cells | Latch-equivalents |
|---|---|---|
| RX 1:2 cells (four streams times seven cells, two latches each) | 28 | 56 |
| TX muxes at S3, S2 and S1 (2 + 4 + 8) | 14 | 28 |
| Divide-by-two clock dividers (three, two latches each) | 3 | 6 |
| **Total added by B1** | **45** | **90** |

The two existing TX S4 muxes are outside this count (they are on `main`): with
them the lane has 47 CML cells in the 2:1 tree and divider chain. The count is
before sizing the larger CML clock tree or adding any retiming and bias
circuitry.

**47 is the shared-divider case.** It counts the three dividers once, for TX and
RX together. With a separate RX divider chain the lane has three more: **50
cells** (B1 adds 48 cells / 96 latch-equivalents). Decision 1 leaves the RX
divider clock source open, and this record chooses neither case.

**Allowance.** Giving those 90 latch-equivalents all of
[R16's 150 mW lane budget](../target-spec.md) would allow an average of about
1.67 mW per latch-equivalent, or 1.39 mA at 1.2 V. Clock distribution,
retiming, bias, converters and the rest of the lane draw from the same budget
and reduce it. With a separate RX divider chain (96 latch-equivalents) the
average is about 1.56 mW, or 1.30 mA at 1.2 V.

**The S4 bench current is far above that allowance.** The
[23 November S4 mux rerun](../../sim/tx/records/20261123-211956-ee22e3c-vce/record.md)
pins the mux with 8 µm second-inverter NMOS devices (SHA-256 beginning `44e54544`). The
[5 GHz bench report](../../sim/tx/records/20261123-211956-ee22e3c-vce/tx_mos_mux2to1_cml.report.json)
gives `idd_avg = 0.00804005 A` at `tt_typ/1.200V/27C`. That is the average draw
from the supply shared by the mux, its bias circuit and its predriver, so it
overstates the mux alone by an amount the report does not break out. It is
the proxy used for the cell-count extrapolation here, and it is 2.9 times
the two-latch-equivalent allowance of a TX 2:1 mux (8.04 / (2 x 1.39)).
Taken at face value, 47
such cells draw 47 x 8.04 mA x 1.2 V = 453.5 mW: 3.0 times the 150 mW target
and 1.8 times the 250 mW fallback, with shared dividers. With a separate RX
divider chain, 50 cells draw 482.4 mW on the same proxy: 3.2 and 1.9 times. The
record cannot show the true per-cell
figure from what is measured today.

**That figure is a typical-corner extrapolation, not a bound.** It uses the
single `tt_typ/1.200V/27C` point, while R16 lists PVT-full corners. Applying the
same `cells x I x V` formula to the `idd_avg` values of the same report (45
corners) gives, for 47 cells (shared dividers) and 50 (separate RX chain):

| Point in the S4 report | `idd_avg` | 47 cells | Against 150 mW / 250 mW | 50 cells | Against 150 mW / 250 mW |
|---|---|---|---|---|---|
| `tt_typ/1.200V/27C` (above) | 8.04005 mA | 453.5 mW | 3.0x / 1.8x | 482.4 mW | 3.2x / 1.9x |
| largest at the nominal 1.200 V rail: `ff_bcs/1.200V/-40C` | 10.0198 mA | 565.1 mW | 3.8x / 2.3x | 601.2 mW | 4.0x / 2.4x |
| largest recorded, `ff_bcs/1.320V/-40C` (R3's +10 % supply) | 14.1982 mA | 880.9 mW | 5.9x / 3.5x | 937.1 mW | 6.2x / 3.7x |

The report's shared-bias and predriver caveat above applies to every row, so
each overstates the mux alone by an amount the report does not break out; the
rows show how far the typical-corner figure sits from R16's corner set, not a
measured lane power. The converters are excluded from all three rows ("Costs
stated with the ruling", item 4, counts them).

**Disposition.** Ratifying B1 does not claim that R16 is met, and it does not
claim the per-stage tail current. The record states the following instead:

- R16 stays ungraded. G2 covers the converter seam. The whole-lane power gate
  is tracked separately in [issue #501](https://github.com/2AMLogic/sg13g2-serdes/issues/501).
  R16 grades the sum of TX, RX, CDR and pad supply power over PRBS-31,
  excluding the clock source. That sum needs per-stage PVT records for S3,
  S2, S1, the dividers and the converters. Break out mux, shared bias and
  predriver currents so each contribution enters the sum once.
- The per-stage tail current is to be derived there, not assumed here. In
  first order `I_tail = swing / R_L`, and `R_L` is bounded above by the `R_L C_L`
  time constant the stage rate allows (100 ps UI at S4, 200 ps at S3, 400 ps at
  S2, 800 ps at S1), so the slower stages can run at lower tail current than
  the 5 GHz S4 cell that was measured.
- If that derivation puts the lane above 250 mW, that is a finding against B1
  and the choice between B1, B2 and B3 is reopened by a superseding record. R16
  is not relaxed to absorb it.

In the [DR-005 load-return topology](DR-005-tx-collector-ceiling-at-plus-10pct-supply.md),
the off-side collector approaches the common load-return voltage, which is
the supply minus the drop across the series resistor. Reducing tail current
at a fixed series resistance raises that voltage and reduces R3 margin.
Size the load-return resistance and bias together for the lower-current
cells, then check transient collector peaks at high supply and switching
headroom at low supply over PVT and clock drive.

## The 625 MHz boundary

The boundary is the set of word-rate signals that cross between the CML and the
CMOS partitions. Under decision 1 it carries:

| Signal | Direction | Wires | Rate | Converter | State on `main` at `52b9f5a` (2026-12-07) |
|---|---|---|---|---|---|
| `rx_data_word[15:0]` | CML -> CMOS | 16 | 625 Mb/s per wire | CML-to-CMOS at the S1 outputs: not implemented | RTL port; `rx_top.spice` converts the two data streams at 5 Gb/s instead |
| `rx_edge_word[15:0]` | CML -> CMOS | 16 | 625 Mb/s per wire | same | RTL port; `rx_top.spice` converts the two edge streams at 5 Gb/s instead |
| Word clock `clk` | CML -> CMOS | 1 | 625 MHz | `tx_lvl_cml2cmos` on the last divider output (DR-014) | `ckd_cmos` exists in `tx_top`; not wired to `clk` |
| `tx_word[15:0]` | CMOS -> CML | 16 | 625 Mb/s per wire | CMOS-to-CML: no cell exists | RTL port; no S1 to S3 behind it |

The RX side is **32 RX sample signals, 16 data and 16 edge, plus the word
clock**: two 16-bit words in every 1.6 ns cycle. The TX side has no edge samples
and stays at 16 wires. Quasi-static control signals also cross the split
(`pi_code`, `eye_ph_off`, `eye_smp_off` and `ser_lb` from the digital partition,
the CTLE settings `c0` to `c2` into `rx_top`); they are not word-rate signals and
are not part of the count.

On the CMOS side every word-rate wire carries one bit per cycle, captured on
`clk`, the 625 MHz word clock. Under decision 1 that clock is the last CML
divide-by-2 output, converted by the TX clock converter (DR-014, which was
conditional on this decision). Nothing behind the boundary is double-data-rate.

## How the S1 outputs form the two RX words

The CMOS side's contract is fixed by the RTL and does not change with the
rework:

- Word bit i is the i-th bit on the line, bit 0 first
  (`rtl/serdes_digital_top.v`).
- `rx_edge_word[i]` is the edge sample taken between data bits i - 1 and i;
  for i = 0 it is the sample between the last data bit of the previous word and
  the first of this one (`rtl/serdes_cdr_pd.v`).

Each sampler stream carries 5 Gb/s, so 8 samples per 1.6 ns cycle, and its tree
of three 1:2 stages turns 1 wire into 8: 4 -> 8 -> 16 -> 32 over the four
streams. Let word k be the 16 line bits 16k to 16k + 15. Number each stream's
samples in the cycle 0 to 7 in time order, taking `d0` as the data latch that
samples the first bit of the word, `d180` as the other data latch, `e90` as the
edge latch sampling half a unit interval after `d0`, and `e270` as the edge latch
sampling half a unit interval after `d180`. The `e270` stream's cycle is offset
one 200 ps slot earlier than the other three: its sample 0 of word k is the one
taken half a unit interval after the last `d180` sample of word k - 1, and its
sample j is taken half a unit interval after `d180` sample j - 1 of word k. (In
`d180`'s own frame, `e270` sample j would be the boundary after bit 16k + 2j + 1,
which is `rx_edge_word[2j + 2]`; the table uses the offset frame so that `j` and
the word-bit index agree.) Then for j = 0 to 7:

| Word bit | Stream and sample | Line position |
|---|---|---|
| `rx_data_word[2j]` | `d0`, sample j | data bit 16k + 2j |
| `rx_data_word[2j + 1]` | `d180`, sample j | data bit 16k + 2j + 1 |
| `rx_edge_word[2j + 1]` | `e90`, sample j | between data bits 16k + 2j and 16k + 2j + 1 |
| `rx_edge_word[2j]` | `e270`, sample j | between data bits 16k + 2j - 1 and 16k + 2j; for j = 0, between the last data bit of word k - 1 and the first of word k |

The two data streams interleave into the 16 data bits in line order, and the
two edge streams into the 16 boundaries between them. Which latch is `d0` is
fixed by the word frame: the PRBS checker locks at any bit shift, and a frame
shifted by one bit swaps `d0` with `d180` and `e90` with `e270`.

Sample j of a stream is taken in half-cycle a of the 625 MHz clock, half-cycle b
of the 1.25 GHz clock and half-cycle c of the 2.5 GHz clock, counting the
half-cycle that opens the word as 0 (for `e270`, the half-cycle that opens its
offset frame, one 200 ps slot before the word), with j = 4a + 2b + c. That fixes which S1
output of each tree holds which sample. The order in which a tree lays out its
outputs is a property of its cells; the wiring to the boundary delivers them in
the order of the table.

The two groups of S1 DDR outputs update on opposite edges, 800 ps apart.
The boundary must align all 32 converted samples of the same word for a
single CMOS word-clock capture edge. Allow time for the later group to pass
through its converters and meet setup, and keep the earlier group valid
through hold before its next update. The implementation must select the
capture phase and add retiming if needed. Gate G2 measures that seam.

Each RX stage from S3 to S1 must capture between updates of its input stream.
The RX phase interpolator can rotate the sampler phase by 200 ps relative to
the TX clock, one full S3 input bit. Decision 1 leaves open which 5 GHz clock
drives the RX dividers during that rotation.

The later RX clocking design (the clock source and any retiming) must therefore
show, through phase rotation including the phase wrap:

- setup and hold at every RX capture from the S3 inputs to the CMOS word
  registers; and
- capture of all 32 samples (16 data, 16 edge) of the same word, in the order of
  the table above, on the CMOS word-clock edge.

This record does not show either. The G2 delay-spread criterion covers the
converter seam and does not by itself establish capture margin or word
alignment.

## State of the design against this record (2026-12-07, `52b9f5a`)

- **RX netlist.** `design/rx/netlists/rx_top.spice` L25 to L32 converts at the
  sampler outputs: four `lvl_cml2cmos` cells take the `latch_cml` outputs and
  drive `d0`, `d180`, `e90`, `e270` as CMOS at 5 Gb/s per wire. That is the
  placement the ruling did not choose; behind it the first 1:2 stage would be a
  CMOS stage at 2.5 GHz. The converter cell at that placement is the subject of
  #251.
- **Missing pieces.** No circuit under `design/` or `rtl/` performs the three
  1:2 stages per stream, the divider chain 5 -> 2.5 -> 1.25 -> 0.625 GHz, or the
  625 MHz conversion of the 32 sample wires. `rtl/` has no deserializer: the
  words are a bench model in `rtl/tests/test_top.py`.
- **CMOS side.** The `clk`, `rx_data_word[15:0]` and `rx_edge_word[15:0]`
  ports in `rtl/serdes_digital_top.v` match the word interface above. Its header
  (L3–L5) still describes the earlier two-stage CML partition.
- **TX side.** `tx_top` has the clock converter (`Xlvl`, DR-014) but no S1 to
  S3 and no word-data converter; `ckd_cmos` is not wired to `clk`.
- **TX S4 clock squarer (netlisted 2026-10-27, noted here 2026-12-25).**
  The original S4 mux AC-coupled each 5 GHz clock phase to a pair of cascaded
  CMOS inverters. Their outputs `sqa/sqb` drive the `XMTa/XMTb` tail-switch gates.
  The clock-domain inventory flagged the conflict with R2 on 2026-12-04,
  before the operator's 2026-12-06 B1 ruling. The ruling thus retained the
  HBT CML clock-path wording with the CMOS drive already present and the
  conflict documented. Whether the clause covers the in-cell drive remains
  open. [Original S4 netlist](https://github.com/2AMLogic/sg13g2-serdes/blob/8e4d2c8eea6ecb2d14992618824792ee7a2b95ba/design/tx/netlists/mux2to1_cml.spice#L12-L31)
  · [December 4 conflict inventory](https://github.com/2AMLogic/sg13g2-serdes/blob/b1009d96b147abce9c91cf9fd5fc24084dfb3556/spec/clock-domains.md#L282-L285)
- **Rework.** Moving `rx_top.spice` to this boundary and designing the CML
  stages is follow-up work, to be filed as staged issues blocked on issue #253.
  Gate G3 (#241) stays open until that evidence exists.

## Unresolved feasibility, stated

The CML-to-CMOS clock edge at 625 MHz (the last CML divide-by-2 output driving
the CMOS word clock) is part of the converter work in item 3 and is likewise
unsimulated.

*Since written (2026-12-07).* The TX clock converter has a 625 MHz sizing
record (DR-014, `sim/tx/records/20261123-035024-5214c04-mos/`): 45 of 45 corners
report pass with no limit declared, and duty is not measured at 625 MHz. It is
sizing evidence, not a G2 result. The divider that produces the 625 MHz clock
and the 32 RX sample-wire converters are still unsimulated.

*S4 mux evidence (2026-12-07).* Simulations cover the production 5 GHz HBT
CML TX mux with `npn13G2` pairs, NMOS tail switches and the shared collector
load return, driving the production predriver. The
[23 November stress rerun](../../sim/tx/records/20261123-211956-ee22e3c-vce/record.md)
covered 45 of 135 mux PVT points at 0.400 Vpp per clock input. At
`ss_wcs`, 1.320 V and −40 °C its settled collector peak was 1.31848 V
(1.52 mV below R3). The
[1 December numerical check](../../sim/tx/records/20261201-005047-addc0c5-mux-vc-bound/record.md)
tested solver sensitivity at that drive and corner.

- At `ss_wcs`, 1.08 V and −40 °C, the production mux met the switching
  criterion on **0 of 20 cycles** at 0.400 Vpp per clock input.
  [3 December switching record](../../sim/tx/records/20261203-192946-4dd9cdc-cold-ckswing/record.md)
  · [Open issue #336](https://github.com/2AMLogic/sg13g2-serdes/issues/336)
- At `ss_wcs`, 1.320 V and −40 °C, both collectors reached **1.32028 V**
  at 0.300 Vpp per clock input against the **1.320 V** R3 ceiling.
  [4 December collector-voltage record](../../sim/tx/records/20261204-092628-09ffe70-mux-r3-swing/record.md)
  · [Open issue #338](https://github.com/2AMLogic/sg13g2-serdes/issues/338)

The 2.5, 1.25 and 0.625 GHz CML stages and dividers still need their own
headroom and switching evidence.

*Disposition of #336 and #338 (2026-12-08).* Decision 1 replicates the S4 mux cell class
across the 2:1 tree and adds a divider load to the shared 5 GHz input clock
connection feeding S4's `ckp/ckn` ports. The S4 cell has the two open
measured failures above. Ratifying decision 1 therefore
ratifies the family assignment and the converters-at-the-word-boundary rule
only ("Ratification", item 1). It does not claim that the cell closes at any
corner. #336 and #338 gate the S4 instance, and per-stage headroom and
switching evidence for S3, S2, S1 and the dividers is owed in the per-stage
records of the staged rework (G2 covers the converters at the seam). The
records also owe **S4 under its added load**: attach the first divider at the
proposed shared 5 GHz clock connection feeding the S4 mux inputs. Measure
the delivered swing at each `ckp/ckn` input and separately at the internal
second-inverter outputs `sqa/sqb`, which drive the `XMTa/XMTb` tail gates
([mux netlist](../../design/tx/netlists/mux2to1_cml.spice)). The #336 switching
record traces the failure under ideal input drive to underdrive by that
second inverter stage (`sqa` 0.264 to 0.525 V, tail currents 7.21 and 6.76 uA,
0 of 20 cycles at 0.400 Vpp per input). Checking the predecessor and the divider
separately cannot show that the loaded S4 gets adequate drive, so the staged
rework names two checks on the loaded S4: switching at `ss_wcs`/1.080 V/-40 C
(the #336 corner) and the collector ceiling at `ss_wcs`/1.320 V/-40 C (the #338
corner), each with the divider and its clock load attached. This record only
states the obligation. A fix for
either issue that changes the cell is not a change to this decision, but a
result that shows the family cannot close at S4 is a finding against decision 1
and goes to a superseding record. No requirement is relaxed to make these
results pass.

*S4 sizing update (2026-12-29).* The 0/20 result above belongs to the 8 µm
second-inverter NMOS control. The adopted 6 µm devices use the same CMOS
tail-gate drive. At 0.400 Vpp per input the 6 µm cell reached both ±33 mV
thresholds in all 20 settled cycles at each of 45 schematic corners with
the predriver load. That bench used ideal clocks and omitted the first
divider. Its result updates the switching evidence for #336. The loaded
divider check, the R3 check at 0.300 Vpp and the clock-path scope decision
remain open. [Adopted S4 netlist](../../design/tx/netlists/mux2to1_cml.spice)
· [Paired switching record](../../sim/tx/records/20261227-162959-0ad7e272-mux-w6-pvt/record.md)

*Limitation: PDK revision in the JSON metadata.* The S4 evidence cited in
this note is tied to the PDK release by its run records, not by the JSON
reports. The
[23 November S4 mux rerun record](../../sim/tx/records/20261123-211956-ee22e3c-vce/record.md)
(line 6), like the 3 December switching and 4 December collector-voltage
records, names IHP-Open-PDK v0.3.0 and the tarball SHA-256
`f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`, which
matches [`sim/pdk.json`](../../sim/pdk.json). The JSON reports of the 23
November S4 run, by contrast, record `provenance.pdk.version: null` with
`ambiguous_sources: ["search root: ~/share/pdk"]`, so those reports alone do
not pin the revision on their own. Where this note cites a 23 November figure,
the release comes from the run record's stated pin. This note's figures are not re-run here.

## Reconciliation with DR-001

DR-001 predates this record and was never ratified as a whole. On the ruling's
instruction ("reconcile DR-001 d3") its decision 3 was corrected in the same
change that recorded decision 1, together with its 16:1 table row ("a 4-stage
2:1 tree whose last two stages are CML") and one sentence added to decision 4
naming the RX edge samples. What each edit replaced is tabulated in DR-001
under "Reconciliation with DR-008"; DR-001's other decisions and rows are
unchanged. target-spec R2's Target cell is rewritten in the same change. The old wording
"HBT CML for the last 2:1 mux, driver, RX front end, 4 sampling latches and
5 GHz clock path; CMOS <= 625 MHz ... (stage assignment and the 625 MHz CMOS
assumption: DR-008, which proposes CML for S1 and the divider chain down to
625 MHz)" is replaced by the ratified partition: CML for the whole 2:1 tree
(S4 to S1), the divider chain 5 -> 2.5 -> 1.25 -> 0.625 GHz, driver, RX front
end, 4 sampling latches and 5 GHz clock path; level converters at the word
boundary and CMOS from there down; stage assignment per decision 1 (ratified
2026-12-06), the 625 MHz CMOS assumption still proposed (decisions 2 to 4).
The rest of R2 is unchanged.

Historical references to the first divided clock remain in the TX schematic
generator (`design/tx/gen_schematics.py`, L187), its generated
`design/tx/tx_lvl_cml2cmos.sch` (L4–L5) and DR-014's context. DR-014 also
describes DR-001 as untouched at the time of that converter record. The
reconciled DR-001 decision 3 is the partition reference for the rework.

## Revision history

- 2026-11-02: first written, proposed.
- 2026-11-04 (`6b7f634`): S1 and the divider chain moved to CML down to
  625 MHz; converters at the word boundary.
- 2026-12-07: decision 1 recorded as ratified (operator ruling 2026-12-06,
  issue #253). Added the boundary count with the edge samples, the per-stage
  clock and per-wire rates, the RX word formation, the state of the design and
  the DR-001 reconciliation. Decisions 2 to 4 are unchanged in substance; the
  dated notes under them record evidence that arrived after they were written.
- 2026-12-07 (review fixes): clarified the family assignment, converter
  placement and detector-dependent wire count, and recorded the proposed 625 MHz
  rate separately. Updated the R2 pointer and the cost baselines, derived the
  CML allocation from R16, cited the S4 simulation evidence and specified the
  RX capture alignment requirement.
- 2026-12-08 (second review round): recounted the CML cell-count extrapolation
  on one latch-equivalent basis (45 cells, 90 latch-equivalents) and corrected the
  per-cell comparison to 2.9 times; rewrote the R2 Target cell in
  target-spec and described it under Reconciliation; stated B2's reason,
  the #336/#338 disposition and the PDK-revision limitation.
- 2026-12-08 (third review round): cited the December post-route record
  (-0.71411 ns, TNS -97.139 ns) and marked the November figures historical;
  cited the conditional S2/S3 timing estimate in B2; stated what a 32:1 B3
  must cover; labelled the 453.5 mW figure a typical-corner extrapolation and
  gave its corner sensitivity (565.1 and 880.9 mW); stated the converter count;
  named the loaded-S4 checks; corrected the PR #254 sequencing.
- 2026-12-24 (EE-key findings at `b3e650d`): labelled 47 cells as the
  shared-divider case, added the separate-RX-divider case (50 cells) to the
  power comparison, and required the later RX clocking design to show setup,
  hold and 32-sample capture through phase rotation.
