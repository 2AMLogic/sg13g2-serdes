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
  same change ("Reconciliation with DR-001" below). R2's Target cell still carries the
  replaced wording ("HBT CML for the last 2:1 mux"); R2 points here and its Target cell
  is corrected in PR #47.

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
| Divider chain 5 -> 2.5 -> 1.25 -> 0.625 GHz | from the 5 GHz clock | n/a | clocks S3 to S1 and the word clock; S4 takes the 5 GHz source directly | same | HBT CML |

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
- **B2**: CML for S4 and S3 only; S2 in CMOS at 1.25 GHz. Saves CML power but
  rests on a CMOS 1.25 GHz stage that DR-001 itself called too fast for the
  standard cells and that nothing in the repo supports. Not taken.
- **B3**: 32:1 / 312.5 MHz word (DR-001 option), relaxing the CMOS budget at
  the cost of a wider datapath. The recorded fallback (decision 4).

## Decision

1. **Adopt B1 (ratified 2026-12-06).** HBT CML for S4, S3, S2, S1 and the
   5/2.5/1.25/0.625 GHz clock path; CMOS from the word boundary down. The level
   converters therefore sit at the word boundary, which today is the 625 MHz
   word of the 16:1 row ("625 MHz" is that row's rate, still proposed: decision 2
   and B3, not this decision, govern it). On the TX
   they carry the 16-bit 625 Mb/s-per-wire word. On the RX they carry 32 sample
   wires, 16 data and 16 edge, plus the word clock; the first draft of this item
   counted the 16 data wires only, and the ruling requires the edge samples in
   the count ("The 625 MHz boundary" below).
