# DR-015: TX mux clock swing

- **Status**: proposed
- **Date**: 2026-11-10
- **Decided by**: builder (issue #98); ratification is an operator step

> **2026-12-29 (issue #336):** the slow-corner switching failure reported below
> belongs to the earlier 8 µm cell. The 6 µm cell on `main` passes the cited
> schematic bench. See the [note at the end](#2026-12-29-note-issue-336-the-adopted-mux-switches-at-the-bound).
>
> **2026-12-31 (issue #520):** that 45-corner pass did not hold once the MOS,
> HBT and resistor sections were untied. See the
> [second note](#2026-12-31-note-issue-520-first-squarer-inverter-widened).

## Context

The `mux2to1_cml` bench drives `ckp` and `ckn` in antiphase from 0.4 to
0.8 V on each node (0.4 Vpp per side, 0.8 Vpp differential). The sibling
specs cover different interfaces from the mux's AC-coupled clock inputs.
The sweep tests how the mux output responds to the assumed input swing.

## Options considered

1. Keep the 0.4 V per side bench, say nothing: a mismatch nobody wrote down.
2. Sweep the per-side clock swing on the existing cell and write down what the
   output does (chosen). Sweep: 0.1, 0.2, 0.3 V per side at a fixed 0.6 V
   centre, same 45 corners (5 process x 3 supply x 3 temperature) as the
   default record, on the batch fleet (klt 0.9.0): record
   `sim/tx/records/20261110-232100-f7361f7-ckswing/`. The 0.4 V point is the
   existing record `20261110-224611-4092fc2-mos`, not repeated.
3. Size a clock buffer here: out of scope (no PLL/VCO/buffer design in this repo).

## Decision

**Result.** The mux output differential peak-to-peak keeps rising with clock
swing across the whole sweep, including 0.3 V to 0.4 V per side; no swept swing
saturates it. **A minimum swing at which the mux is "fully switched" was not
found, and is not claimed.** Output peak-to-peak (mV, simulated, sizing
evidence, not a measurement):

| corner | 0.1 V/side | 0.2 | 0.3 | 0.4 (existing record) |
|---|---|---|---|---|
| tt_typ 1.20 V 27 C | 81 | 211 | 382 | 491 |
| ff_bcs 1.32 V -40 C | 262 | 531 | 602 | 619 |
| ss_wcs 1.20 V -40 C | 5.1 | 16 | 43 | 104 |
| ss_wcs 1.08 V 27 C | 2.4 | 5.5 | 12.7 | 31 |
| ss_wcs 1.08 V -40 C | 0.1 | 0.1 | 0.5 | 4.1 |

**Requirement stated** (per node and differential, with load): the mux clock
input needs **at least 0.4 V per side (0.8 V differential peak-to-peak)**,
centred near 0.6 V, into the mux's clock squarers (AC-coupled, self-biased) and
the load of that cell. This is a **lower bound, not a sufficient figure**: at
0.4 V per side the output at `ss_wcs` is 4.1 mV (1.08 V, -40 C) and 31 mV
(1.08 V, 27 C), i.e. **not switched**. That is recorded as a failing
requirement at the slow corner; the bench was not adjusted to hide it. The
needed swing at the slow corner is above 0.4 V per side and was not swept
(scope: the sweep answers whether 0.4 V is generous; it is not).

**Comparison at the revisions pinned in [the clock requirement](../clock-requirement.md).**

| Sibling | Specified interface and load | Does it establish 0.8 Vpp differential at the 5 GHz mux inputs? |
|---|---|---|
| `sg13g2-vco` | Row 7 targets ≥ 0.40 Vpp differential across the unbuffered tank, equivalent to 0.20 Vpp per node for equal antiphase swings. The grading load is the tank alone. [VCO row 7](https://github.com/2AMLogic/sg13g2-vco/blob/2f8af57623c8098bbb12b7903616f00f10c818bc/spec/target-spec.md#L126) | No. The tank target is half the mux lower bound, and adding the squarers changes the load. |
| `sg13g2-pll` | Row 14 proposes single-ended buffer levels of VOH ≥ 0.9 × VDD and VOL ≤ 0.1 × VDD into ≤ 50 fF. The recorded band tops out at 1562 MHz. [PLL rows 1 and 14](https://github.com/2AMLogic/sg13g2-pll/blob/3484d5ed5c25fb65a6694b8ca9254b4b08417a9e/spec/target-spec.md#L79-L92) | No. The levels apply to one pin, and 5 GHz is outside the recorded band. There is no differential swing specification at the squarers. |
| `sg13g2-lc-pll` | I6 imports the VCO's 0.40 Vpp differential tank target. The first stage and its routing may add at most 2.1 fF differential at 5 GHz. [LC PLL load budget](https://github.com/2AMLogic/sg13g2-lc-pll/blob/0508e2fdb9c0ab2970716d5f39f587140bc1b261/spec/target-spec.md#L42-L70) | No. Q1 leaves the output buffer open, and the spec gives no delivered swing into the squarers. [LC PLL Q1](https://github.com/2AMLogic/sg13g2-lc-pll/blob/0508e2fdb9c0ab2970716d5f39f587140bc1b261/spec/target-spec.md#L191-L192) |

## Consequences

- `spec/clock-requirement.md` "Level / load" row gains this requirement.
- The bench stays at 0.4 V per side; `sim/tx/make_tb.py` gains a swing
  parameter defaulting to today's value (default decks byte-identical), and the
  sweep decks use a separate `tx_mosck_` prefix so `sim/tx/run_sizing.sh mos`
  and its record are unchanged.
- The mux does not close at `ss_wcs`/1.08 V at 0.4 V per side. Whether a larger
  swing closes it, or the squarer/tail sizing must change, is open work on the
  mux cell, not a clock-provider question alone.
- The three sibling issues cite this proposal by its draft filename,
  `DR-009-mux-clock-swing.md`. Its permanent reference is DR-015.
  [VCO #319](https://github.com/2AMLogic/sg13g2-vco/issues/319) · [PLL #312](https://github.com/2AMLogic/sg13g2-pll/issues/312) · [LC PLL #206](https://github.com/2AMLogic/sg13g2-lc-pll/issues/206)

## Note (2026-12-01, issue #308): re-run on the series-returned loads

The sweep record this DR cites, `20261110-232100-f7361f7-ckswing`, predates
`bad094e` (2026-11-23), which returns the predriver loads through `XRS`
(10 ohm) and the mux loads through `XRSm` (8 ohm). It was re-run on the decks
regenerated at `9bc1cb0`: same three requests, same 45 corners per swing, klt
0.9.0 client and runner, on the fleet's ngspice-47 (the 2026-11-10 run used
ngspice-46). Record: `sim/tx/records/20261201-004324-4bdf179-ckswing/`.
Output differential peak-to-peak moved by less than 1 % at all 135 points
(re-run / original 0.9922 to 1.0006, median 0.9996) and still rises with
swing at every corner. The table above, in mV, original -> re-run:

| corner | 0.1 V/side | 0.2 | 0.3 |
|---|---|---|---|
| tt_typ 1.20 V 27 C | 81 -> 81 | 211 -> 211 | 382 -> 382 |
| ff_bcs 1.32 V -40 C | 262 -> 262 | 531 -> 530 | 602 -> 601 |
| ss_wcs 1.20 V -40 C | 5.1 -> 5.1 | 16 -> 16 | 43 -> 43 |
| ss_wcs 1.08 V 27 C | 2.4 -> 2.4 | 5.5 -> 5.5 | 12.7 -> 12.7 |
| ss_wcs 1.08 V -40 C | 0.1 -> 0.1 | 0.1 -> 0.1 | 0.5 -> 0.5 |

Two tabulated cells move by 1 mV on rounding. The 0.4 V column is still the
2026-11-10 `-mos` record; its post-`bad094e` counterpart, the mux bench of
`sim/tx/records/20261123-211956-ee22e3c-vce/` (not re-run here), reads
491, 618, 104, 31 and 4.1 mV on the same five corners (whole table: re-run /
original 0.9982 to 1.0003). **The decision is unchanged**: the mux clock input
needs at least 0.4 V per side, that is a lower bound and not a saturating
swing, and the slow corner is not switched at it.

What the series return changed is the collector ceiling, not the swing: the
original sweep's 29 `fail` corners were all `vc_max_mux_outp/outn` above
1.32 V at 1.32 V supply (peaks 1.3224 to 1.3245 V); on the re-run 28 pass,
with peaks of 1.3192 to 1.3203 V, and `ss_wcs/1.320V/-40C` at 0.3 V per side
stays 0.32 mV over (1.32032 V). The mux R3 margin (#272) is therefore thinner
below the stated lower bound than the 1.5 mV measured at 0.4 V per side.
The 16 / 11 / 6 `error` corners (the fixed +-30 mV crossings missing at low
swing) are the same corners in both runs. Status stays `proposed`; nothing
here changes the requirement, the clock-requirement row or the ratified
spec. Appended per the append-only rule; the original text above is
unchanged.

## 2026-12-03 operator ruling on the slow corner

The target is mux switching with **0.4 Vpp per clock input** (0.8 Vpp
differential). It is **not met** at the slow corner (`ss_wcs`, 1.08 V,
−40 °C). With that clock drive, the simulated mux output swings only
**4.1 mVpp differential** and misses both ±30 mV timing crossings.
The operator retained the clock-swing lower bound and assigned the mux
design work to [issue #336](https://github.com/2AMLogic/sg13g2-serdes/issues/336).

The 4.1 mVpp in this ruling comes from the post-`bad094e` mux simulation.
At 0.4 Vpp per input, `out_diff_max − out_diff_min` is 4.106 mV at
`ss_wcs/1.080V/-40C`. The November 10 table used the earlier load.
[November 23 mux report](../../sim/tx/records/20261123-211956-ee22e3c-vce/tx_mos_mux2to1_cml.report.json)

## 2026-12-04 evidence note on collector voltage and clock drive

**R3.** Of the 29 former failures, the simulator reports 28 passes. Six of
those have only 0.13–0.76 mV headroom and remain unresolved. Counted from the collector
measurements rather than overall status, November held 30 points above
1.320 V (the extra one, 0.100 Vpp at `ss_wcs/1.320V/-40C`, was a timing
`error`, collectors 1.32018/1.32020 V); the re-run holds 1, and that same
point now sits 0.85 mV below R3, a seventh sub-millivolt margin. The 29-to-1
overall-status count stands. Both mux
collectors still reach 1.32032 V at 0.300 Vpp per input, `ss_wcs`, 1.32 V,
−40 °C. The 0.07 mV numerical spread from #272 applies only at 0.400 Vpp
and that corner. Collector voltage peaks at different input swings across
corners, so the sweep gives no bound between samples. Each swing covers
5 of the 15 MOS × HBT pairings, or 45 of 135 PVT-full points. The other
90 per swing are unverified, and the proposed CAP/RES/DIO ganging remains
unconfirmed. The open R3 follow-up tracks the 0.32 mV exceedance and the
unresolved margins. [Sweep and margins](../../sim/tx/records/20261201-004324-4bdf179-ckswing/record.md) · [R3 issue #338](https://github.com/2AMLogic/sg13g2-serdes/issues/338)

**Clock drive.** Over 0.1–0.4 Vpp per input, the A-side squarer gain
(`sq_a_max − sq_a_min` divided by input Vpp) ranges from 2.78 to 3.17 V/V
at `tt_typ`, 1.20 V, 27 °C and from 0.55 to 0.65 V/V at `ss_wcs`,
1.08 V, −40 °C. The cold-corner follow-up traced the loss of switching to
insufficient tail-gate drive. With the production cell, 0.640 Vpp per
input fails and 0.641 Vpp passes both ±33 mV output thresholds in all
20 settled cycles. That bracket is specific to this corner and criterion.
The 0.400 Vpp switching target remains unmet there under the ruling above.
[Follow-up simulation](../../sim/tx/records/20261203-192946-4dd9cdc-cold-ckswing/record.md) · [Switching issue #336](https://github.com/2AMLogic/sg13g2-serdes/issues/336)

## Erratum (2026-12-05, PR #315 review): collector-peak figures and engine confound

Correcting the collector-ceiling paragraph of the 2026-12-01 note above
(original text left unchanged).

**Peak figures.** The six figures "peaks 1.3224 to 1.3245 V" (as run) and
"peaks of 1.3192 to 1.3203 V" (re-run) are the **per-swing worst-case
collector maxima** (larger of `vc_max_mux_outp`/`vc_max_mux_outn` over the 45
corners of each drive), not spans over the 29 failing corners. As run: 1.32237 V
(0.1 V/side), 1.32390 V (0.2), 1.32454 V (0.3). Re-run: 1.31924 V, 1.31987 V,
1.32032 V. Over the 29 former `fail` corners themselves the collector peak
spans 1.32006 to 1.32454 V as run and 1.30330 to 1.32032 V on the re-run
(recomputed from the committed `*.report.json` of both records). The
conclusions (28 of 29 pass, `ss_wcs/1.320V/-40C` at 0.3 V per side 0.32 mV over
1.320 V) are unchanged.

**Engine confound.** The 2026-12-01 note pairs the load change (`bad094e`)
with the fleet's ngspice-46 to ngspice-47 move. No run isolates the two, so the
sub-1 % swing band and the collector-ceiling movement are confounded between
the series-returned loads and the engine version; neither is attributed to
one cause here. The 0.4 V/side column was not re-run (cited from the
`-vce` record).

Status stays `proposed`; no requirement or spec row changes. Correcting PR: #315.

## 2026-12-06 note (PR #315, EE-key review): what the collector figures do and do not grade

Appended per the append-only rule; nothing above is edited.

**R3 device limit versus the 1.320 V criterion.** The sweep's `vc_max_mux_outp`
and `vc_max_mux_outn` measurements are graded against 1.320 V, which is the
+10 % rail (1.2 V × 1.1), not R3's device limit. They are a rail-containment
check: the 0.32 mV exceedance at `ss_wcs/1.320V/-40C`, 0.300 Vpp per input
(1.32032 V) is a sub-millivolt overshoot above the rail from Cbc dV/dt into
the load on 20 ps edges. It is not device stress, and it is not carried here
as a reliability risk. The device limit is `npn13G2` BVCEO 1.4 V (min,
`spec/target-spec.md` HBT breakdown paragraph). The sweep measures it as
`vce_max_mux_a1/a2/b1/b2`, which carry **no limit** and are therefore
ungraded (`margin` is null in every report). Recomputed from the committed
`*.report.json` of `20261201-004324-4bdf179-ckswing` (3 swings × 45 corners ×
4 mux devices = 540 samples): the worst `vce_max` is **0.944 V**
(`fs_typ/1.320V/-40C`, `vce_max_mux_b1`), **0.456 V** below BVCEO 1.4 V. The
as-run `20261110-232100-f7361f7-ckswing` record peaks at 0.968 V (0.432 V
margin). Closing the ungraded-limit gap (give `vce_max_*` a 1.4 V limit in the
bench) is tracked on [#338](https://github.com/2AMLogic/sg13g2-serdes/issues/338).
BVCEO is an open-base datasheet minimum and is not simulated (DR-003).

**R3 coverage.** No R3 pass is claimed from the 28-of-29 count. Each swing
covers 45 of 135 PVT-full points (5 of the 15 MOS × HBT pairings), the DIO
corner is absent, there is no mismatch or Monte Carlo, and the only numerical
bound (0.07 mV, #272) applies at 0.400 Vpp alone. A tolerance study covering
0.1 to 0.3 Vpp is the precondition for any R3 pass claim on these drives; it
is open work on #338.

**Clock requirement is contingent on #336.** The sibling requirements filed
from this record ([VCO #319](https://github.com/2AMLogic/sg13g2-vco/issues/319),
[PLL #312](https://github.com/2AMLogic/sg13g2-pll/issues/312), [LC PLL #206](https://github.com/2AMLogic/sg13g2-lc-pll/issues/206))
state at least 0.4 V per side. That figure is the retained lower bound and it
is **not sufficient** with the cell as drawn: at `ss_wcs`/1.08 V/-40 C the
block's measured need with the production cell is **0.641 Vpp per input**
(0.640 fails; 20 settled cycles, ±33 mV thresholds). The 0.4 V target holds
only if the mux re-size on [#336](https://github.com/2AMLogic/sg13g2-serdes/issues/336)
(narrowing the second-inverter NMOS `XMN2a`/`XMN2b` from 8 to 6 um, which
the cold-corner bench showed restores switching at 0.400 Vpp at that corner
only, +4.17 mV margin, +0.364 mA, full PVT unverified) is adopted. If it is not, the requirement on the
siblings rises to 0.641 Vpp per side (1.28 Vpp differential) at that corner.
No sibling candidate meets either figure today (comparison table above).

**Consequence for R4.** A mux that does not switch at `ss_wcs`/1.08 V/-40 C
leaves R4 (TX swing 500 mVppd, PVT-full) unmet at that corner as well, until
#336 closes. This DR does not claim R4 coverage there.

Status stays `proposed`; no requirement or spec row changes. Correcting PR: #315.

## 2026-12-06 correction to the EE review note

**R3 fails at 0.300 Vpp per input.** R3 limits each HBT collector to
1.320 V relative to ground. At `ss_wcs`, 1.320 V, −40 °C, both collectors
reached 1.32032 V with the default solver and 1.32028 V with a 0.1 ps
maximum timestep and tighter tolerances. The completed lower-drive study
also found a solver-sensitive peak at `sf_typ`, 1.320 V, −40 °C and
0.175 Vpp per input (1.31999, 1.32002 and 1.32001 V from base to fine).
All seven marginal samples stayed below the ceiling at their original
drives. The confirmed `ss_wcs` violation requires design correction under
#249. After correction, #338 calls for rechecking both peaks and verifying
the drive and PVT range, or an explicit operator disposition.
[Lower-drive results from PR #339](../../sim/tx/records/20261204-092628-09ffe70-mux-r3-swing/record.md) · [R3 ruling](https://github.com/2AMLogic/sg13g2-serdes/issues/249) · [Range verification](https://github.com/2AMLogic/sg13g2-serdes/issues/338)

The separate collector-emitter check gives a maximum of **0.944034 V**
over the four mux HBTs and 135 drive/corner combinations in the December 1
re-run. That leaves 0.456 V to the 1.4 V minimum BVCEO. The proposed Cbc
feedthrough mechanism is a hypothesis. The data inputs hold the HBT bases
at DC, the 20 ps clock edges enter the squarers, and the archived peak
voltages do not identify the current path.
[Re-run record](../../sim/tx/records/20261201-004324-4bdf179-ckswing/record.md) · [8 µm bench connections](https://github.com/2AMLogic/sg13g2-serdes/blob/9bc1cb0464cd9bd7bf515c90a8a95fdf295e7036/sim/tx/tx_mosck_mux2to1_cml_sw300.sp)

**The operator retained 0.400 Vpp per loaded clock input** (0.800 Vpp
differential) and assigned the cold-corner switching miss to the mux.
At `ss_wcs`, 1.08 V, −40 °C, the bench drove the production cell with
ideal complementary 5 GHz clocks centred at 0.6 V with 20 ps edges.
With the predriver attached and 20 fF on each predriver output, 0.640 Vpp
per input missed the ±33 mV criterion in all 20 settled cycles. At
0.641 Vpp all 20 passed, the first passing sample on the 1 mV grid.
Narrowing the two second-inverter NMOS devices from 8 to 6 µm gave 20/20
passes at 0.400 Vpp in this one-corner trial. Any change to the interface
requires a new operator ruling, including if the resize is declined.
[Fixed-drive results](../../sim/tx/records/20261203-192946-4dd9cdc-cold-ckswing/swing.csv) · [Operator ruling on #336](https://github.com/2AMLogic/sg13g2-serdes/issues/336)

The December 6 clarifications on all three sibling issues incorrectly
made the clock target contingent on the resize. The VCO specifies unloaded
tank swing, the ring PLL specifies a lower frequency band, and the LC PLL
leaves the output buffer open.
Delivery of the target waveform at the loaded 5 GHz mux pins is unverified
for each provider.
[VCO clarification](https://github.com/2AMLogic/sg13g2-vco/issues/319#issuecomment-7451877379) · [PLL clarification](https://github.com/2AMLogic/sg13g2-pll/issues/312#issuecomment-7451877561) · [LC PLL clarification](https://github.com/2AMLogic/sg13g2-lc-pll/issues/206#issuecomment-7451877748)

**R4 pad swing remains open.** At the retained drive, the simulated
4.106 mVpp is the swing across `mp−mn` ahead of the predriver with static
opposite data. It establishes a mux switching failure. A separate
driver-sizing bench with ideal inputs gave 123.8 mVpp differential at the
loaded pads at `ffe1_wcs/wcs`, 1.08 V, −40 °C. That bench bypasses the
mux. End-to-end R4 verification at the cold corner is blocked by mux
switching. Grading the 500 mVppd target requires steady-state PRBS-7 at the
TX pads into 100 Ω differential with the R18 load across PVT-full.
[November 23 pad and mux evidence](../../sim/tx/records/20261123-211956-ee22e3c-vce/record.md#headroom-cost-against-the-baseline-issue-265) · [R4 test conditions](../target-spec.md)

## 2026-12-07 evidence for the clock waveform and collector margins (PR #315)

The 0.400 Vpp/input switching test used 20 ps full-swing linear rise and fall
times at the loaded clock pins. At that drive the ramp slew is 20 mV/ps.
An ideal 5 GHz sinusoid of the same amplitude has a maximum slew of
π × 5 GHz × 0.400 V = 6.28 mV/ps. The switching bracket applies to the
trapezoid. A provider driving the mux with a different waveform still needs
verification at the squarer inputs. The operator retained the 0.400 Vpp/input
target, and #336 owns the cold-corner design failure.
[Clock interface](../clock-requirement.md#required-clock) · [Cold-corner bench](../../sim/tx/records/20261203-192946-4dd9cdc-cold-ckswing/record.md)

At the high-supply R3 failure (0.300 Vpp/input, `ss_wcs`, 1.320 V, −40 °C),
paired ngspice 47 runs isolate the combined load-return change. The larger
collector peak fell from 1.32401 V to 1.32032 V. On the current deck, changing
only the resistor section gave 1.32006 V at `res_typ` and 1.31969 V at
`res_bcs`. The 0.32 mV exceedance is specific to the original `res_wcs`
pairing. Resistor mismatch and statistical spread remain unquantified.
[Paired runs and resistor sensitivity](../../sim/tx/records/20261207-090439-4c11c0e-mux-load-return/record.md) · [R3 follow-up](https://github.com/2AMLogic/sg13g2-serdes/issues/338)

## 2026-12-25 note (PR #315, EE-key findings F1 to F3)

Appended per the append-only rule; nothing above is edited. No new simulation
was run. The operator ruling of 2026-12-25 on PR #315 asked for these three
statements. Status stays `proposed`.

**F1: R3 also fails at the nominal resistor section.** This corrects the
2026-12-07 sentence "The 0.32 mV exceedance is specific to the original
`res_wcs` pairing". Only the size of the exceedance is specific to that
pairing. At 0.300 Vpp per input, `mos_ss`/`hbt_wcs`/`cap_wcs`, 1.320 V,
−40 °C, the larger collector peak is over the 1.320 V ceiling by 0.32 mV at
`res_wcs` (1.32032 V) and by 0.06 mV at the nominal `res_typ` (1.32006 V, klt
status `fail`). Only `res_bcs` clears it, by 0.31 mV (1.31969 V). The
`res_typ` run used the default solver settings and was not repeated at a finer
timestep.
[Paired runs](../../sim/tx/records/20261207-090439-4c11c0e-mux-load-return/record.md)

**F2: clock edge rate.** The switching evidence uses 20 ps linear ramps across
the full 0.400 V swing of each input, which is 20 mV/ps. The clock requirement
now states this as the minimum slew at each loaded pin. A 0.400 Vpp, 5 GHz
sinusoid reaches at most 6.28 mV/ps and does not meet it. Slower edges were not
simulated, so the figure records the condition of the evidence and is not a
measured switching threshold. Meeting it does not close the cold-corner miss
(#336). [Clock interface](../clock-requirement.md#required-clock)

**F3: mux swing and R3 headroom are coupled.** Both are read at `ss_wcs`,
1.320 V, −40 °C. Swing is differential at the mux output; the peak is the
larger collector.

With the drive fixed at 0.300 Vpp per input and only the resistor section
changed:

| Resistor section | Mux swing (mVpp) | Collector peak (V) | R3 headroom (mV) |
|---|---:|---:|---:|
| `res_bcs` | 256.6 | 1.31969 | +0.31 |
| `res_typ` | 284.3 | 1.32006 | −0.06 |
| `res_wcs` | 308.9 | 1.32032 | −0.32 |

Over these three points, each added mVpp of swing raises the peak by about
0.012 mV. A change that gains swing through a larger load resistance therefore
spends R3 headroom.

With `res_wcs` fixed and the drive changed, the relation is not monotonic:

| Drive per input (Vpp) | Mux swing (mVpp) | Collector peak (V) | R3 headroom (mV) |
|---:|---:|---:|---:|
| 0.100 | 45.1 | 1.31915 | +0.85 |
| 0.200 | 144.0 | 1.31985 | +0.15 |
| 0.300 | 308.9 | 1.32032 | −0.32 |
| 0.400 | 494.4 | 1.31848 | +1.52 |

So the 0.012 mV/mVpp slope cannot be used to predict R3 headroom from swing
when drive or device sizing changes. A mux change made for switching (#336) or
for R3 (#338) has to re-check both quantities across drive and PVT.

R4's 500 mVppd is graded at the TX pads, not at the mux output, and no run here
connects the two. The cold-corner switching miss is at 1.080 V supply, whereas
the R3 failure is at 1.320 V. Raising swing for R4 can cost R3 headroom at the
high-supply corner, and the size of that cost for any particular fix is not yet
known.
[December 1 drive sweep](../../sim/tx/records/20261201-004324-4bdf179-ckswing/record.md) · [0.400 Vpp report](../../sim/tx/records/20261123-211956-ee22e3c-vce/tx_mos_mux2to1_cml.report.json) · [Switching #336](https://github.com/2AMLogic/sg13g2-serdes/issues/336) · [R3 #338](https://github.com/2AMLogic/sg13g2-serdes/issues/338)

## 2026-12-28 evidence note on the adopted mux (PR #315)

The lower-drive sweeps and the cold-corner switching misses above were
recorded with 8 µm second-inverter NMOS devices. Commit `5689840b` adopted
the 6 µm devices. In the 45-corner schematic comparison at 0.400 Vpp per
input with 20 ps edges, the adopted cell reaches both ±33 mV thresholds in
all 20 settled cycles at all 45 corners. The worst passing margin is
4.17 mV at `ss_wcs`, 1.08 V, −40 °C. The 0.100–0.300 Vpp sweep and its R3
findings remain evidence for the 8 µm cell. The clock interface stays
proposed and the 6 µm cell still needs lower-drive coverage.
[45-corner switching record](../../sim/tx/records/20261227-162959-0ad7e272-mux-w6-pvt/record.md)

## 2026-12-29 note (issue #336): the adopted mux switches at the bound

The sweep, the "not switched" statement and the "does not close" consequence
above are kept as written. They describe `mux2to1_cml` with both
second-inverter NMOS devices (`XMN2a`, `XMN2b`) at **8 µm**. `main` now carries
the cell with both devices at **6 µm** (commit `5689840b`, PR #491). For that
cell, under the bench conditions below, this note supersedes the earlier
switching conclusion.

**Result (schematic simulation, not a measurement).** At 0.400 Vpp per input
the 6 µm cell reaches both +33 mV and -33 mV on `v(mp)-v(mn)` in all 20 settled
cycles (6 to 10 ns) at each of the 45 sampled corners (5 process x 3 supply x
3 temperature). Its worst margin is +4.1707 mV, at `ss_wcs`/1.08 V/-40 C. In
the same comparison the 8 µm control passes 43 of 45.

| Corner | 8 µm control | 6 µm cell on `main` |
|---|---|---|
| `ss_wcs`, 1.08 V, -40 C | 4.1062 mVpp, 0/20 cycles | 76.5707 mVpp, 20/20 cycles, margin +4.1707 mV |
| `ss_wcs`, 1.08 V, 27 C | 31.2188 mVpp, 0/20 cycles | 198.3729 mVpp, 20/20 cycles, margin +61.4415 mV |

**Bench conditions.** Ideal complementary 5 GHz clocks about 0.6 V with 20 ps
edges, data A held 1 and B held 0, and the mux loaded by the production
predriver with 20 fF on each predriver output. The +-33 mV screen is 3 mV
beyond the bench's +-30 mV timing thresholds; it is not a ratified spec row.
[45-corner comparison record](../../sim/tx/records/20261227-162959-0ad7e272-mux-w6-pvt/record.md)

**What this does not show.** The evidence is this schematic bench only. It does
not cover extracted parasitics, mismatch Monte Carlo, other input waveforms,
data patterns or loads, delivery of the clock at the loaded pins, or R4 at the
TX pads. The clock-swing sweep below 0.400 Vpp has not been run on the 6 µm
cell, so the sweep table above remains 8 µm evidence.

**Requirement unchanged.** The bound stays at **0.400 Vpp per loaded 5 GHz clock
input (0.800 Vpp differential)**, as a lower bound and not a saturating swing.
Status stays `proposed`; no spec row is ratified or relaxed.

## Erratum 2026-12-29 (PR #315, EE-key finding F1 at `e173a537`)

Appended per the append-only rule; nothing above is edited. No new simulation
was run. This corrects the F2 paragraph of the 2026-12-25 note, which says the
clock requirement states 20 mV/ps as the minimum slew at each loaded pin. No
run at another edge rate supports a minimum, so that requirement is withdrawn.
The [clock interface](../clock-requirement.md#required-clock) now leaves edge
rate as an open row and states 20 ps linear ramps (20 mV/ps) as the measured
condition of the switching screen. Neither slower edges nor the 6.28 mV/ps
sinusoid are qualified or ruled out. The 0.400 Vpp per input bound is
unchanged, and the status stays `proposed`. The correction is made in
[PR #315](https://github.com/2AMLogic/sg13g2-serdes/pull/315).

## Erratum 2026-12-31 (PR #315, EE-key finding F1 at `607c0c14`): the adopted mux does not switch at the bound

Appended per the append-only rule; nothing above is edited. This supersedes the
switching conclusion of the 2026-12-28 note and of the 2026-12-29 note (issue
#336). Their 45 sampled results stand, but they tied the resistor section to the
MOS corner, so `mos_ss` was only run with `res_wcs`.

A 405-point schematic grid (MOS x HBT x RES, CAP tied to RES) at 0.400 Vpp per
input shows the adopted 6 µm cell **missing** the ±33 mV screen at `mos_ss`,
1.08 V, −40 °C: with `res_bcs` for all three HBT sections, and with `res_typ`
for `hbt_typ` and `hbt_wcs`. The worst peak is 26.5 mV. With a 5 GHz sinusoid
all nine `mos_ss` points at that supply and temperature miss (worst 16.0 mV).

The 0.400 Vpp per input bound and the `proposed` status are unchanged; no
requirement is relaxed. The cold-corner switching miss recorded in the
2026-12-03 ruling is **not closed**. The design follow-up is
[#520](https://github.com/2AMLogic/sg13g2-serdes/issues/520). The public
clock-port comparisons now in the clock-requirement row are quoted from the
market review and were not re-checked against the datasheets here.
[405-point record](../../sim/tx/records/20261231-063000-607c0c14-mux-unganged/record.md)

## 2026-12-31 note (issue #520): first squarer inverter widened

The 6 µm cell of the note above, with MOS, HBT and RES sections varied
independently (405 points), misses the +-33 mV screen at 0.400 Vpp at 5 points
with 20 ps edges and 9 with a 5 GHz sinusoid, all `mos_ss`/1.08 V/-40 C.
`XMP1a`/`XMP1b` are now 12 µm (was 8) and `XMN1a`/`XMN1b` 6 µm (was 4).

**Result (schematic simulation, not a measurement).**

| Clock at each pin, 0.400 Vpp | Baseline | Candidate | Candidate worst margin to 33 mV |
|---|---:|---:|---:|
| 20 ps linear edges | 400 of 405 | 405 of 405 | +21.08 mV |
| 5 GHz sinusoid | 396 of 405 | 405 of 405 | +5.07 mV |

The sinusoid can be claimed on this grid, so no change to the 0.400 Vpp
interface or the operating envelope is proposed.
[Record](../../sim/tx/records/20261231-074500-30b4148a-mux-inv1/record.md)

**What this does not show.** No extracted parasitics, mismatch Monte Carlo,
non-zero source impedance, other data patterns or loads, or delivery of the
clock at the pins. The wider devices load the clock pins more through the
unchanged coupling capacitors; the input capacitance was not measured. CAP
stays tied to RES. Status stays `proposed`.

## 2027-01-01 note (issue #338) on the adopted mux across clock drive

After the two squarer changes, the former 0.300 Vpp failure at `ss_wcs`,
1.320 V, −40 °C gives **1.29597 V on both collectors** with a 0.1 ps
maximum timestep. The [range study](../../sim/tx/records/20270101-054000-470a7178-mux-r3-range/record.md)
checks 0.100–0.400 Vpp per input at 405 schematic PVT points every 25 mV,
with 5 mV spacing at 1.320 V. Neither collector exceeds R3 in the 6–10 ns
window. The smallest margin is 16.58 mV at 0.400 Vpp, `mos_ss`, `hbt_bcs`,
`res_bcs`, `cap_bcs`, 1.320 V, −40 °C.

With the same 20 ps edges, three points miss the ±33 mV switching screen at
0.300 Vpp per input and all 405 pass at 0.400 Vpp. The lower bound remains
0.400 Vpp per loaded input and the status stays `proposed`. The resistor
samples in the study cover selected high-rail points only.
