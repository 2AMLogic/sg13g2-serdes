# DR-016: Scope of the target-spec ratification

- **Status**: proposed (ratification is the operator's act on merge)
- **Date**: 2026-11-30 (revised three times: 2026-11-01 after the first two-key review, 2026-11-23 after the second and the operator's send-back, 2026-11-30 after the third)
- **Decided by**: Builder agent, issue #44; the decision is the operator's
- **Fixes rows**: R2, R3, R9 (corrections of unratified rows, see Revision; no other row changes)

Renumbered four times. First from DR-005 to DR-008, then, because `main` has since
taken DR-008 for `DR-008-stage-boundaries` (and DR-009 to DR-013 for the CDR and
pad records), from DR-008 to DR-014, then, because `main` has since taken
DR-014 for `DR-014-ckd-cmos-rate`, from DR-014 to DR-015, and finally, because
`main` has since taken DR-015 for `DR-015-mux-clock-swing`, from DR-015 to DR-016,
the next unused number (`TEMPLATE.md`).
References in other records to "DR-005" or "DR-008" mean those records, not this
one; a citation of this record is always spelled "DR-016".

## Context

`spec/target-spec.md` has been `PROPOSED — not ratified` since issue #2, so
nothing downstream has a ratified bound and items 5–8 of #5 are blocked. The
operator requires fresh EE and market reviews of the PR head before deciding
whether to ratify. Each key defines its review procedure and verdict marker.
[Operator ruling on PR #47](https://github.com/2AMLogic/sg13g2-serdes/pull/47#issuecomment-7289890399) ·
[EE key](../../ratification/ee-key/SKILL.md) ·
[Market key](../../ratification/market-key/SKILL.md)

## Options considered

- **Ratify everything as one block, targets and evidence alike.** Rejected:
  sizing simulations and pre-layout and routed timing analyses exist. Several
  miss their targets, including R2 at the slow 1.08 V corner (G3 below).
- **Ratify a subset of rows.** Rejected for this PR: the rows are coupled
  (R1/R14/R15 fix the link; R10/R12 depend on R14), and a partial ratification
  can be requested by the operator or a key verdict row by row without
  splitting the document.
- **Ratify the spec as a set of targets (chosen).** Each row is a binding
  target, not a result.

## Revision after the two-key review (2026-11-01)

The EE key returned `request-changes` at `a83f588` and the operator sent the PR
back (round 20261031-r5, r5-q35). The premise above was wrong in its first draft
("no row is simulated"); records exist and bear on R2, R3 and R9. Corrections,
each to a row that has never been ratified, so none is a relax (nothing was
measured FAIL against a ratified number):

- **R2**: the first draft said CMOS ≤ 625 MHz, but a 16:1 tree has DDR stages at
  625 MHz / 1.25 Gb/s per wire (S1, 0.8 ns transfer interval), 1.25 GHz /
  2.5 Gb/s (S2) and 2.5 GHz / 5 Gb/s (S3), and `design/rx/netlists/rx_top.spice`
  hands 5 Gb/s streams to CMOS through `lvl_cml2cmos`. R2 now ratifies only
  5 GHz CML (S4, driver, RX front end, 4 latches, 5 GHz clock path), the
  625 MHz CMOS 16-bit word domain (625 Mb/s/wire, 1.6 ns period) and the
  16:1 / 16-bit shape; S1 (625 MHz DDR, 1.25 Gb/s/wire), S2 (1.25 GHz), S3
  (2.5 GHz), the divided clock path below 5 GHz and the level conversion are
  **OPEN**, with the gate: a per-stage clock- and data-rate list and
  stage-specific PVT post-layout STA or SPICE timing evidence for any
  serializer/deserializer stage proposed in CMOS (≥ 1.25 Gb/s/wire, including
  S1's 0.8 ns interval, or clocked at ≥ 1.25 GHz).
- **R3**: "no collector node > 1.32 V" equals the +10 % rail, so a rail-loaded CML
  stage fails it by construction and the committed RX and TX records exceed it.
  BVCEO is a collector–emitter limit, so R3 is restated as Vce ≤ 1.26 V
  (90 % of the 1.4 V `npn13G2` BVCEO, arithmetic) on every device at every corner,
  transients included, with the reverse-Vbe ≤ 1.0 V clause unchanged. This is
  option 3 of the TX collector-ceiling record (`DR-005-tx-collector-ceiling-at-plus-10pct-supply`),
  which records it only as "the alternative the operator may choose". **No committed
  artifact records that the operator selected it**; the 1.26 V margin and the choice of
  option 3 are both proposals for the operator to confirm on merge.
- **R9**: untrimmed `rppd` spans about −10.5 %/+11.8 % over the row's corners
  (PDK process spec p.11), outside ±10 %. The target becomes ±15 % untrimmed
  with no resistance-tolerance fallback proposed; ±10 % moves to stretch and needs
  a named trim mechanism. The −10 dB SDD11 target and its independent
  ≤ −8 dB fallback are unchanged from the base row.
- The 13 `insufficient-evidence` rows are ratified as targets only, each open to a
  named gate by its Verification column; R1, R11, R14, R15, R20 and R21 were
  graded sound as written.

Both key reviews re-run on the revised head before the operator ratifies.

## Revision after the second two-key review (2026-11-23)

The operator ruled (2026-11-22, round 20261121-r19, q23) **not ratified; changes
requested**, not a release of the hold and not a rejection of the record. The EE
key returned `request-changes` and the market key `uncompetitive` at `6a1a646`.
No row number is changed in this revision; no row is relaxed. Corrections to the
record and the evidence statements:

- **Number collision.** This record was DR-008 while `DR-008-stage-boundaries`
  also existed, so "DR-008" in R2 and elsewhere was ambiguous. This record is now
  DR-016; R2 cites `DR-008-stage-boundaries` and DR-016 by full name. The
  stage-boundaries record proposes B1 (all-CML tree to 625 MHz); R2 as revised
  marks S1 (625 MHz DDR, 1.25 Gb/s/wire), S2 (1.25 GHz), S3 (2.5 GHz), the
  divided clock path below 5 GHz and level conversion **OPEN**, so R2 governs
  and the B1 proposal is not ratified here.
- **What is ratified** is now identified by content, not by `b347d55` (see
  Decision). The first draft said "every other line is unchanged" since
  `b347d55`; that was false.
- **R3 basis.** Only the product 0.9 × 1.4 V = 1.26 V is arithmetic. The 90 %
  derating is a proposal, and the reverse-Vbe limit is taken at 100 % of BVEBO
  with no derating (also a proposal). Both are flagged for the operator in the
  row; the numbers are unchanged. Basis column now reads proposal accordingly.
- **R9 citation.** The "-10.5 %/+11.8 %, PDK process spec p.11" figure cannot be
  reproduced from anything committed in this repo (no PDK copy, no record), and
  the RX design uses an ideal resistor. The row now says so; the ±15 % target is
  unchanged and is a proposal until gate G1 closes. The −10 dB SDD11 target has no
  supporting record: the pad record covers capacitance only, and a ±15 %
  termination alone gives |Γ| ≈ 0.07 (≈ −23 dB), so SDD11 is set by pad
  capacitance (gate G4).

### Gates that keep rows at "target only"

| Gate | Row | What closes it |
|---|---|---|
| G1 | R9 | A committed source for the `rppd` window (quoted PDK table or a derivation), plus an `rppd` model run on the RX side over resistor corners |
| G2 | R3 | Extract per-device Vce and reverse Vbe, including transient peaks, for every RX and TX HBT over PVT-full. The simulated grids cover only part of that set. |
| G3 | R2 | Identify the domain, clock and per-wire data rate of each stage. Provide stage-specific PVT post-layout STA or SPICE timing evidence for any serializer/deserializer stage proposed in CMOS (≥ 1.25 Gb/s/wire, including S1's 625 MHz DDR / 0.8 ns transfer interval, or clocked at ≥ 1.25 GHz) and for the level converter. Keep the 625 MHz SDR word domain (1.6 ns period) and the simulated cell-level converter benches distinct; the routed 625 MHz word domain meets the validation plan’s B3 stop condition below. |
| G4 | R9 | An S-parameter or AC record of termination plus extracted pad for SDD11 to 5 GHz (pad capacitance now exists in DR-012 for R18) |

**G2 — TX stress coverage.** The six TX sizing decks each passed 9/9 corners.
The highest Vce in the per-device table was 1.0716 V on the FFE driver’s
`qtp0`–`qtp2`, below the proposed 1.26 V bound. The four HBTs in
`mux2to1_cml` have stress results at 45 of the 135 PVT-full points. Two
of those points lacked a rising-edge crossing but still returned stress values.
The erratum gives a mux collector peak of 1.31848 V to ground (1.5 mV below
the former 1.32 V ceiling). The TX `ffe_en` and `tx_lvl_cml2cmos` cells
contain no HBT, so R3 Vce applies to neither cell.
[TX Vce record and erratum](../../sim/tx/records/20261123-211956-ee22e3c-vce/record.md)

**G2 — RX stress coverage.** On the 27-point HBT grid, the worst quiescent
`ctle_op` Vce was 1.0285 V on `ctle.qfa` and `ctle.qfb` at
`hbt_wcs`/1.080 V/−40 °C. In the driven `ctle_tran` bench, **1.309 V exceeds
R3's proposed 1.26 V bound** at `hbt_wcs`/1.320 V/−40 °C with the `hi`
input. That 800 mVppd input assumes the R4 stretch TX swing and zero channel
loss. R8 specifies only a minimum RX input swing. The design therefore
misses the proposed bound at that drive level, and the maximum in-scope input
swing and the 90 % open-base BVCEO derating remain operator decisions.
[Quiescent Vce table](../../sim/rx/records/20261123-025159-fedf656-vce/record.md) ·
[Driven CTLE record](../../sim/rx/records/20261123-102613-14d2158/record.md)

R3 also leaves two questions open for the operator. The record gives no
device-specific basis for applying 90 % of open-base BVCEO to these driven
bases, and the proposed maximum Vce sets no minimum headroom at the low rail.
At 1.08 V and −40 °C, the simulated predriver and main driver tails reach
0.0487 V and 0.0959 V respectively. The HBT model’s validity in that region
remains unverified.
[TX headroom comparison](../../sim/tx/records/20261123-211956-ee22e3c-vce/record.md)

**G3 — 625 MHz word domain.** Pre-layout STA at `typ_1p20V_25C` gave
+0.014 ns setup slack (630.5 MHz, 0.9 % margin) with an ideal clock,
no uncertainty or SPEF, and 43 unconstrained endpoints.
[Pre-layout STA report](../../rtl/synth/sta/serdes_digital_top.sta.json)

The six-corner post-route STA used the same 1.6 ns word clock. After one
bounded timing-closure round, setup slack was +0.13280 ns at `typ_1p20V_25C`
and +0.13260 ns at `slow_1p35V_125C`. At **`slow_1p08V_125C`** it improved
from −1.00712 ns to **−0.73221 ns**, with total negative setup slack of
−108.556 ns. Hold slack was at least +0.09988 ns in all six corners.
The residual setup miss triggers validation-plan G3’s stop condition for B3.
R2 still proposes 625 MHz. Adopting B3 (32:1 at 312.5 MHz) requires a
superseding decision record.
[Routed STA report, `corners[]`](../../layout/digital/records/2026-11-21-eec180f/report.json) ·
[Baseline and closure round](../../layout/digital/records/2026-11-21-eec180f/record.md) ·
[Validation plan §4](../validation-plan.md#4-bounded-validation-and-resource-plan) ·
[DR-008 stage boundaries](DR-008-stage-boundaries.md)

The word-domain STA covers `serdes_digital_top` up to its 16-bit `tx_word`
output (625 Mb/s per wire, 1.6 ns period) and does not cover S1 (16:8 DDR at
625 MHz, 1.25 Gb/s per output wire, 0.8 ns transfer interval). Separately from
both the word-domain STA and any DDR mux stage, the simulated cell-level TX
`tx_lvl_cml2cmos` clock-converter benches passed 45/45 corners at 625 MHz and
45/45 at 2.5 GHz with a 20 fF load; those cell-level converter simulations do
not establish CMOS mux timing or integrated seam closure. Timing through the
integrated boundary and the assignments of S1 (625 MHz DDR, 1.25 Gb/s/wire),
S2 (1.25 GHz, 2.5 Gb/s/wire), S3 (2.5 GHz, 5 Gb/s/wire) and the divided clock
path below 5 GHz remain **OPEN**, and proposing CMOS for S1 (or S2/S3) requires
stage-specific PVT post-layout STA or SPICE timing evidence for its transfer
interval.
[625 MHz bench](../../sim/tx/records/20261123-035024-5214c04-mos/record.md) ·
[2.5 GHz bench](../../sim/tx/records/20261110-224611-4092fc2-mos/record.md)

### Market key: R12 (open item for the operator)

The market key graded R12 (≥ 0.15 UIpp above 10 MHz) **uncompetitive**: the one
comparable it found, a TI retimer datasheet, states 0.6 UI SJ over 10 kHz to
250 MHz at BER 1e-15. R12 is unchanged here; an agent does not raise or relax
a row to clear a verdict, and the spec already says the mask is common practice
and **not from a named standard**. Context for the operator, all simulated and
none measured: the comp is a retimer, not a serdes; the key itself says the
datasheet figure was the only one it could fetch; and DR-011 records that the
candidate CDR meets the 0.15 mask at 30 MHz with the weakest margin on slew
(1.36× at 0.3 MHz) while other candidates fall below the mask, so a 4× tighter
target is not supported by any current record. Whether to accept R12 as a
target with that rationale, or to raise it, is the operator's call. The key also
notes that 10.0 Gb/s does not interoperate with 10.3125 Gb/s (10GBASE-R) gear;
R1 is unchanged and the 10 Gb/s figure is the repo's declared target.

## Revision after the third two-key review (2026-11-30)

The EE key returned `request-changes` at `8f213e3`; the operator's standing ruling
sends it to Doctor first. No target value in any row is changed in this revision;
no row is relaxed.

- **Number collision.** `main` took DR-014 (`DR-014-ckd-cmos-rate`) after this record
  was renumbered; this record is DR-015 and every citation of it in `spec/` is updated.
  (Superseded by the next bullet: `main` has since taken DR-015 as well.)
- **Second number collision.** `main` took DR-015 (`DR-015-mux-clock-swing`) after
  that; this record is now DR-016 and every citation of it in `spec/` is updated
  (target-spec status line, R2, R3, R9, the breakdown note, the `spec/README.md`
  index). Citations of `DR-015` in `spec/clock-requirement.md` and `sim/tx/README.md`
  mean the mux-clock-swing record and are untouched.
- **G2 disclosure.** Gate G2 now compares the driven Vce figure with R3's own bound
  (see G2) and cites the updated TX Vce record and erratum.
- **Companion document.** `spec/validation-plan.md` said there is no completed
  transistor-level corner run in the repo; records under `sim/rx/records` and
  `sim/tx/records` now exist (simulated, 27-point or 54-corner grids, not measured).
  The sentence is corrected there.
- **R3 operator selection.** The record no longer says the operator chose option 3;
  nothing committed shows that (see the R3 bullet above).
- **R2 625 MHz clause and S1 DDR stage.** G3 records the pre-layout estimate, the routed
  slow-corner setup miss and the validation plan’s B3 stop condition, and R2 and G3 mark
  S1 (625 MHz DDR, 1.25 Gb/s per wire, 0.8 ns transfer interval) and the divided clock
  path below 5 GHz **OPEN** alongside S2 and S3 so CMOS cannot be assigned to S1 without
  stage-specific PVT timing evidence.
- **RX evidence citation.** The RX non-regeneration and Vce evidence now cites the
  newer record, which grades the binding failure as a `swing` limit, and G2 no longer
  says RX records lack Vce.
- **Clock-interface delta and DR-015.** §Decision lists the post-`dd31205` `DR-015`
  updates to `spec/clock-requirement.md` and defers its 0.4 Vpp/side (0.8 Vpp
  differential) loaded-mux swing lower bound as an **OPEN** exception because switching
  still fails at `ss_wcs`, 1.08 V. R9's resistance-tolerance fallback is dropped
  (±15 % becomes the target while G1 is open, not the untrimmed PDK window); the
  independent ≤ −8 dB SDD11 fallback is kept as in the base row.

The EE review also identified misses against R4, R10 and R18.

- **R4.** The lowest steady differential TX pad swing at 1.08 V was 123.8 mVppd
  against 500 mVppd. R4 calls for a loaded PRBS-7 transient over PVT-full.
  [TX sizing record](../../sim/tx/records/20261123-211956-ee22e3c-vce/record.md)
- **R10.** Only 13 of 27 HBT corners met the first-look CTLE peaking check.
  R10 calls for the response at each setting and the combined channel, FFE
  and CTLE pulse response over PVT-full.
  [RX AC record](../../sim/rx/records/20261123-102613-14d2158/record.md)
- **R18.** The extracted pad metal plus simulated ESD clamps already give
  119.5–125.9 fF per leg at 5 GHz, above the 100 fF target. This lower-bound
  model stays below the validation plan’s 150 fF fallback trigger.
  [DR-012 pad model](DR-012-pad-cap-extracted-r18.md)

## Decision

The PR carrying this record asks for ratification of the following, as
**targets**, at the content of the files named below as they stand on the head
of this PR after the merge of `main` that carries it. Relative to commit
`b347d55`, which the first draft named, the changes in the ratified set are:
R2, R3, R9 and the status and evidence notes in `spec/target-spec.md`; the 2026-11-02
sibling-comparison refresh (`dd31205`) and the subsequent `Level / load` and
`Buffer / load` updates from `DR-015-mux-clock-swing` (`45b710b`, `0cb0991`) in
`spec/clock-requirement.md`; the `spec/README.md` index and record notes; and
`spec/validation-plan.md`, added after `b347d55` (it states the basis of each
budget and the validation gates, and is ratified as the plan of record, not as a
result). Records DR-005 to DR-015 were added after `b347d55` and are **not**
ratified by this PR; DR-001 to DR-004 and `spec/channel/` are unchanged since
`b347d55`:

- `spec/target-spec.md` rows R1–R22 (R2, R3, R9 as revised), their targets, fallbacks (5 Gb/s) and
  stretch values (12.5 Gb/s), and the binding conditions and corner sets
  written in the rows.
- `spec/clock-requirement.md` as the clock interface this block needs from a
  sibling and the comparison against `sg13g2-vco`, `sg13g2-pll` and the LC PLL
  canary, **except** the `0.4 Vpp per side (0.8 Vpp differential)` loaded TX mux
  swing lower bound in the `Level / load` row (and the matching `≥ 0.8 Vpp
  differential at the TX mux squarers` threshold in `Buffer / load`) imported
  from unratified [`DR-015-mux-clock-swing`](DR-015-mux-clock-swing.md). That
  bound is **deferred (OPEN with DR-015)**: at 0.4 Vpp per side switching still
  fails on `mux2to1_cml` at `ss_wcs`, 1.08 V (4.1 mVppd output at −40 °C,
  31 mVppd at 27 °C), and no sufficient loaded swing or squarer/tail resizing is
  closed yet. The qualitative `Level / load` requirement (differential CML levels
  into the clock buffer, graded at the receiver's stated load) and the conclusion
  that no sibling is a complete clock provider today are included.
- `spec/channel/` CH-A and CH-B as the declared channel (DR-004).
- DR-001 to DR-004, as the reasoning behind the rows. DR-001 §Decision 3 and its
  16:1 table still say the last two stages are CML and the boundary is at the first
  divided clock; R2 as revised supersedes that wording until a per-stage record
  exists (a new record will say so). DR-003 §Decision ("no collector node may
  exceed 1.32 V", 94 % of BVCEO) and its Consequences line ("A CML rail above
  1.32 V needs a superseding record") still carry the old ceiling; R3 as revised
  (Vce ≤ 1.26 V, 90 % of the 1.4 V BVCEO, transients included) supersedes that
  node-to-ground ceiling until a superseding record exists. DR-003 is append-only
  and is not edited in place. DR-003's claim that the stack (tail + pair + load)
  fits 1.2 V CML at 0.3–0.5 Vppd is excluded from ratification. At 1.08 V the
  RX latch regenerates but misses its 0.25 V decision level in six corners.
  The TX tail headroom at the same rail is documented in G2 above.
  [RX latch swing record](../../sim/rx/records/20261123-102613-14d2158/record.md)

**R3 numerical ceiling: deferred to the operator.** Ratifying R3 ratifies the
Vce/reverse-Vbe extraction method and the corner set, not the 1.26 V figure. Three
choices await the operator and are not made by an agent: (a) the maximum in-scope
RX input swing (the 800 mVppd, zero-loss drive that reaches 1.309 V at
`hbt_wcs`/1.320 V/−40 °C, or a smaller envelope); (b) whether the 90 % derating of
open-base BVCEO applies to driven bases; (c) the ceiling itself and any
low-rail headroom floor. Until they are set, G2 stays open and R3 stays target
only. Once set, a driven-input Vce above the chosen ceiling inside the chosen
envelope **fails G2**: the fix is a design change or a superseding record, not a
relaxed R3, and the failing corner and device are cited in the G2 record.

This record does **not** ratify: any measured or simulated result, any BER or eye
figure (never "measured", DR-002), DR-005 to DR-015 (including DR-015's
0.4 Vpp/side loaded-mux swing bound in `clock-requirement.md`), or any numeric
target change other than the R3 (Vce ≤ 1.26 V, with the deferral below) and R9
(±15 % untrimmed target, no resistance-tolerance fallback, ±10 % trimmed stretch,
SDD11 ≤ −8 dB fallback kept) proposals above. Apart from the R2,
R3 and R9 corrections above, no parameter-table target, corner, fallback or
stretch value in `spec/target-spec.md` is edited by this PR; the status line now
points here and still says `not ratified`. A key verdict of `request-changes`, `uncompetitive` or
`escalate` leaves the spec proposed; the fix goes in a later PR, and agents do
not relax a row to obtain approval.

## Consequences

- The EE and market key holders must each post a `RATIFY-KEY` marker on the
  reviewed head. The holders must be independent of one another and of the PR
  author. [Issue #44 ratification criteria](https://github.com/2AMLogic/sg13g2-serdes/issues/44)
- Only the operator's approval of this PR ratifies the spec. Whether the
  status line and the Status field of DR-001 to DR-004 and DR-016 then change from
  proposed is the operator's call; no agent marks them ratified.
- After ratification, #5 is updated so its items 5–8 can be filed or released.
- A ratified target is not a design result: R1–R22 remain unverified until the
  testbenches and the link chain in `CLAUDE.md` produce evidence.
