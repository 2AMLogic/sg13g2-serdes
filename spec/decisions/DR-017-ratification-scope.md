# DR-017: Scope of the target-spec ratification

- **Status**: proposed (ratification is the operator's act on merge)
- **Date**: 2026-12-07 (revised after EE and market reviews of `03e7fab`)
- **Decided by**: Builder agent, issue #44; the decision is the operator's
- **Fixes rows**: R2, R3, R9 (corrections of unratified rows, see Revision; no other row changes)

Earlier PR heads carried DR-005, DR-008, DR-014, DR-015 and DR-016. The
proposal successively moved as `main` took those numbers, including DR-008
for `DR-008-stage-boundaries`, DR-014 for `DR-014-ckd-cmos-rate` and
DR-015 for `DR-015-mux-clock-swing`. When
[DR-016-pinned-input-edits-owe-erratum](DR-016-pinned-input-edits-owe-erratum.md)
landed on `main`, this proposal moved to DR-017, the next unused number
(`TEMPLATE.md`).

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
  miss their targets, including R2 at the slow 1.08 V corner (DR-017/G3 below).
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
  hands 5 Gb/s streams to CMOS through `lvl_cml2cmos`. This revision proposed
  5 GHz CML (S4, driver, RX front end, four latches and the 5 GHz clock path)
  and a 16-bit CMOS word at 625 MHz. The latter operating point was reopened
  after routed timing failed (see Decision). S1 (625 MHz DDR, 1.25 Gb/s/wire),
  S2 (1.25 GHz), S3 (2.5 GHz), the divided clock path below 5 GHz and the level conversion are
  **OPEN**, with the gate: a per-stage clock- and data-rate list and
  stage-specific PVT post-layout STA or SPICE timing evidence for any
  serializer/deserializer stage proposed in CMOS (≥ 1.25 Gb/s/wire, including
  S1's 0.8 ns interval, or clocked at ≥ 1.25 GHz).
- **R3**: the 1.32 V collector-to-ground limit **stays** (operator ruling on
  [#249](https://github.com/2AMLogic/sg13g2-serdes/issues/249#issuecomment-7110028031),
  2026-11-23: keep R3 as written, redesign the over-limit nodes). A
  collector-to-ground check cannot be replaced by a Vce trace, because the emitter
  voltage varies. R3 adds, alongside it, per-device checks: Vce, reverse Vbe
  (≤ 1.0 V, unchanged) and collector current. BVCEO is a collector–emitter limit,
  so a candidate Vce ≤ 1.26 V (90 % of the 1.4 V `npn13G2` BVCEO, arithmetic) is
  proposed as an additional check. Option 3 in the TX collector-ceiling record
  would replace the collector-to-ground criterion with a Vce criterion. The
  operator retained the collector limit and called for redesign. The additional
  Vce margin for driven bases awaits a decision. **Changing the 1.32 V collector
  limit requires a superseding operator decision.**
  [DR-005 options and ruling](DR-005-tx-collector-ceiling-at-plus-10pct-supply.md)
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
  also existed, so "DR-008" in R2 and elsewhere was ambiguous. R2 now cites
  `DR-008-stage-boundaries` and this proposal as DR-017. The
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
  unchanged and is a proposal until gate DR-017/G1 closes. The −10 dB SDD11 target has no
  supporting record: the pad record covers capacitance only, and a ±15 %
  termination alone gives |Γ| ≈ 0.07 (≈ −23 dB), so SDD11 is set by pad
  capacitance (gate DR-017/G4).

### Gates that keep rows at "target only"

DR-017/G1–G4 below track evidence for individual rows. The validation plan
uses its own G1–G6 for the bounded tests and their stop conditions.

| Gate | Row | What closes it |
|---|---|---|
| DR-017/G1 | R9 | A committed source for the `rppd` window (quoted PDK table or a derivation), plus an `rppd` model run on the RX side over resistor corners |
| DR-017/G2 | R3 | Grade every HBT collector node to ground against the operator's 1.32 V limit. Record transient Vce and reverse-Vbe peaks for every RX and TX HBT over PVT-full. Check the simultaneous device bias and current against the model ranges below. Closure also requires the operator’s input envelope and stress limits. |
| DR-017/G3 | R2 | Identify the domain, clock and per-wire data rate of each stage. Provide stage-specific PVT post-layout STA or SPICE timing evidence for any serializer/deserializer stage proposed in CMOS (≥ 1.25 Gb/s/wire, including S1's 625 MHz DDR / 0.8 ns transfer interval, or clocked at ≥ 1.25 GHz) and for the level converter. The word operating point requires a separate disposition under validation-plan G3. A cell-level converter simulation covers neither word-domain STA nor the integrated seam. |
| DR-017/G4 | R9 | An S-parameter or AC record of termination plus extracted pad for SDD11 to 5 GHz (pad capacitance now exists in DR-012 for R18) |
| R4 loaded swing | R4 | Demonstrate at least 500 mVppd into 100 Ω with the R18 pad model on PRBS-7 across PVT-full. |
| R10 CTLE peaking | R10 | Demonstrate the 0–10 dB range at 5 GHz across at least eight settings over PVT-full, and record the combined channel, FFE and CTLE pulse response. |
| Validation-plan G5 | R18 | Demonstrate at most 100 fF per signal pad including ESD at 5 GHz across PVT-full. A value above 150 fF triggers the plan’s fallback review. |

**DR-017/G2 — TX stress coverage.** The six TX sizing decks each passed 9/9 corners.
The highest Vce in the per-device table was 1.0716 V on the FFE driver’s
`qtp0`–`qtp2`, below the proposed 1.26 V bound. The four HBTs in
`mux2to1_cml` have stress results at 45 of the 135 PVT-full points. Two
of those points lacked a rising-edge crossing but still returned stress values.
The erratum gives a mux collector peak of 1.31848 V to ground (1.5 mV below
the operator's 1.32 V collector limit) at `ss_wcs`, 1.320 V, −40 °C with
**0.400 Vpp per clock input**. That is a passing drive point only.
**Simulated R3 failure at 0.300 Vpp per input:** at the same process, supply and
temperature, the committed refinement exceeds 1.32 V at all three solver
settings; the finest run reports **1.32028 V on both mux collectors** over
6–10 ns (headroom −0.32 mV at the base setting). Cold `sf_typ` at 0.175 Vpp reads
1320.01 mV at the fine setting, a sign that depends on solver settings. These are
simulated results, not measured. Design correction or operator disposition is
tracked in [#338](https://github.com/2AMLogic/sg13g2-serdes/issues/338); G2 stays
open and no limit is relaxed here.
[Mux R3 swing record](../../sim/tx/records/20261204-092628-09ffe70-mux-r3-swing/record.md) The TX `ffe_en` and `tx_lvl_cml2cmos` cells
contain no HBT, so R3 Vce applies to neither cell.
[TX Vce record and erratum](../../sim/tx/records/20261123-211956-ee22e3c-vce/record.md)

**DR-017/G2 — RX collector failures.** On the 27-point HBT grid, 35
(corner, node) pairs across six nodes exceeded 1.320 V to ground. At
`hbt_bcs`, 1.320 V, 125 °C, latch QS1 and QH1 each peaked at 1.39012 V,
and QS2 and QH2 at 1.34814 V. At the same process and supply at −40 °C,
clock-buffer QQ2A and QQ2B peaked at 1.32388 V and 1.32362 V, respectively.
The latch and clock-buffer netlists match the simulated revision (`14d2158`).
The redesign must bring these peaks within the retained limit.
[Per-corner collector maxima](../../sim/rx/records/20261123-102613-14d2158/latch_regen.report.json) ·
[RX redesign ruling, #249](https://github.com/2AMLogic/sg13g2-serdes/issues/249#issuecomment-7110028031)

**RX collector–emitter stress.** On the same HBT grid, the worst quiescent
`ctle_op` Vce was 1.0285 V on `ctle.qfa` and `ctle.qfb` at
`hbt_wcs`/1.080 V/−40 °C. In the driven `ctle_tran` bench, **1.309 V exceeds
R3's proposed 1.26 V bound** at `hbt_wcs`/1.320 V/−40 °C with the `hi`
input. That 800 mVppd input assumes the R4 stretch TX swing and zero channel
loss. R8 specifies only a minimum RX input swing. The bench grades Vce against 1.4 V. Seven code/device maxima at that corner
exceed the candidate 1.26 V ceiling. The worst occurs as one side switches
off. The voltage peak alone gives no simultaneous collector-current density.
The maximum in-scope swing and the applicability of the 90 % open-base
BVCEO derating remain operator decisions.
[Quiescent Vce table](../../sim/rx/records/20261123-025159-fedf656-vce/record.md) ·
[Driven CTLE record](../../sim/rx/records/20261123-102613-14d2158/record.md)

R3 also leaves two questions open for the operator. The record gives no
device-specific basis for applying 90 % of open-base BVCEO to these driven
bases, and the proposed maximum Vce sets no minimum headroom at the low rail.
At 1.08 V and −40 °C, the simulated predriver and main driver tails reach
0.0487 V and 0.0959 V respectively. Both fall below the regular `npn13G2` VBIC card’s
0.4 V lower characterization bound. These results identify a headroom risk.
[TX headroom comparison](../../sim/tx/records/20261123-211956-ee22e3c-vce/record.md)

For DR-017/G2, record simultaneous Vce, Vbe and Ic/Nx at each device’s
voltage and current extrema, including switching and cutoff. Check the
trajectory against the card’s stated ranges of 0.4–2.0 V Vce, 0.65–0.96 V
Vbe, Ic < 3 mA per emitter stripe, Nx = 1–10 and −40 to 125 °C.
The card separately declares `vce_max = 1.6` V. Neither that parameter nor
the characterization range establishes a safe driven-base operating limit.
Any excursion outside the model range, or a missing current trace, leaves
the gate open pending applicable device evidence or a design change.
[Pinned PDK revision](../../sim/pdk.json) ·
[IHP regular npn13G2 model, characterization ranges and voltage limit](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/v0.3.0/ihp-sg13g2/libs.tech/ngspice/models/sg13g2_hbt_mod.lib#L25-L54)

**DR-017/G3 — 625 MHz word domain.** Pre-layout STA at `typ_1p20V_25C` gave
+0.014 ns setup slack (630.5 MHz, 0.9 % margin) with an ideal clock,
no uncertainty or SPEF, and 43 unconstrained endpoints.
[Pre-layout STA report](../../rtl/synth/sta/serdes_digital_top.sta.json)

The six-corner post-route STA used the same 1.6 ns word clock. After one
bounded timing-closure round, setup slack was +0.13280 ns at `typ_1p20V_25C`
and +0.13260 ns at `slow_1p35V_125C`. At **`slow_1p08V_125C`** it improved
from −1.00712 ns to **−0.73221 ns**, with total negative setup slack of
−108.556 ns and 394 setup violations. This sweep used estimated routing
parasitics (`spef_sta: null`). Hold slack was at least +0.09988 ns in all six
corners. The setup miss triggers validation-plan G3’s B3 stop condition.
The 16:1 / 625 MHz CMOS word operating point is **OPEN**. B3 would maintain
10 Gb/s with 32 bits at 312.5 MHz and requires a superseding decision record.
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

### Market decisions for the operator

**R4 and R18.** The market key escalated these rows together. At 1.08 V the
TX sizing run produced 123.8 mVppd against 500 mVppd, and pad metal plus ESD
clamps alone give 119.5–125.9 fF per leg at 5 GHz against 100 fF. Retain
both targets pending complete pad extraction and a PRBS-7 run into 100 Ω
with that load over PVT-full. The pad model is a lower bound and falls below
the validation plan’s 150 fF fallback trigger. The operator must decide whether the 10 Gb/s
link is acceptable at the failing corners in light of the combined result.
[TX sizing record](../../sim/tx/records/20261123-211956-ee22e3c-vce/record.md) ·
[Swing investigation, #286](https://github.com/2AMLogic/sg13g2-serdes/issues/286) ·
[DR-012 pad model](DR-012-pad-cap-extracted-r18.md) ·
[Market review](https://github.com/2AMLogic/sg13g2-serdes/pull/47#issuecomment-7480039068)

**R12.** Which receiver stress case justifies 0.15 UIpp above 10 MHz?
The market key graded that target uncompetitive against a TI retimer's typical
0.6 UI SJ tolerance over 10 kHz–250 MHz at BER 10⁻¹⁵. It also identified a
KR receiver case with 0.115 UIpp SJ plus random jitter, distortion and noise.
These stress conditions affect the comparison. The operator must select the
intended case and evaluate its full mask at the stated BER before accepting
the gap or revising R12. In DR-011's behavioural simulation, candidate 2
met the 0.15 UIpp mask at 30 MHz. Its weakest slew margin was 1.36× at
0.3 MHz, and the analog loop delay still needs a circuit fit.
[CDR candidate comparison](DR-011-cdr-loop-architecture.md) ·
[Market review and comparison sources](https://github.com/2AMLogic/sg13g2-serdes/pull/47#issuecomment-7480039068)

## Revision after the third two-key review (2026-11-30)

The EE key returned `request-changes` at `8f213e3`; the operator's standing ruling
sends it to Doctor first. No target value in any row is changed in this revision;
no row is relaxed.

- **Number collision.** `main` took DR-014 (`DR-014-ckd-cmos-rate`) after this record
  was renumbered; this record is DR-015 and every citation of it in `spec/` is updated.
  (Superseded by the next bullet: `main` has since taken DR-015 as well.)
- **Second number collision.** `main` took DR-015 (`DR-015-mux-clock-swing`) after
  that. This record moved to DR-016 in that revision, with every citation in `spec/` updated
  (target-spec status line, R2, R3, R9, the breakdown note, the `spec/README.md`
  index). Citations of `DR-015` in `spec/clock-requirement.md` and `sim/tx/README.md`
  mean the mux-clock-swing record and are untouched.
- **Judge round on `a043c47` (R3 collector limit).** R3, the breakdown note and
  this record restore the operator's 1.32 V collector-to-ground limit (#249 ruling)
  beside the proposed Vce, reverse-Vbe and current checks; changing it needs a
  superseding operator decision. DR-017/G2 now discloses the simulated R3 failure at
  0.300 Vpp per mux clock input (1.32028 V, [#338](https://github.com/2AMLogic/sg13g2-serdes/issues/338)).
  The R12 question is carried to the operator (see the market-key section).
- **DR-017/G2 disclosure.** Gate DR-017/G2 now compares the driven Vce figure with the candidate 1.26 V bound
  (see DR-017/G2) and cites the updated TX Vce record and erratum.
- **Companion document.** `spec/validation-plan.md` said there is no completed
  transistor-level corner run in the repo; records under `sim/rx/records` and
  `sim/tx/records` now exist (simulated, 27-point or 54-corner grids, not measured).
  The sentence is corrected there.
- **R3 operator selection.** The record no longer says the operator chose option 3;
  nothing committed shows that (see the R3 bullet above).
- **R2 625 MHz clause and S1 DDR stage.** DR-017/G3 records the pre-layout estimate, the routed
  slow-corner setup miss and the validation plan’s B3 stop condition, and R2 and DR-017/G3 mark
  S1 (625 MHz DDR, 1.25 Gb/s per wire, 0.8 ns transfer interval) and the divided clock
  path below 5 GHz **OPEN** alongside S2 and S3 so CMOS cannot be assigned to S1 without
  stage-specific PVT timing evidence.
- **RX evidence citation.** The RX non-regeneration and Vce evidence now cites the
  newer record, which grades the binding failure as a `swing` limit, and DR-017/G2 no longer
  says RX records lack Vce.
- **Clock-interface delta and DR-015.** The loaded-mux swing bound added to
  `spec/clock-requirement.md` after `dd31205` is in scope under the operator's
  December 3 ruling. The Decision below records the production switching failure.
  R9's resistance-tolerance fallback is dropped
  (±15 % becomes the target while DR-017/G1 is open, not the untrimmed PDK window); the
  independent ≤ −8 dB SDD11 fallback is kept as in the base row.

## Revision after the EE review of 2026-12-01

R2 leaves the 625 MHz CMOS word operating point OPEN after the routed timing
miss. The evidence gates above now distinguish timing of the word domain from
timing of each DDR stage and specify the HBT model checks required for R3.

## Open evidence from the 2026-12-07 key reviews

At `03e7fab` the EE key requested changes and the market key escalated R4/R18.
The evidence below is needed before claiming the corresponding targets are met.
[EE findings F1–F10](https://github.com/2AMLogic/sg13g2-serdes/pull/47#issuecomment-7480037423) ·
[Market findings F1–F6](https://github.com/2AMLogic/sg13g2-serdes/pull/47#issuecomment-7480039068)

| Finding | What closes it |
|---|---|
| EE F1 · R3 | Correct the TX mux overshoot (#338) and RX collector violations (#249). Repeat DR-017/G2 over clock drive and PVT-full, including simultaneous bias, current per stripe and reverse Vbe. |
| EE F2 · R2 | Demonstrate loaded production mux switching at the retained clock target. Compare the 8 µm control and 6 µm candidate across the two 45-corner regressions in #336, including both polarities, stress and current. See Decision below. |
| EE F3 and market F1 · R4/R7/R18 | Close the joint R4/R18 decision above. At the R4 load, grade both 20–80 % edges against 30 ps over PVT-full. |
| EE F4 and market F3 · R1/R5/R10/R14 | Only 13/27 HBT corners passed the first CTLE peaking check. Demonstrate 0–6 dB loaded FFE de-emphasis in at least four settings and 0–10 dB CTLE peaking at 5 GHz in at least eight, across PVT-full. Record their combined pulse response through CH-A. Limit reach claims to this 10.0 Gb/s custom link. 10GBASE-R requires 10.3125 Gb/s. [RX AC record](../../sim/rx/records/20261123-102613-14d2158/record.md) |
| EE F5 and market F4 · R6/R9 | Re-run driver-on SDD22 with the revised predriver and resistor corners. For RX, replace ideal 50 Ω legs and placeholder capacitance with the resistor-corner model (DR-017/G1) and extracted RX pad (DR-017/G4). Verify 100 Ω ±15 % untrimmed and each port’s ≤ −10 dB limit to 5 GHz. [Resistor evidence, #240](https://github.com/2AMLogic/sg13g2-serdes/issues/240) · [RX SDD11, #243](https://github.com/2AMLogic/sg13g2-serdes/issues/243) |
| EE F6 and market F2/F4 · R1/R8/R11–R13/R15 | Fit loop delay and jitter to circuit records and sampler noise/offset to mismatch Monte Carlo. Validate held-out corners and stimuli under validation-plan G4. On CH-A at 10 Gb/s, grade 50 mVppd pad sensitivity, lock/hold, the selected R12 stress mask and slip-free tracking at ±300 ppm for 10⁶ UI. Report the PRBS-31 extrapolation to BER 10⁻¹² with its fit range and residual. [DR-002](DR-002-error-rate-methodology.md) |
| EE F7 and market F5 · R16–R18 | Report PRBS-31 rail power (V × I) by function and sum TX, RX, CDR and pads. R16 excludes the clock source. Measure the assembled core-plus-pads bounding box and report the complete extracted pad load alongside it. |
| EE F8 and market F1/F6 · R18/R19 | Reduce and re-extract pad-plus-ESD capacitance against R18 under validation-plan G5. Establish pulse-stress evidence for the 2 kV HBM target on supply and non-HS pins. Qualify and report the serial pins separately. DR-013 supplies DC clamp I–V only. |
| EE F9 · R20 | Verify all four loaded 5 GHz phases over receiver PVT-full, including duty, quadrature, deterministic jitter and ≤ 0.5 ps rms random jitter integrated from the CDR high-pass corner (≈ 1 MHz) to 2.5 GHz. A noise-free crossing slew leaves random jitter open. |
| EE F10 · R21/R22 | Close DRC/LVS on the assembled lane including pads, then re-verify the extracted circuit. Exercise PRBS and loopback through the pad-side switch, and step sampling phase and offset through the control interface to verify eye readout end to end. |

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
result). Records DR-005 to DR-016 were added after `b347d55` and are **not**
ratified by this PR; DR-001 to DR-004 and `spec/channel/` are unchanged since
`b347d55`:

- `spec/target-spec.md` rows R1–R22 (R2, R3, R9 as revised), their targets, fallbacks (5 Gb/s) and
  stretch values (12.5 Gb/s), and the binding conditions and corner sets
  written in the rows, subject to the R2 and R3 deferrals below.
- `spec/clock-requirement.md` as the required clock interface, including
  **0.400 Vpp per input (0.800 Vpp differential)** at the loaded TX mux
  squarers in both `Level / load` and `Buffer / load`. The operator retained
  this lower bound in #336. A different bound requires a superseding ruling.
  At `ss_wcs`, 1.08 V, −40 °C, the production mux (8 µm squarer NMOS)
  reached both +33 mV and −33 mV at its loaded differential output in 0/20 cycles at 0.400 Vpp and 20/20 at
  0.641 Vpp per input. With 6 µm second-inverter NMOS devices, the bench
  passed 20/20 at 0.400 Vpp with 4.17 mV margin at that corner. Production
  switching at the target and the candidate’s wider regression remain open.
  The sibling comparison also remains in scope. No pinned sibling establishes
  all required clock properties at the load.
  [Operator ruling and remaining design work, #336](https://github.com/2AMLogic/sg13g2-serdes/issues/336) ·
  [Loaded switching record](../../sim/tx/records/20261203-192946-4dd9cdc-cold-ckswing/record.md)
- `spec/channel/` CH-A and CH-B as the declared channel (DR-004).
- DR-001 to DR-004, as the reasoning behind the rows. R2 supersedes DR-001 §Decision 3 and its
  16:1 table on stage assignments. DR-001 §Decision 4’s 16-bit word at 625 MHz
  is also excluded under the R2 deferral below. DR-003 §Decision ("no collector node may
  exceed 1.32 V", 94 % of BVCEO) and its Consequences line ("A CML rail above
  1.32 V needs a superseding record") still state that 1.32 V ceiling as DR-003's own decision; R3 as revised
  keeps that node-to-ground criterion (1.32 V, operator ruling on #249) and adds
  per-device stress extraction beside it. The candidate 1.26 V Vce ceiling is
  deferred below. DR-003 is append-only
  and is not edited in place. DR-003's claim that the stack (tail + pair + load)
  fits 1.2 V CML at 0.3–0.5 Vppd is excluded from ratification. At 1.08 V the
  RX latch regenerates but misses its 0.25 V decision level in six corners.
  The TX tail headroom at the same rail is documented in DR-017/G2 above.
  [RX latch swing record](../../sim/rx/records/20261123-102613-14d2158/record.md)

**R2 word operating point deferred.** The 5 GHz CML assignments in R2 are in
scope. Validation-plan G3 has triggered B3, so neither the 16:1 / 625 MHz CMOS
operating point nor B3 (32:1 / 312.5 MHz) is selected by this ratification.
A superseding decision record must select B3 or justify retaining 16:1 with
routed setup and hold closure across the specified corners at 1.6 ns. The
DDR stages, divided clock path and level conversion each retain their own
timing evidence requirement under DR-017/G3.

**R3: collector limit kept; additional Vce ceiling deferred to the operator.**
Ratifying R3 keeps the 1.32 V collector-to-ground limit (operator ruling on #249)
and adopts the per-device stress and model-validity checks in DR-017/G2 and the
corner set. Any change to the 1.32 V limit needs a superseding operator decision;
this record makes none. The 1.26 V Vce candidate remains outside this ratification. Three
choices await the operator and are not made by an agent: (a) the maximum in-scope
RX input swing (the 800 mVppd, zero-loss drive that reaches 1.309 V at
`hbt_wcs`/1.320 V/−40 °C, or a smaller envelope); (b) whether the 90 % derating of
open-base BVCEO applies to driven bases; (c) the additional Vce ceiling itself and any
low-rail headroom floor. Until they are set, DR-017/G2 stays open and R3 stays target
only. Once set, a driven-input Vce above the chosen ceiling inside the chosen
envelope **fails DR-017/G2**: the fix is a design change or a superseding record, not a
relaxed R3, and the failing corner and device are cited in the DR-017/G2 record.

This record does **not** ratify: any measured or simulated result, any BER or eye
figure (never "measured", DR-002), the separate decision records DR-005 to DR-016, or any numeric
target change other than the R3 (additional per-device checks and the deferred Vce candidate, with the 1.32 V collector limit kept) and R9
(±15 % untrimmed target, no resistance-tolerance fallback, ±10 % trimmed stretch,
SDD11 ≤ −8 dB fallback kept) proposals above. Apart from the R2,
R3 and R9 corrections above, no parameter-table target, corner, fallback or
stretch value in `spec/target-spec.md` is edited by this PR; the status line now
points here and still says `not ratified`. A key verdict of `request-changes`, `uncompetitive` or
`escalate` leaves the spec proposed. Under the operator's standing routing, a current-head
EE `request-changes` goes to Doctor, and corrections to this proposal stay on #47; circuit
redesign stays in its linked issues, and a market `uncompetitive` or `escalate` verdict goes
to the operator (R4/R18 and R12 above). Fresh EE and market reviews of the revised head
precede ratification. Agents do not relax a row to obtain approval.

## Consequences

- The EE and market key holders must each post a `RATIFY-KEY` marker on the
  reviewed head. The holders must be independent of one another and of the PR
  author. [Issue #44 ratification criteria](https://github.com/2AMLogic/sg13g2-serdes/issues/44)
- Only the operator's approval of this PR ratifies the spec. Whether the
  status line and the Status field of DR-001 to DR-004 and DR-017 then change from
  proposed is the operator's call; no agent marks them ratified.
- After ratification, #5 is updated so its items 5–8 can be filed or released.
- A ratified target is not a design result: R1–R22 remain unverified until the
  testbenches and the link chain in `CLAUDE.md` produce evidence.
