# DR-016: RX latch and clock-buffer collector nodes brought under R3's 1.32 V at +10 % supply

- **Status**: proposed (ratification is the operator's act on merge)
- **Date**: 2026-11-23
- **Decided by**: Builder agent, issue #266 (RX half of the operator ruling on #249)

DR-NNN is the next unused number at merge time and is the permanent ID. This record was
drafted as DR-015; `DR-015` has since merged as `DR-015-mux-clock-swing.md`, so it is
numbered DR-016 provisionally. PR #47 also proposes DR-016. Whichever record lands
second takes the next unused number at merge.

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

Cause of the latch overshoot, measured at hbt_bcs/1.32 V/125 C before choosing the fix:
when the clock hands current from one pair to the other, the cross-coupled hold pair's
base-collector capacitance carries the 0.45 V swing of one collector (`qp`, 0.73 -> 1.18 V)
into the other (`qn`, resting at the rail with no load current) and lifts it about 70 mV
above the rail (1.30 -> 1.35 V in the 2-3 ns window; 1.39 V peak over the whole run). The
clock-buffer overshoot is the same effect, 4 mV.

## Options considered

1. **Series resistor in the load return** (DR-005 option 1): the load pair returns to a
   node `vl` a few tens of mV below the rail through one shared series R. The off-side
   collector rests at `vl`, so the kick starts lower. Because one side of the pair always
   conducts, the shared R drops a nearly constant I x R. A common voltage shift cancels
   from the ideal differential output. The latch loses collector headroom, and the
   simulated swing cost is about 10 % (see Consequences).
2. **Diode-dropped return.** A Vbe (~0.8 V) drop is the whole latch swing; rejected on
   headroom.
3. **Restate R3 on Vce.** Operator ruled against.
4. **`npn13G2V`.** DR-003 fallback, speed cost.

Scratch sweep of the series R (single-corner probes, hbt_bcs/1.32 V at 125 C and -40 C, and
two speed corners; not recorded evidence): latch R of 8 to 12 ohm left qn at 1.35 to 1.36 V
(still over); 14 ohm gave 1.30 V, 16 ohm 1.282 V, 20 ohm 1.244 V, and 25 ohm cost about 12 %
of latch swing; clock-buffer 5 ohm gave 1.303 V. A decoupling cap on `vl` made no useful
difference, so none is added.

## Decision

Option 1: `latch_cml` gets `Rsl` = 16 ohm from `vdd` to a new node `vl`, with `RLp/RLn`
(100 ohm) returned to `vl`. `clk_buf_quad` gets a 5 ohm series resistor (`Rsi2`, `Rsq2`)
in each stage-2 load return (loads 225 ohm). The stage-1 loads are unchanged. R3 is
unchanged. The resistors are ideal in simulation, like the other passives (sim/README.md).

Evidence: [`sim/rx/records/20261123-202156-f5860fa-vce/`](../../sim/rx/records/20261123-202156-f5860fa-vce/record.md)
with the before/after comparison in `comparison.md` there. Baseline for the comparison:
`sim/rx/records/20261123-102613-14d2158/`. All simulated, not measured.

- Worst collector-to-ground over the 27-corner latch/clock run is now 1.3180 V
  (clock-buffer stage 1, `qq1b`, hbt_bcs/1.320 V/-40 C); the latch worst is 1.3007 V and the
  clock-buffer stage-2 worst 1.3059 V. Every node is at or under 1.32 V. The stage-1
  clock nodes were not changed and now have the least margin (2 mV); they are the next
  place to look if the buffer is touched again.
- Reverse Vbe: the worst reverse-Vbe maximum is negative (-0.26 V, latch `qh1`), i.e. no
  device is reverse-biased at all in the run, against the 1.0 V limit.
  CTLE operating-point and driven-transient records show the same maxima as the baseline
  (1.3145 V worst transient collector node, 1.3089 V worst Vce), unchanged.

## Consequences

- Latch speed holds at the floor level: floor-level (0.10 V) regeneration is 2.2 to 25.2 ps at
  every corner against the 100 ps limit (baseline 1.5 to 17.5 ps). The 100 ps limit is not
  evaluated at the 8 of 27 corners where the 0.25 V decision level is not reached (see the
  swing cost below); "all 27 pass" is therefore a floor-level statement, not a decision-level one.
- Latch swing falls about 10 %. Corners reaching the 0.25 V decision level go from 21 of 27
  to 19 of 27. The baseline's six non-reaching corners (1.08 V, plus wcs/1.080 V) are still
  non-reaching, and two more now miss on swing, not speed: hbt_bcs/1.080 V/27 C (92.5 ps
  before) and hbt_wcs/1.200 V/-40 C (93.9 ps before). Several 1.08 V and 1.20 V corners
  that did reach it are slower (up to 94 ps). This is a real cost of the fix, reported
  rather than traded away: the 0.25 V level is the CMOS converter's need (#253/#251), so
  the converter and latch swing should be re-checked together there. If that needs more
  swing, the lever is a smaller `Rsl` with a smaller margin to 1.32 V, not a change to R3.
  The only figure for it (14 ohm: 1.30 V) is a scratch probe at hbt_bcs/1.32 V/125 C, which
  is not the governing latch corner: that is hbt_wcs/1.320 V/-40 C, where 16 ohm measures
  1.3007 V (18.8 mV above the 125 C corner's 1.2819 V). 14 ohm has not been run at the
  governing corner, so the lever's margin there is unquantified (extrapolating the scratch
  2 ohm sensitivity of about 18 mV gives roughly 1.32 V, i.e. almost no margin; inferred,
  not measured).
- Clock-buffer differential peak-to-peak swing falls by less than 1.6 % on either pair
  across the grid. Pair A has the largest loss at hbt_bcs/1.320 V/125 C, from 1.65465 V
  to 1.62863 V (26.02 mV, 1.57 %).
- Pair B's largest duty change is 0.0584 percentage points, from 48.759 % to 48.817 % at
  hbt_bcs/1.320 V/27 C. It falls below R20's proposed 49 % floor at 22 of 27 corners
  with either buffer. For pair A the saved falling edge precedes the rising edge in all
  27 corners of both runs. Using the measured period minus this preceding low time
  gives an estimated high duty near 50 %, with a maximum change of 0.0033 percentage
  points assuming repeatable cycles. A direct same-cycle high time for A remains unmeasured.
  Both reports also contain quadrature and slew intervals.
- The latch and clock-buffer layout cells (`layout/analog/rx/`) do not yet carry the new
  resistors, so layout, DRC and LVS for those two cells must be redone from the revised
  netlists; not done here.

## Declared limits of this evidence

These travel with the claim "every node is at or under 1.32 V" (sizing evidence, not a spec
result; the spec is PROPOSED):

- **The fix is now a resistor-value dependence.** Offset is I x `Rsl`, and `vl` sits at
  vdd - I x `Rsl`; the scratch sweep above (hbt_bcs/1.32 V, 125 C and -40 C, not the governing
  hbt_wcs/1.320 V/-40 C corner) shows 8 to 12 ohm is over the limit, so `Rsl` must stay
  above 12 ohm, and the real floor at the governing corner is higher than the 14 ohm
  scratch point and not yet determined. All three new resistors are ideal `res` by
  modelling choice, as every resistor in `design/rx` is; no PDK device or geometry is named,
  and `res_*` corners are not exercised. The host ngspice cannot load `r3_cmc`, but the
  batch fleet can (the TX benches load it there), so a `res_*` resistor-corner run is
  available as the next step and has not been done. To first order a common sheet-rho shift cancels
  only if `Rsl` and the tail resistor are drawn in the same flavour and ratio-matched; that
  is a constraint on the layout, not yet checked. Relative mismatch of 10 % moves the offset
  by roughly 7 to 9 mV, which is a large fraction of the 19 mV latch margin; mismatch is not
  simulated. The layout/device choice (flavour, width, length) is open and must be made
  against a resistor-corner run before this closes the ceiling.
- **The 2 mV stage-1 margin depends on the clock drive.** The limiting collector
  (`qq1b`, 1.3180 V at hbt_bcs/1.320 V/-40 C) couples to the input clock through
  the transistor's base-collector capacitance. In `sim/rx/latch_regen.sp` the four ideal, zero-impedance
  5 GHz voltage sources swing ±150 mV per phase about 0.8333 × VDD, at 50 % duty and
  exact quadrature. Input slew sets the displacement current. The run covers this
  drive and ideal resistors. The margin with the source impedance, swing, common mode
  and edge rates of a loaded clock provider remains unverified. Recheck stage 1 with
  that source model when one is available (see [clock requirement](../clock-requirement.md)).
- **Latch bench input common mode.** `sim/rx/latch_regen.sp` drives the latch at 0.8167 vdd
  (about 0.98 V at 1.2 V). The CTLE record in this PR reports the CTLE output common mode
  at 0.7380 to 1.0447 V across the grid. The largest difference at a matched corner is
  0.3400 V at hbt_bcs/1.320 V/125 C, where the bench drives 1.0780 V and the CTLE
  delivers 0.7380 V at code 7. Latch swing and regeneration need a run at the CTLE
  common mode before these results can be applied to the connected stages.
- **The stage-2 numbers come from the unloaded clock pair.** In `sim/rx/latch_regen.sp`
  only `b0`/`b180` drive a latch; `b90`/`b270` carry the 20 fF placeholder alone. The
  stage-2 collectors that exceeded 1.32 V (`qq2a`/`qq2b`, 1.3239/1.3236 V baseline) are
  that unloaded pair; the latch-loaded pair measured 1.2131 V (`qi2a`) and 1.1293 V
  (`qi2b`) in the same baseline run, 107 and 191 mV under the ceiling. `rx_top` gives
  every phase two latch clock switches (`design/rx/netlists/rx_top.spice:25-32`), so the
  assembled stage-2 load is heavier than the bench's loaded pair. Whether `Rsi2`/`Rsq2`
  are needed in `rx_top` is therefore unverified here; they are retained as the
  bench-conservative choice. The mechanism (latch clock-switch base loading of the 225 ohm
  stage-2 load) is inferred, not measured. A `clk_buf_quad` bench with all four phases
  loaded would settle it and has not been run.
- Corners where the decision level is not reached (8 of 27) have no 100 ps verdict.
