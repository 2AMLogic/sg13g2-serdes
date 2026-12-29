# TX R4 swing-shortfall verdict (issue #286)

**Sizing evidence, not a spec result and not a measurement.** Simulated, FFE off, fixed external 100 ohm
differential load behind the R18 pad stand-in (4 ohm + 70.66 fF extracted pad C + PDK ESD diodes).
The proposed R3 and R4 rows remain ungraded. The [December 28 erratum](#erratum-2026-12-28)
gives the comparison on the current series-return circuit. The following sections document the earlier runs.

Circuit revision: `main` at `5c4eac5` (driver back-termination RT1/RT2 = 50 ohm typical, load return as on
main). PR #270's revised load return is **not** simulated here, so nothing below is a conclusion about it.
The #270 numbers in the issue (194.1 mVppd FFE-off worst) were taken from the issue text and not re-derived.

Records (all raw reports under `batch/`, request and deck hashes in each `record.md`):

| record | set |
|---|---|
| `20261126-093716-5c4eac5-r4sweep-wcs` | 11 candidates, WCS x 3 V x 3 T (single-variable and first combinations) |
| `20261126-094722-5c4eac5-r4sweep-wcs-stage3` | control + RT 3x/4x/6x at +80 mV bias, WCS |
| `20261126-095030-5c4eac5-r4sweep-typ`, `...-bcs` | same four candidates, TYP and BCS |

## Swing quantity

`v(padp) - v(padn)`, settled high minus settled low, at the 100 ohm load. Static sample 1.35 ns / 2.55 ns
(end of 12-bit runs); PRBS cross-check = levels 10 ps before the end of the longest one run (4 bits) and
zero run (6 bits) of the PRBS-7 slice. The two agree to within 1.2 mV in every row, so with FFE off the
static figure is the same quantity the R4 PRBS-7 method would read as a settled level; it is a VOD-style
quantity only in FFE-off mode. The all-slices-on level (de-emphasised, 132.0 mVppd worst on main) is a
de-emphasis measurement and is not compared with R4's VOD.
Control reproduction: WCS/1.08 V/-40 C FFE off, 207.1 mVppd recorded on main; the instrumented control
gives 208.3 (+1.2 mV). The instrumented deck routes the main-tail base through a bench buffer and adds a
0 V sense source, so a 1 mV shift is expected; not otherwise isolated. TYP/1.20 V/27 C: 416.9 recorded,
419.8 here. The FFE-on control rows were not re-run (out of scope; recovered from the raw reports only).

## What the sweep establishes (WCS, 1.08 V, -40 C, FFE off, static mVppd)

| change | main tail mA | tail Vce min mV | swing |
|---|---:|---:|---:|
| control | 4.63 | 107.6 | 208.3 |
| tail bias -40 mV | 2.82 | 132.8 | 127.7 |
| tail bias +40 / +80 / +120 mV | 5.59 / 6.26 / 6.88 | 97.7 / 90.2 / 85.8 | 249.3 / 271.1 / 273.8 |
| RT x1.25 / x1.5 / x2.0 (bias unchanged) | 4.63 | ~107 | 233.3 / 253.8 / 285.0 |
| +80 mV bias, RT x2 / x3 / x4 / x6 | 6.25 / 6.24 / 6.23 / 5.67 | 89 / 89 / 88.5 / 87 | 370.3 / 421.7 / 452.8 / 421.2 |

- Bias alone is **not** enough and shows diminishing return: current +48 % (4.63 -> 6.88 mA) buys only +31 %
  swing, and from +80 to +120 mV bias the swing moves 2.7 mV while the tail Vce falls 90 -> 86 mV. This is
  consistent with a tail-headroom limit on the current axis, but the tail Vce is already 108 mV in the
  control, so the sweep does not isolate headroom from the tail's own large-signal limit.
- Back-termination alone is also not enough: RT x2 reaches 285.0 mVppd, still under the 300 fallback.
- The shortfall at this corner is mostly mA x ohm: 4.63 mA into the 50 ohm differential equivalent is about
  231 mV before pad losses. Both levers together reach 421.7 mVppd at WCS (RT x3, +80 mV).
- RT x4 raises the WCS/-40 C level to 452.8 but the worst tested corner moves to WCS/1.08 V/125 C (346.0 mVppd),
  and RT x6 collapses (421 at the cold corner, 187.5 at 125 C) with the driver pair's minimum Vce down to
  0.10 V, plus two corners (1.20 V/27 C, 1.32 V/27 C) that ngspice aborts with `timestep_too_small` for every
  process. RT x6 is outside the usable range and the aborts are kept, not reported as results.

## Best supported operating point (tested range only)

Main-tail bias +80 mV and RT1 = RT2 = 3 x the main value (about 150 ohm typical), FFE off, "c_p80_r300":

| process | worst static mVppd over 9 corners (corner) | margin to 500 | margin to 300 |
|---|---:|---:|---:|
| WCS | 421.7 (1.08 V, -40 C) | -78.3 | +121.7 |
| TYP | 486.2 (1.08 V, 125 C); 487.7 at 1.08 V, -40 C | -13.8 | +186.2 |
| BCS | 539.0 (1.08 V, 125 C) | +39.0 | +239.0 |

(Values from the R3 table's "min static" column of each record.) It clears the 300 mVppd fallback at every
tested sizing corner and the 500 mVppd target everywhere except WCS and TYP at 1.08 V. R7 20-80 % rise and fall,
as measured by the existing fixed-threshold cards, stay at 3 to 5 ps in this set (no bandwidth penalty is seen
at this load; the thresholds are not a conforming 20-80 % at low swing, see `sim/tx/README.md`).

## R3 at the best supported point

- driver_ffe cards (collector <= 1.32 V, Vce <= 1.4 V, reverse Vbe <= 1.0 V): smallest margin 0.345 V (WCS),
  0.351 V (TYP), 0.352 V (BCS), all `vc_max_drv_out_n` at 1.32 V / -40 C. The control's driver margin was
  0.025 V, so the larger load and the extra bias reduce the driver stress here.
- predriver / bias cards **fail**, as they already do on main: control worst -8 mV (`vc_max_pre_post_outn`,
  1.32 V). In the best supported point the worst moves to -7 mV (WCS), -16 mV (TYP) and **-76 mV (BCS,
  1.32 V, -40 C, `vc_max_pre_post_outn`)**. The nodes are the driver's own base nodes (rp/rn, pp/pn). A plausible
  cause, not verified here, is feed-through from the larger driver collector swing; the sweep does not
  establish it. In the control and in this point, the three 1.32 V corners of each process fail R3 on those cards.

## Verdict

- The headroom hypothesis is **partly supported and not sufficient**: more tail current has diminishing
  return as tail Vce falls toward 86 mV, and the shortfall is not removed by bias alone; at least one other
  factor, the load seen by the tail current, is equally large. It is not refuted as a contributor.
- **500 mVppd at 1.08 V is not shown reachable at every sizing corner within the tested range**: the best point misses
  it by 78 mV at WCS and 14 mV at TYP, and the one candidate exceeding it at WCS/-40 C (RT x4) falls to 346 mVppd at
  WCS/125 C. 500 mVppd is not shown unreachable either: the tested designs are two single knobs and a few
  combinations, not an optimisation, and the PVT-full R4 coverage was not run (this is the HBT sizing grid,
  3 x 3 per process pairing at three pairings, not R4's PVT-full).
- **Conflict with R3**: the swing gains in this range come with predriver-node R3 overshoot that is already
  open on main and gets worse at BCS (-8 -> -76 mV). That bound is recorded on #249, which owns the R3
  collector-overshoot decision; no spec row is relaxed here. The R4 question stays open pending that decision and
  a PVT-full run of any chosen point. An operator decision is needed on whether to size the driver to the 300 mVppd
  fallback with R3 deferred, or to pursue a termination/bias change together with a predriver R3 fix.
- Not done / out of scope: FFE-on behaviour of the candidates, the revised #270 load return, the mux and clock
  margin, PVT-full coverage, and any production circuit or layout change.

## Erratum 2026-11-26

**The original operating-point recommendation and its R3 bounds are withdrawn.** R3 and R4 are proposed in the [target specification](../../../../spec/target-spec.md). The four fleet records above used a ground-referenced buffer that supplied XQTM's base current. They describe a different bias load, including at zero offset. In those records the reverse-Vbe card used `vbn` in place of XQTM's base and the REM current is emitter current. At +80 mV the card overstates reverse Vbe by 80 mV. At −40 mV it understates it by 40 mV. Across the 27 control corners the largest static-swing shift was 12.196 mVppd at WCS, 1.32 V, 125 °C (519.647 in the original uninstrumented control and 531.843 with the buffer). [Correcting PR #288](https://github.com/2AMLogic/sg13g2-serdes/pull/288)

Recomputing the **original buffered runs** from their per-corner measurements and counting repeat WCS runs once gives 183 completed candidate/corner pairs out of 189. Six RT ×6 transients errored. These figures correct the historical comparison:

- At WCS, 1.08 V, −40 °C, the highest of the 13 static swings is **452.825 mVppd** at +80 mV, RT ×4. All 13 fall below 500. At +80 mV, RT ×3, six of 27 static swings fall below 500: all three WCS temperatures at 1.08 V, WCS at 1.20 V / 125 °C (493.961), and TYP at 1.08 V / −40 °C and 125 °C.
- The maximum absolute difference between static and PRBS-run swing in the 1.08 V / −40 °C rows is 1.116 mV. Across the completed grid 25 of 183 differences exceed 1.2 mV. The largest is 5.111 mV at +80 mV, RT ×3, BCS, 1.32 V, −40 °C (903.516 static and 898.405 PRBS-run mVppd).
- Across the 27 RT ×3, +80 mV corners the fixed-threshold rise times span 2.259–114.306 ps and fall times span 2.251–113.751 ps. Both maxima occur at that same BCS corner. These cards time crossings of fixed ±60 mV levels. The bandwidth conclusion is withdrawn.

The corrected bench (`d13baf3`) inserts a floating series offset in the bias connection, probes XQTM's physical base, and measures collector and emitter currents separately. Two single-corner simulations with the updated probes give **207.063 mVppd** at zero offset and **408.519 mVppd** at +80 mV, RT ×3, both at WCS, 1.08 V, −40 °C. The first matches the uninstrumented control. The second is 91.481 mV below 500 and 108.519 mV above 300 at this corner. [Requests and raw reports](../20261126-101904-d13baf3-r4sweep-control-check/record.md)

The corrected 13 WCS, four TYP and four BCS requests all stopped before fleet submission because the worker lacked the `batch-runner-submit` profile. All 189 corrected fleet points remain missing. Selection of the best supported design, its worst swing and R3 margins, and the headroom conclusion on the corrected grid remain open for #249. [WCS attempt](../20261126-101847-d13baf3-r4sweep-wcs-series/record.md) · [TYP attempt](../20261126-101851-d13baf3-r4sweep-typ-series/record.md) · [BCS attempt](../20261126-101854-d13baf3-r4sweep-bcs-series/record.md) · [Operator decision](https://github.com/2AMLogic/sg13g2-serdes/issues/249)

## Erratum 2026-12-28

The current grid uses the PR #270 series load return on merged `main` (regenerated decks at
`1a04151d`). The 21 requests use the floating bias offset and physical terminal probes. They retain the
fixed external 100 Ω load behind the R18 pad model, with FFE off.

### Fleet coverage

The [WCS](../20261228-033952-1a04151d-r4sweep-wcs-current/record.md),
[TYP](../20261228-033952-1a04151d-r4sweep-typ-current/record.md) and
[BCS](../20261228-033952-1a04151d-r4sweep-bcs-current/record.md) records list 15 fleet job IDs. Two WCS
reports give **18 of 189** fleet candidate/corner results. Both completion receipts match their
manifest job IDs, submitted request digests and deck hashes. The report input hashes also match.
At 1.08 V and −40 °C, +80 mV bias alone gives **237.811 mVppd**, and RT ×1.5 alone gives
**236.536 mVppd**. Of the 171 outstanding results, 117 have recorded job IDs and 54 belong to
six WCS requests with no recorded ID. Check the 13 outstanding IDs and collect their available
reports before submitting missing work. This worker could run the decks locally and lacked
the fleet provisioning script and `batch-runner-submit` profile needed to collect jobs.

### Local cross-check on the same decks

Local ngspice 47 with klt 0.10.0 attempted all 189 points on the pinned SG13G2 v0.3.0
PDK. The reports contain 172 passing corners, three with failed limits and 14 solver errors.
The static pad swings agree at all 18 overlapping fleet corners at the reports' precision.
Raw reports and the individual solver errors are in the
[local WCS](../20261228-041658-1a04151d-r4sweep-wcs-local/record.md),
[local TYP](../20261228-041658-1a04151d-r4sweep-typ-local/record.md) and
[local BCS](../20261228-041658-1a04151d-r4sweep-bcs-local/record.md) records.

The bias, predriver and driver hashes match the
[#270 sizing baseline](../20261123-211956-ee22e3c-vce/record.md). The local instrumented control
reproduces the two FFE-off static sample pairs at reported precision. The all-slices-on values
come from the same baseline and describe de-emphasis.

| Corner | Baseline FFE off (mVppd) | Local instrumented FFE off (mVppd) | Baseline all slices on (mVppd) |
|---|---:|---:|---:|
| WCS, 1.08 V, −40 °C | 194.138 | 194.138 | 123.788 |
| TYP, 1.20 V, 27 °C | 402.155 | 402.155 | 257.268 |

At WCS, 1.08 V and −40 °C, +80 mV bias raises collector current from 4.299 to 5.382 mA
and reduces minimum tail Vce from 96.265 to 82.069 mV. Raising bias to +120 mV
increases current to 5.673 mA, while swing falls from 237.811 to 233.889 mVppd.
RT ×1.5 alone delivers 236.536 mVppd with 4.298 mA and 95.725 mV minimum tail Vce.
These comparisons show diminishing swing return from additional tail bias and
a separate contribution from back-termination. They leave the cause of the
bias-axis limit open.

All 13 local candidates fall below 500 mVppd at WCS, 1.08 V and −40 °C. The largest
static value there is **410.640 mVppd** (+80 mV, RT ×6). At WCS, 1.08 V and 125 °C
that candidate falls to 145.633 mVppd. Among the four candidates run across all
three process pairings, +80 mV with RT ×3 gives the highest minimum at 1.08 V
across the nine process/temperature pairs. Its worst measured static and PRBS-run
swings are **370.019 and 369.610 mVppd** at WCS, −40 °C. The static margin to the
500 mVppd target is −129.981 mV and the margin to the 300 mVppd fallback is +70.019 mV.
Across its 25 completed corners at all supplies, the smallest driver R3 margin is
344.498 mV (`vc_max_drv_out_n`) and the smallest predriver/bias margin is
9.190 mV (`vc_max_pre_main_outn`), both at WCS, 1.32 V and −40 °C.
Two 1.32 V, 125 °C solver errors, at WCS and BCS, leave its full-grid R3 margin unknown.
RT ×4 has a 23.960 mV predriver collector excess at BCS, 1.32 V and −40 °C.
Across the 175 local corners with both swing measurements, the largest static versus
PRBS-run difference is 19.622 mVppd (+80 mV, RT ×6, BCS, 1.32 V and −40 °C).

The local comparison narrows the sizing options. Fleet collection and the errored
corners still limit the operating-point and stress conclusions for [#286](https://github.com/2AMLogic/sg13g2-serdes/issues/286)
and [#249](https://github.com/2AMLogic/sg13g2-serdes/issues/249). The proposed R3 and
R4 rows remain ungraded.

To reproduce a local report from the inputs at `1a04151d`, source `scripts/env.sh`
after `scripts/setup-env.sh` and run the request with the pinned klt. For example:

```sh
klt sim sim/tx/r4sweep_ctl_wcs.request.json --backend local-parallel \
  --max-workers 4 --format json --report-out /tmp/r4sweep_ctl_wcs.report.json.gz
```

## Fleet collection 2026-12-28 (second erratum)

All 189 corrected fleet candidate/corner pairs are now collected and assessed in the dated
[assessment](../20261228-r4sweep-fleet-assessment/assessment.md), rendered by
`sim/tx/make_assessment_r4sweep.py` from the raw reports. This supersedes the "18 of 189"
coverage statement above; the local cross-check there stands and the fleet reproduces it
exactly (identical status in all 189 pairs, 0.000 mVppd difference at the reports' precision).

The 13 outstanding job IDs recorded in the three `-current` manifests were never launched:
each had a `job.json` but no `status.json`, no instance booted, and `--attach` reported
"never started". Two more staged jobs from this collection failed to launch on a transient
loss of the fleet profile's credentials. All 15 are superseded one for one by the
re-submissions, which reuse the two completed first-batch reports:

| record | candidates | pass / fail / error |
|---|---|---:|
| [`20261228-051423-5181f54c-r4sweep-wcs-fleet`](../20261228-051423-5181f54c-r4sweep-wcs-fleet/record.md) | ctl, dvb_m40, dvb_p40, dvb_p120, rtk_125, rtk_200, c_p80_r200, c_p120_r300, c_p80_r400 | 75 / 0 / 6 |
| [`20261228-053216-5181f54c-r4sweep-wcs-fleet2`](../20261228-053216-5181f54c-r4sweep-wcs-fleet2/record.md) | c_p80_r300, c_p80_r600 | 16 / 0 / 2 |
| [`20261228-053451-5181f54c-r4sweep-typ-fleet`](../20261228-053451-5181f54c-r4sweep-typ-fleet/record.md) | ctl, c_p80_r300, c_p80_r400, c_p80_r600 | 34 / 1 / 1 |
| [`20261228-053929-5181f54c-r4sweep-bcs-fleet`](../20261228-053929-5181f54c-r4sweep-bcs-fleet/record.md) | c_p80_r400, c_p80_r600 | 14 / 2 / 2 |
| [`20261228-054235-5181f54c-r4sweep-bcs-fleet2`](../20261228-054235-5181f54c-r4sweep-bcs-fleet2/record.md) | ctl | 7 / 0 / 2 |
| [`20261228-054541-5181f54c-r4sweep-bcs-fleet3`](../20261228-054541-5181f54c-r4sweep-bcs-fleet3/record.md) | c_p80_r300 | 8 / 0 / 1 |

Over the 21 requests: **172 pass, 3 fail, 14 error**. The 14 errors are `timestep_too_small`
at the initial transient operating point (no measurement), the same corners as the local run.
The 3 fails are `vc_max_pre_post_outp/n` over 1.32 V at 1.32 V, −40 °C: `c_p80_r400` at BCS
(−23.960 mV), `c_p80_r600` at BCS (−17.240 mV) and TYP (−3.110 mV). They are real R3
violations on the predriver post-cursor nodes and are kept.

On the fleet grid, FFE off, static at 1.08 V:

- The as-designed control reproduces the #270 sizing baseline: 194.138 mVppd at WCS, 1.08 V,
  −40 °C and 402.155 mVppd at TYP, 1.20 V, 27 °C (delta 0.000). The all-slices-on levels there
  are 123.788 and 257.268 mVppd: de-emphasis, not VOD.
- Every one of the 13 WCS candidates has its smallest 1.08 V swing below 500 mVppd. The best
  supported operating point remains **+80 mV bias with RT ×3** (`c_p80_r300`): worst static
  **370.019 mVppd** and worst settled PRBS-run **369.610 mVppd**, both at WCS, 1.08 V, −40 °C;
  margins **−129.981 mV** to the 500 mVppd target and **+70.019 mV** to the 300 mVppd fallback.
  It clears 300 mVppd at all nine 1.08 V process/temperature pairs and misses 500 at five.
- Tail headroom: on the bias axis the main-tail current rises from 4.299 to 5.382 to 5.673 mA
  (+0, +80, +120 mV) while its minimum Vce falls from 96.265 to 82.069 to 81.628 mV, and the
  swing stops rising after +80 mV (237.811 to 233.889 mVppd): a binding limit on that axis.
  On the back-termination axis the tail current and Vce are untouched (4.298 mA, 95.725 mV at
  RT ×1.5) while the swing rises to 236.536 mVppd: headroom is not the only limit at this
  corner. Neither knob alone reaches 300 mVppd.
- `c_p80_r300` has no failed corner. Over its 25 completed corners the smallest driver margin is
  344.498 mV (`vc_max_drv_out_n`) and the smallest predriver/bias margin is 9.190 mV
  (`vc_max_pre_main_outn`), both at WCS, 1.32 V, −40 °C. Its two hot 1.32 V / 125 °C corners
  (WCS, BCS) still error and are unmeasured; the assessment records why that does not move its
  extrema and what would resolve them.
- Raising RT lowers the driver collector extrema and the main pair's Vce at 1.32 V: the pair's
  minimum Vce falls from 0.394 V (control) to 0.068 V (RT ×3), 0.053 V (RT ×4) and 0.033 V (RT ×6).
  No R3 card bounds Vce below 1.4 V; this is a headroom observation for the sizing decision.

The swing/stress conflict (RT ×4 and RT ×6 overshoot the predriver collector limit at 1.32 V,
−40 °C; the control already sits 8.7 mV under it) is reported on #249 for disposition. The
tested grid is the TX HBT sizing grid, not R4's PVT-full grid; the proposed R3 and R4 rows remain
ungraded.