2. **The 625 MHz CMOS claim is a feasibility assumption.** It is not changed by
   the ruling. The timing evidence when this was written was DR-005/DR-006:
   OpenSTA, pre-layout, ideal clock, no wire load, **one corner**
   (`typ_1p20V_25C`), worst setup slack +0.014 ns at 1.6 ns after a
   restructuring that raised the CDR loop delay from 2 to 7 clocks. It does not
   cover layout parasitics, skew, other PVT corners or the level converter. Those
   records' wording is not proof of feasibility.

   *Post-route evidence (2026-12-07).* `layout/digital/records/2026-11-21-eec180f/`
   reports six-corner post-route setup slack of -0.73221 ns at `slow_1p08V_125C`
   (TNS -108.556 ns) on the 1.6 ns clock, with hold met in all six corners.
   The validation plan's G3 stop condition is negative slack after one
   restructure round, and DR-006 was that round. Whether G3 has stopped is for a
   G3 record to state (#241), not this one. Decision 1 fixes where the boundary
   sits; whether the CMOS side of it closes is this decision's question, graded
   by G2 and G3, with B3 (decision 4) as the fallback.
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
   boundary, and the rate-independent boundary count: one edge sample per data bit,
   so the RX boundary is twice the word width plus the word clock (32 wires at the
   16:1 row; the 16 edge-sample wires are that row's instance). It is
   **not** a ratification of the 625 MHz rate: the ruling's wording "at the
   625 MHz word boundary" names the word of the proposed 16:1 row. The post-route
   evidence misses that clock (decision 2), and B3 is still the recorded
   fallback. If B3 is chosen, the boundary moves to 312.5 MHz under a superseding
   record for the rate; the family assignment, the converters-at-the-word-
   boundary rule and the one-edge-sample-per-data-bit count of decision 1 stand (the
   count becomes 64 sample wires at a 32-bit word), so choosing B3 does not
   supersede them.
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
   first divided clock. The ruling itself states the cost as "an extra CML stage
   (S1)" with no baseline; more CML
   power (bounded in "CML power bound" below); a larger HBT clock
   tree; and the rework of `design/rx/netlists/rx_top.spice`, which converts at
   5 Gb/s today.

## CML power bound

A first-order bound derived from R16, not an estimate of the design: no latch,
divider or S1 to S3 cell has been simulated here. B1 adds roughly 56 RX CML
latches (4 streams x 7 divide-by-2 cells x 2 latches), 14 TX muxes at S3, S2 and
S1 (2 + 4 + 8; the two existing muxes in `tx_top.spice` are at S4 and already
outside that sum) and three divide-by-2 CML dividers: 73 cells.

R16's 150 mW lane target (`spec/target-spec.md`), allocated entirely to those
cells, allows an average of about 2.05 mW per cell, or 1.71 mA at 1.2 V. Every
other lane load (TX driver, RX front end, CDR, pads) shrinks that allowance, so
it is an upper bound on the average cell current. B1 is consistent with R16 only
if the S3 to S1 cells and the dividers average below that. The actual cell
currents are not established: the one simulated figure,
`mux2to1_cml` at 8.083 mA at `tt_typ/1.200V/27C`
(`sim/tx/records/20261110-224611-4092fc2-mos/record.md`, 5 GHz clock), is the
average whole-bench supply current (`-i(vdd)`), and the pinned deck puts the
bias circuit and predriver on that supply as well as the mux. It is not a mux
tail current and is not used to size any cell here. The ratification does not
retire this risk; measuring the cell currents is for the staged rework issues
and G2.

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

All 32 S1 outputs must be stable around the word-clock edge at which the CMOS
registers capture the word. The S1 cells and the converters have to fit their
delay inside the 1.6 ns cycle; gate G2 measures that seam.

The S3 to S1 clocks come from the same 5 GHz source as the samplers, by
divide-by-2. Each stage's clock edges must fall between the update instants of
the stream it captures, so the divider chain has to hold a fixed phase relation
to the sampling phases. Which phases it provides is part of the rework, not of
this record.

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
- **CMOS side.** `rtl/serdes_digital_top.v` takes `clk`, `rx_data_word[15:0]`
  and `rx_edge_word[15:0]` and matches this record.
- **TX side.** `tx_top` has the clock converter (`Xlvl`, DR-014) but no S1 to
  S3 and no word-data converter; `ckd_cmos` is not wired to `clk`.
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

Whether HBT CML at 5 GHz with `npn13G2` and a 1.2 V ±10 % rail has the
headroom for a stacked S4 mux plus tail source is **unsimulated** (depends on
#3, DR-003). The 2.5, 1.25 and 0.625 GHz CML latches have the same dependency.

## Reconciliation with DR-001

DR-001 predates this record and was never ratified as a whole. On the ruling's
instruction ("reconcile DR-001 d3") its decision 3 was corrected in the same
change that recorded decision 1, together with its 16:1 table row ("a 4-stage
2:1 tree whose last two stages are CML") and one sentence added to decision 4
naming the RX edge samples. What each edit replaced is tabulated in DR-001
under "Reconciliation with DR-008"; DR-001's other decisions and rows are
unchanged. target-spec R2's pointer to this record is updated in the same change: R2 no
longer calls this record a proposal for the stage assignment, and says the 625 MHz
CMOS assumption stays proposed. The rest of R2 is unchanged.

## Revision history

- 2026-11-02: first written, proposed.
- 2026-11-04 (`6b7f634`): S1 and the divider chain moved to CML down to
  625 MHz; converters at the word boundary.
- 2026-12-07: decision 1 recorded as ratified (operator ruling 2026-12-06,
  issue #253). Added the boundary count with the edge samples, the per-stage
  clock and per-wire rates, the RX word formation, the state of the design and
  the DR-001 reconciliation. Decisions 2 to 4 are unchanged in substance; the
  dated notes under them record evidence that arrived after they were written.
- 2026-12-07 (review fixes): "What is ratified" item 1 narrowed to the family
  assignment and the converters-at-the-word-boundary rule (not the 625 MHz rate);
  added the "CML power bound" section, derived from R16 rather than from a
  simulated cell current; target-spec R2's pointer updated.
