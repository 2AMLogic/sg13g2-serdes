# DR-018: RX latch and clock-buffer collector nodes brought under R3's 1.32 V at +10 % supply

- **Status**: proposed (ratification is the operator's act on merge)
- **Date**: 2026-11-23, revised 2026-12-07
- **Decided by**: Builder agent, issue #266 (RX half of the operator ruling on #249)

DR-NNN is the next unused number at merge time and is the permanent ID. This record was
drafted as DR-015, then DR-016; `DR-015` and `DR-016` have since merged as
`DR-015-mux-clock-swing.md` and `DR-016-pinned-input-edits-owe-erratum.md`, and PR #47
proposes DR-017, so it is numbered DR-018 provisionally. Whichever record lands second
takes the next unused number at merge.

## Context

DR-005 (TX) found that a stage with resistor loads returned to the rail, and an off-side
collector resting at the rail, cannot hold "no collector node > 1.32 V" at +10 % supply,
and said the finding applies to later rail-referenced stages. The RX per-device Vce pass
([`sim/rx/records/20261123-025159-fedf656-vce/`](../../sim/rx/records/20261123-025159-fedf656-vce/record.md),
and first seen in `20261027-022309-00c2ed7`) showed it: latch `qs1/qh1` (qn) at 1.3901 V
and `qs2/qh2` (qp) at 1.3481 V (hbt_bcs/1.320 V/125 C), clock-buffer `qq2a/qq2b` (b270, b90)
at 1.3239/1.3236 V (hbt_bcs/1.320 V/-40 C). Every Vce stayed under BVCEO 1.4 V; only
collector-to-ground exceeded R3. The operator ruled on #249 (option `a`): keep R3 as
written and redesign the over-limit nodes. Option 3 of DR-005 (restate R3 on Vce stress)
is therefore not taken, and R3 is unchanged.

Cause of the latch overshoot, simulated at hbt_bcs/1.32 V/125 C before choosing the fix:
when the clock hands current from one pair to the other, the cross-coupled hold pair's
base-collector capacitance carries the 0.45 V swing of one collector (`qp`, 0.73 -> 1.18 V)
into the other (`qn`, resting at the rail with no load current) and lifts it about 70 mV
above the rail (1.30 -> 1.35 V in the 2-3 ns window; 1.39 V peak over the whole run). The
clock-buffer overshoot is the same effect, 4 mV.

## Decision

Use a shared 95 Ω return from VDD to the latch load node and 180 Ω loads from that node
to each collector. The common return lowers the voltage at which an off-side collector
rests. The larger differential loads recover regeneration swing at low supply. The two
40 Ω tail resistors retain their original values. Each I and Q clock chain uses a 5 Ω
shared return for its 100 Ω first-stage loads and another for its 225 Ω second-stage
loads. The first stage previously had only 2 mV of simulated margin with the ideal clock.

A diode drop would consume about 0.8 V of headroom. DR-003 identifies a speed cost for
the high-breakdown HBT alternative. The operator selected the load-return approach
under the existing R3 limit in [#249](https://github.com/2AMLogic/sg13g2-serdes/issues/249).

## Sizing evidence

The December study compares the original rail returns and the revised netlists with the
same stimuli at all 27 HBT, supply and temperature corners. A quiescent code-7 CTLE
supplies the data common mode while the differential input pulses exercise the latch.
An intermediate 16 Ω return with 100 Ω loads and the revised clock buffer reached
1.36655 V at the latch and missed the 0.10 V floor at the cold, weak, low-supply
corner. The November fixed-bias run and its short R20 transient are historical.
Use the [December record and replay inputs](../../sim/rx/records/20261207-rx-collector-ceiling/record.md)
for sizing and cost. Replaying the 27 exact CTLE DC common modes (0.73803–1.04471 V)
also passed the floor and collector limits at every corner and gave the same 18 decision-level passes.

| Revised transient stress | Highest value | Governing corner |
|---|---:|---|
| Latch collector to ground | 1.31076 V | hbt_bcs, 1.320 V, 125 °C |
| Clock stage 1 collector to ground | 1.30223 V | hbt_wcs, 1.320 V, −40 °C |
| Clock stage 2 collector to ground | 1.30691 V | hbt_bcs, 1.320 V, −40 °C |
| Driven CTLE collector to ground | 1.31451 V | hbt_wcs, 1.320 V, −40 °C |

Across the latch and clock transistors, maximum Vce was 1.21923 V and maximum reverse
Vbe was −0.28420 V. For the driven CTLE those maxima were 1.30890 V and −0.33354 V.
The limits are 1.320 V collector to ground, 1.4 V Vce and 1.0 V reverse Vbe.

## Consequences and prerequisites

- **Operating point (simulated; see the record's addendum and erratum).** At
  hbt_bcs/1.320 V/125 C, at the 0.742 V code-7 CTLE common mode, both clock-steering
  tails are saturated (`Qts` Vce average 0.105 V, base-collector +0.616 V; `Qth` Vce
  0.427 V, +0.301 V). The tail-emitter current exceeds the current reaching the
  collectors by 1.048 mA (the 2.404 mA tail current, 44 %): that is the deficit
  (`ideficit_avg`, tail emitter minus shared load return), not a pin measurement. The
  current entering the clock pins, sensed with 0 V sources, is 1.059 mA for the one
  latch simulated (0.631 + 0.428 mA; 1.059 mA at the fixed-CM replay). With four latch
  instances wired as in `rx_top` the I pair draws 1.293 mA. Every stress and timing
  figure here, and the 95/180 ohm sizing itself, is an outcome at that bias and is
  **provisional** on it. Raising the latch input common mode and re-running the
  27-corner sizing is an open prerequisite; the pin current is also absent from the
  20 fF-only R20 duty and quadrature results. Saturated-tail charge storage as the cause
  of the nine 0.25 V misses is untested.
- **Mechanism.** The 2x2 over return (0.001/95 ohm) and load (100/180 ohm), all with the
  revised clock buffer, gives collector peaks of 1.41598 / 1.30255 V (load 100 ohm) and
  1.50481 / 1.31076 V (load 180 ohm). The 95 ohm return changes the peak by -113.43 mV at
  100 ohm and -194.05 mV at 180 ohm; the 180 ohm load adds 88.83 mV at the near-short
  return. The return is the dominant lever and the 180 ohm load restores speed. The
  earlier 1.41862 V cell came from the `before` design, whose clock loads return directly
  to VDD, so it is valid only for the original whole-circuit comparison (-107.86 mV).
  The 9.24 mV latch margin is insensitive to data edge rate (<0.01 mV) and grows with
  added capacitance. Ganged +/-14 % resistor skew moves it to 7.07 mV (-14 %) and
  11.63 mV (+14 %).
- The Context's Cbc-injection mechanism describes the original design.

- Both latch polarities reached 0.10 V within 5.95–23.59 ps at every corner on the
  revised circuit. In the matched December runs, the count reaching 0.25 V on both
  edges within 100 ps rose from 17/27 to 18/27. Every December original crossing
  survived, and hbt_wcs at 1.200 V and 27 °C gained both crossings. That gain is a
  swing change, not a timing one: the corner's peak |q| moved from 0.2375 V to
  0.2549 V, 4.9 mV clear of the 0.25 V level, with crossings at 96.18 / 95.64 ps.
  At the remaining nine corners, on both polarities, the latch output asymptotes
  below the 0.25 V decision level (peak |q| 0.128-0.241 V) and never reaches it at any
  time. The request sets `on_unreached` to null, so the tool reports these as
  `pass_partial` with no verdict. They are **recorded here as disclosed swing
  failures** of the 0.25 V decision level, not as timing failures and not as absent
  verdicts. No corner in the grid crosses either level later than 100 ps (slowest
  97.58 ps at hbt_typ/1.200V/-40C). Eight of the nine sit at the −10 % supply rail
  that R3 declares in range. Differential peak-to-peak swing
  changed by −9.42% to +16.16%.
- Against the November baseline named in #266, both edges still reach 0.10 V within
  100 ps at all 27 corners, with longer crossing times at every corner. The 0.25 V
  count fell from 21/27 to 18/27. Both crossings were lost at hbt_typ/1.080V/125C,
  hbt_bcs/1.080V/27C and hbt_wcs/1.200V/-40C. The original circuit also missed both
  crossings at those corners under the December stimulus. Both crossings survived
  at hbt_bcs/1.200V/-40C, where rise/fall times went from 22.02/18.38 ps in November
  to 92.84/92.54 ps on the revised circuit. November used a fixed `0.8167 × VDD`
  data common mode with no explicit transient maximum step. Both December runs use
  code-7 CTLE bias and a 0.1 ps maximum step. The
  [historical timing table](../../sim/rx/records/20261207-rx-collector-ceiling/record.md#comparison-with-the-november-baseline)
  gives both edges at both thresholds for all 27 corners.
- With the ideal 5 GHz source and 20 fF per output, both original and revised clock
  pairs give 50.00% high duty. The 90° and 270° edges lead the reference rise by
  50.00 and 150.00 ps. These are direct settled crossings after 50 ns of warm-up
  with a maximum step of 0.1 ps. The largest swing loss on either pair was 43.29 mV
  (hbt_bcs, 1.200 V, −40 °C). The largest relative loss was 3.73% (hbt_bcs, 1.080 V,
  27 °C). The older duty-miss count and its small before/after deltas are superseded.
- **Converter closure is a prerequisite for accepting the latch-to-CMOS interface.**
  The unloaded latch mean output common mode fell by 100–140 mV across matched
  corners. The 0.25 V differential crossing alone cannot establish the converter's
  output levels or timing. Re-run the loaded latch and converter with this bias and
  retest both CMOS levels and transitions across the converter grid before sign-off.
  The original converter failed its first-look bounds at 43 of 45 corners. Connected
  R8 pad sensitivity and R12 input jitter tolerance at the affected corners remain
  prerequisites for a receiver-performance claim. [Converter evidence and open work (#251)](https://github.com/2AMLogic/sg13g2-serdes/issues/251)
  · [Boundary decision (#253)](https://github.com/2AMLogic/sg13g2-serdes/issues/253)
- **R3 closure on the revised RX is bounded, not complete, under resistor variation.**
  The smallest schematic latch margin is 9.24 mV (driven CTLE 5.49 mV at 1.31451 V). Every
  resistor is ideal because no resistor geometry is selected yet; this is a design
  choice, not a tool gap (`rsil` loads via `osdi_preload`, klayout-tools#3818 is closed).
  A ganged +/-14 % sheet skew at the four hbt_bcs/hbt_wcs x -40/125 C corners at 1.320 V
  keeps the latch and clock buffers under 1.32 V (latch margin 7.07 mV at -14 %). The
  driven CTLE's resistors, per-resistor mismatch and the gf180-tmds-tx DR-0013 `res_*`
  corner and Monte Carlo re-run remain an open prerequisite for calling R3 met. The result stands only as: R3 holds at the 27 HBT/CAP/DIO corners with ideal resistors. Select resistor geometry and check resistor
  corners, mismatch and extracted parasitics before physical sign-off. Update the
  latch and clock layouts and rerun DRC and LVS.
- The latch stress bench loads one clock pair with a latch and leaves 20 fF on every
  clock output. The R20 bench uses the four capacitors alone. In the assembled RX,
  each phase drives two switch bases. Verify stress with that fanout and the provider's
  source impedance, common mode and edge rates. The ideal-source results establish
  neither delivered-clock jitter nor the operating margin with an implemented clock.

## Erratum 2026-12-08: reverse Vbe maxima, binding corners, resistor corners

Appended after the ratification EE-key request-changes verdict at `09b7a2a`; the text above is unchanged. The evidence is the [record's erratum of the same date](../../sim/rx/records/20261207-rx-collector-ceiling/record.md#erratum-2026-12-08-reverse-vbe-maxima-and-binding-corners-per-r3-limit), which reads the archived reports back; nothing is re-simulated.

- **Reverse Vbe maximum (wrong above).** "Maximum reverse Vbe was −0.28420 V" for the latch and clock, and "−0.33354 V" for the driven CTLE, are single-device values at hbt_bcs/1.320 V/125 C (latch) or a different corner, not grid maxima. The 27-corner maxima are −0.79446 V (latch and clock, `clk_xclk_qq2b`, hbt_wcs/1.080 V/−40 C) and −0.89227 V (driven CTLE, hbt_wcs/1.320 V/−40 C). Margin to the 1.0 V limit is 206 mV and 108 mV, not 716 mV and 666 mV. R3 is still met at all 27 corners; this DR does not rely on the larger margin.
- **Binding corners.** The 1.31076 V latch collector and 1.21923 V latch Vce are the hbt_bcs/1.320 V/125 C values. Clock-buffer collector (1.30691 V), driven-CTLE collector and Vce (1.31451 V, 1.30890 V) bind at the cold weak-process corners at 1.320 V, and every reverse-Vbe maximum binds at hbt_wcs/−40 C. Read each R3 limit against its own corner in the record's table, not the summary corner.
- **Divergence from sibling precedent.** gf180-tmds-tx DR-0013 requires `res_ff`/`res_ss` resistor corners for any resistor-dependent claim. This DR does not meet it: the 27-corner grid varies HBT, CAP and DIO only, with ideal `res`. The only resistor variation is the ganged ±14 % skew at four corners (a single ×1.00 control, no mismatch, no Monte Carlo), run off the `layout/toolchain.json` klt 0.9.0 pin. The R3 result for the latch and clock buffer therefore holds at the 27 HBT/CAP/DIO corners with ideal resistors and is bounded, not closed, under resistor variation; the driven CTLE has no resistor variation at all. Closing this to DR-0013's standard is a prerequisite for physical sign-off.
- **Still open (F4).** The 9.24 mV margin is not yet bounded at a de-saturated common mode; the 95/180 Ω sizing stays provisional on the saturated-tail bias described under "Consequences and prerequisites".

## Erratum 2026-12-08 (second): reverse Vbe sign convention

Appended after the Judge's request-changes verdict at `3cf34478`; the text above, including the erratum above this one, is unchanged. The evidence and the full tables are in the [record's second erratum](../../sim/rx/records/20261207-rx-collector-ceiling/record.md#erratum-2026-12-08-second-sign-convention-of-reverse-vbe-withdraws-the-reverse-vbe-claims-of-the-erratum-above); nothing is re-simulated.

- **Convention.** `*_vbe_node` is `v(emitter) - v(base)` and `*_vbe_rev_max` is its `max` against `limits.max = 1.0`. Reverse bias is positive; a negative value is forward bias.
- **Withdrawn.** The "Reverse Vbe maximum (wrong above)" bullet and the clause "every reverse-Vbe maximum binds at hbt_wcs/−40 C" of the erratum above are withdrawn. The −0.79446 V and −0.89227 V figures are grid minima, the most forward-biased instants, not maxima. The original sentences "Maximum reverse Vbe was −0.28420 V" (latch and clock) and "−0.33354 V" (driven CTLE) were grid maxima and stand.
- **Corrected values.** Signed grid maxima: −0.284198 V for the latch and clock (`latch_xl_qh1`, hbt_bcs/1.320 V/125 C) and −0.333535 V for the driven CTLE (`ctle_hi_c0_xdh0_spa2`, hbt_wcs/1.080 V/125 C). Margin to the 1.0 V limit is 1.284 V and 1.334 V; no junction is reverse-biased on the grid. The latch and clock reverse-Vbe limit binds at hbt_bcs/1.320 V/125 C, with the latch collector ceiling and Vce.
- **Unchanged.** The collector-ceiling and Vce binding corners, the resistor-corner divergence from gf180-tmds-tx DR-0013, and the open F4 item in the erratum above stand. R3 is met at all 27 corners; no pass/fail result moves.

## Erratum 2026-12-08 (third): forward-bias inference withdrawn

Appended after the Judge's request-changes verdict at `05f56f5c`; the text above is unchanged. The evidence is the [record's third erratum](../../sim/rx/records/20261207-rx-collector-ceiling/record.md#erratum-2026-12-08-third-the-grid-min-column-is-a-minimum-of-per-transient-maxima-withdraws-the-forward-bias-inferences-of-the-erratum-above); nothing here changes the R3 grading.

- **Label.** The −0.79446 V and −0.89227 V figures in the second erratum are the minimum, over devices and corners, of the per-transient maxima of `v(emitter) - v(base)`. They are not instantaneous minima.
- **Withdrawn.** The phrase "the most forward-biased instants" in the second erratum's "Withdrawn" bullet, and any inference that they locate peak forward bias. A replay at hbt_wcs/1.080 V/−40 C gives −0.794462 V maximum and −0.933828 V minimum for `qq2b`, and −0.732405 V maximum and −0.899435 V minimum for `qs2`. Peak forward bias and its corner are not established by the archive.
- **Unchanged.** The signed maxima (−0.284198 V latch and clock, −0.333535 V driven CTLE), the 1.284 V and 1.334 V margins, the binding corners and the R3 pass result. The 716 mV and 666 mV figures are 1 V minus the magnitude of those maxima; they are not restored.

## Erratum 2026-12-08 (fourth): closure-path and evidence-tier claims narrowed

Appended after the ratification EE-key request-changes verdict at `f40f6244` (the Champion routing comment on PR #268); the text above is unchanged. The figures attributed to the EE key below are from its replay and were **not** re-derived here; nothing is re-simulated. The [record's fourth erratum](../../sim/rx/records/20261207-rx-collector-ceiling/record.md#erratum-2026-12-08-fourth-closure-path-and-evidence-tier-claims-narrowed) carries the same text.

- **F1, de-saturation is not a named closure path.** "Raising the latch input common mode and re-running the 27-corner sizing" (Consequences, first bullet) is withdrawn as a closure path. The EE key reports the `Qts` collector at or under 0.344 V at all 27 corners with the clock high at the latch base at 0.953–1.060 V, so de-saturating `Qts` by data common mode needs about 1.6 V, roughly 0.3 V above the +10 % rail. The reachable lever, a lower clock-buffer output common mode, would re-open the 5/100/225 Ω clock sizing. This DR therefore owns the saturated-tail bias as the design point of the 95/180 Ω sizing: the sizing is valid at that bias only, and no lever is claimed to remove it. The "still open (F4)" bullet of the first erratum is read the same way.
- **F2, resistor bound.** The ganged ±14 % skew holds `Rsl` and `Rtail` fixed in ratio and moved the latch margin only ±2.2 mV; the EE key attributes the peak to `v(vl)` recovering to 1.30751 V at the clock crossover, not to the DC drop. The ganged skew is withdrawn as evidence of resistor robustness. The 9.24 mV margin is unbounded under per-resistor mismatch; per-resistor mismatch and Monte Carlo are the owed evidence, and they have not been run.
- **F3, R20.** The 50.0000 % duty and 50.000/150.000 ps leads come from ideal symmetric sources into matched 20 fF loads, a bench in which duty and quadrature error cannot appear. The EE key's `rx_top`-fanout replay puts the delivered clock high at 0.953 V, not 1.305 V, so 1.56 Vppd is not the delivered swing. These figures are **not offered as R20 evidence**; R20 duty, quadrature and swing are unverified for this circuit.
- **F4, driven CTLE.** `design/rx/netlists/ctle.spice:20-21` still returns its 60 Ω loads to the rail, the topology DR-005 found cannot hold 1.32 V at +10 % supply. Its 5.49 mV pass is on ideal resistors with no resistor axis, and by F2's argument only mismatch could show it. **R3 is recorded as not established for the driven CTLE.** This PR does not change the stage; R3 is unchanged and not relaxed.
- **Unchanged.** The latch and clock collector, Vce and signed reverse-Vbe results at the 27 HBT/CAP/DIO corners with ideal resistors, and the disclosed nine 0.25 V decision-level misses.

## Erratum 2026-12-09 (fifth): citation corrections and connected-receiver qualification

Appended under the operator's scoped ruling on PR #268 (2026-12-09), after the ratification EE-key review at `5a4c8a6`; the text above is unchanged. Nothing is re-simulated and no result moves.

- **Citation corrections to the fourth erratum and the first erratum.** "DR-005" in the fourth erratum's F4 bullet means `spec/decisions/DR-005-tx-collector-ceiling-at-plus-10pct-supply.md` (the TX collector-ceiling record). A second file, `DR-005-digital-timing-budget.md`, shares the number and is not the one cited. "DR-0013" in the first and second errata is the **sibling repository's** decision, gf180-tmds-tx `decisions/0013`; it is not this repository's `DR-013-r19-extracted-clamp-iv.md`. This repository's own requirement is R3's "PVT-full" Corners column (`spec/target-spec.md`, row R3 and the PVT-full definition), which gangs the resistor corner to the process index; the 27-corner grid runs ideal `res` and so does not cover that declared set. The fourth erratum's "F1-F4" are the EE key's findings at `f40f6244`; the first erratum's "still open (F4)" is an earlier round's numbering.
- **Connected-receiver qualification of the nine 0.25 V misses.** At nine of 27 corners (eight at the 1.080 V rail, the ninth hbt_wcs/1.200 V/−40 °C) the latch output never reaches the 0.25 V decision level. That is a result of the one-latch bench with an ideal clock source and the CTLE-common-mode input. It is **not** a result for the connected receiver. With the converter, the clock path and the CTLE connected, this record does not establish whether R8 (50 mVppd at the pad, BER ≤ 1e-12 after the R14 channel) or R12 (jitter tolerance) is met at those corners, nor whether the converter's decision level is 0.25 V. Whether the misses are acceptable is open and needs connected-receiver evidence or an operator ruling. Merging this record does not accept them. All values are schematic simulations, not measurements.

## Erratum 2026-12-11 — implemented RX resistor geometry and pad AC provenance

The “no resistor geometry is selected yet” statement describes the archived
sizing run, not the implemented RX layout. The
[sizing rule](../../layout/analog/rx/resistor-sizing.md) and
[extracted resistor table](../../layout/analog/rx/records/2026-12-11-t073802-437fd65/resistors.csv)
give these nominal values and drawn single-stripe dimensions:

| Devices | Nominal | PDK model | L × W (µm) |
| --- | ---: | --- | --- |
| Latch return `Rsl` | 95 Ω | `rsil` | 5.720 × 0.500 |
| Latch loads `RLp/RLn` | 180 Ω | `rsil` | 12.035 × 0.500 |
| Four clock returns `Rsi1/Rsi2/Rsq1/Rsq2` | 5 Ω | `rsil` | 0.865 × 3.000 |
| Four clock stage-2 loads `RLi2a/RLi2b/RLq2a/RLq2b` | 225 Ω | `rppd` | 0.605 × 1.000 |

The 9.24 mV latch collector margin is still an **ideal-resistor schematic**
result on the 27 HBT/CAP/DIO corners. Selecting and extracting the geometry
does not extend that claim to the physical devices. Recheck collector-to-ground
against the unchanged 1.320 V R3 ceiling, and Vce and signed reverse Vbe
against their separate limits, with the implemented PDK models across PVT
and resistor corners. Independent local resistor mismatch and Monte Carlo
remain open. The ganged ideal-resistance skew is not a substitute.

The archived December pad AC result used 50 fF placeholders on both legs
and sensed one leg's source current. It is historical for that bench. For
the current pad model, see the [extracted-shunt run](../../sim/rx/records/20261211-053744-d08c0c7-r9-extracted-pad/record.md),
which uses unequal shunts and half the difference of the two source currents.
Its impedance magnitudes do not establish R9 DC or SDD11 compliance.

## Erratum 2026-12-11 (sixth): clock-stage binding corners and capacitive-load scope

Appended after the Judge's request-changes verdict at `170c7ef2`; the text above is unchanged. Nothing is re-simulated here; the figures are read from `after/reports/latch_regen.report.json` and the Judge's replay of the revised latch at `hbt_bcs/1.320 V/125 °C`.

- **Clock-buffer binding corner (corrects the "Binding corners" bullet of the 2026-12-08 erratum and the line that carries it forward).** That bullet says the clock-buffer collector (1.30691 V) binds at "the cold weak-process corners". The per-stage maxima over all 27 corners are: stage 2, **1.30691 V on `QQ2a` at hbt_bcs/1.320 V/−40 °C** (best-case-speed, not weak, process); stage 1, **1.30223 V on `QQ1b` at hbt_wcs/1.320 V/−40 °C** (weak process). The table above (Revised transient stress) already lists these corners. Select each stage's corner from this erratum, not from a single "weak-process" label.
- **Capacitive-load claim limited to the simulated cases.** "Grows with added capacitance" (Mechanism bullet) is established only at `hbt_bcs/1.320 V/125 °C` for these nodes and loads: recorded loads (20 fF on each clock-buffer output): 1.31076 V, 9.24 mV margin; **40 fF on each clock-buffer output** (clock inputs of the latch): 1.30659 V, 13.41 mV; **20 fF added on each latch output** (`vl` / `vlb`): 1.29815 V, 21.85 mV. The Judge's pinned-klt 0.9.0 replay reproduces these margins. No claim is made that unloaded latch outputs are the worst case, or that added capacitance adds margin at other loads or corners; the worst-case margin across other loads and corners is unverified.
- **Unchanged.** The 1.320 V R3 ceiling, the 27-corner results, and the disclosed nine 0.25 V misses.

## Erratum 2026-12-11 (seventh): latch-output capacitance nodes

Appended after the ratification EE-key request-changes verdict at `d943f9e2` (finding F1); the text above is unchanged. Nothing is re-simulated; the node names are read from the archived deck `sim/rx/latch_regen.sp` in `addendum/sensitivity/cq20f` of [`addendum-20261207.tar.gz`](../../sim/rx/records/20261207-rx-collector-ceiling/addendum-20261207.tar.gz).

- **Correction to the sixth erratum.** The row "20 fF added on each latch output (`vl` / `vlb`)" names the wrong nodes. `vl` is the shared load return after `Rsl` (`design/rx/netlists/latch_cml.spice`), and the latch has no `vlb`. The archived deck adds `Cqp qp 0 20f` and `Cqn qn 0 20f`: 20 fF from each collector output, `qp` and `qn`, to ground. The latch outputs are `qp` and `qn`.
- **Unchanged.** The 1.29815 V peak and 21.85 mV margin, the evidence path `addendum/sensitivity/cq20f`, and every other statement of the sixth erratum.

## Erratum 2026-12-15 (eighth): per-resistor Monte Carlo on the implemented resistors

Appended for issue #349; the text above is unchanged. Everything here is simulated, not measured. The evidence is the [per-resistor Monte Carlo record](../../sim/rx/records/20261215-165326-365d48c-mc/record.md): the `latch_regen` and `ctle_tran` stimuli re-run with every resistor of `ctle`, `latch_cml` and `clk_buf_quad` the drawn PDK `rsil`/`rppd` device under the `cornerRES.lib` `res_<idx>_mismatch` sections ganged to the HBT / CAP / DIO index, 100 samples per corner, independent per device. The fourth erratum's F2 and F4, and the second erratum's "Independent local resistor mismatch and Monte Carlo remain open", are **partially closed** against that record. Still owed, on #349: the latch and both clock-buffer stages at hbt_typ/1.320 V/−40 °C (100 of 100 samples aborted), hbt_bcs/1.320 V/−40 °C (100 of 100) and hbt_wcs/1.320 V/−40 °C (79 of 100); the numerical repeatability of the latch overage; and HBT mismatch. The only statistical claim made here is the per-corner 3 sigma window of the converged draws: there is no seeded degradation control, and no tail probability, yield or defect rate.

- **Latch whole-run R3 FAIL at hbt_bcs/1.320 V/125 °C (F2).** The collector cards take the maximum from the start of the transient to the end, without `from=` or `to=`, as in the ideal-resistor study. At the campaign’s 0.1 ps maximum step, the `qn` mean was 1.318415 V and its sample standard deviation was 0.96 mV. Three of 100 draws exceeded 1.320 V, with a peak of **1.32030 V** and mean + 3 sigma of **1.32128 V**. The peak on mc48 occurred during start-up at 130.56 ps. On the same draw, `qn` peaked at 1.31882 V in the 2–3 ns functional window. Across all 100 draws, no latch collector crossed 1.320 V in that interval at either 0.1 or 0.08 ps. Its largest per-device mean + 3 sigma moved from **1.32002 V** to **1.31979 V** between those steps. The whole-run estimate moved from 1.32128 to 1.32105 V. Tightening `reltol` to 1e−4 gave a whole-run peak of 1.32029 V. Reducing the maximum step to 0.09 and 0.08 ps gave 1.32019 and 1.32008 V, respectively. The 0.05 ps run aborted. The numerical limit of the start-up excursion remains unresolved. [mc48 solver and timestep probe](../../sim/rx/records/20261225-152400-mc48-numerics/record.md) · [Separate start-up and operating readings](../../sim/rx/records/20261229-232900-r3-timestep/record.md)
- **Mismatch-disabled control (F2).** The physical-resistor control gave a whole-run `qn` peak of 1.31841 V, about 7.65 mV above the ideal-resistor peak of 1.31076 V. This shift was present with local mismatch disabled. The tests changed several quantities together, including the resistor models in the latch, clock buffer and CTLE. The common-mode readings (0.682117 and 0.7417 V) are at 2 ns. They do not identify the cause of the peak near 130 ps. The contribution of each effect remains unresolved. [Control report](../../sim/rx/records/20261219-latch-mismatch-control/record.md)
- **Latch regeneration: amplitude shortfall, and four slow samples.** Counting a crossing only within one data period (400 ps), **970 of 2421 converged samples do not reach the 0.25 V decision level on at least one edge**, 908 of them on neither. This includes every converged sample of the 1.080 V corners except hbt_wcs/125 °C (92 of 100), every sample at hbt_typ/1.200 V/−40 °C and hbt_wcs/1.200 V/−40 °C, and 78 of 100 at hbt_bcs/1.200 V/−40 °C. The record tabulates each corner. Two readings of 498.630 and 498.661 ps at hbt_bcs/1.200 V/−40 °C in the raw report are crossings of a later data period and are counted as unreached, not as delays. Four samples at hbt_wcs/1.080 V/125 °C cross in 100.105 to 100.880 ps, over the 100 ps limit. These are separate from the R3 collector-ceiling failures.
- **Clock buffer: bounded at 27 °C and 125 °C only.** The physical-resistor latch deck aborted in ngspice (`timestep_too_small` at start-up with a singular matrix at an `r3_cmc` `dt` node) at 1.320 V/−40 °C in 279 of 300 samples. All hbt_typ and hbt_bcs samples aborted, along with 79 of 100 at hbt_wcs. Stage 1 binds at hbt_wcs/−40 °C and stage 2 at hbt_bcs/−40 °C, so **the clock-buffer stage margins are still unbounded** at their binding corners. The largest mean + 3 sigma across corners with converged samples is 1.30873 V (stage 2, 21 samples at hbt_wcs/1.320 V/−40 °C). Across the fully simulated 27 °C and 125 °C rows, the largest mean + 3 sigma is 1.30802 V and the peak sample is 1.30815 V, both at hbt_wcs/1.320 V/27 °C. Closing the binding-corner margins requires convergence at −40 °C with the PDK resistor models.
- **Driven CTLE whole-run readings at +10 % supply (F4).** At the campaign timestep, all 898 converged draws kept every collector under 1.320 V. Two draws aborted at 125 °C. The highest reading was 1.31673 V and the largest per-device mean + 3 sigma was 1.31685 V, both at hbt_wcs/1.320 V/−40 °C (800 mVppd, code 7). The estimated 3.15 mV margin applies to the archived CTLE at the default 2 ps maximum step in `tran 2p 7.1n`. The ideal-resistor comparison gave 5.49 mV. The [timestep probes](../../sim/rx/records/20261229-232900-r3-timestep/record.md) also cover the hot-typical latch corner, where the campaign estimated 2.08 mV of margin. Each probe follows the highest recorded draw at its corner. The discretisation error of these two population margins remains unbounded.
- **Vce and signed reverse Vbe.** No sample approaches either limit: latch and clock maximum Vce 1.26992 V, maximum signed reverse Vbe −0.26038 V; driven CTLE 1.31163 V and −0.43285 V.
- **Scope of the bound.** HBT, capacitor and diode mismatch are not varied; the latch bench keeps every limit of the ideal-resistor study (one latch, ideal clock, CTLE common mode, 20 fF per clock output, unloaded latch outputs); 100 samples per corner give a 3 sigma window estimated from 100 draws, not a tail probability. The three over-limit latch samples are a 3 % count at one corner, not a predicted defect rate.

The 1.2 V ±10 % CML range remains the proposed supply target. These simulations establish no continuous RX operating range. At 1.08 V the latch missed its decision level on at least one edge in most draws. The +10 % cold corners lack full coverage, and none of the results is a silicon measurement. Both benches used the CTLE at `365d48c`. Its input network has since changed on `main`.
