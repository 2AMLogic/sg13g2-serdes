# RX collector ceiling at CTLE common mode and settled R20 clocks

All values are schematic simulations. The same 27 HBT/CAP/DIO process, supply and temperature combinations were used for each design. The original design is the rail-return latch and buffer at `a2eac05`. The revised latch uses a 95 Ω shared return and 180 Ω loads. The clock buffer uses a 5 Ω shared return at each stage in each chain. [Design decision](../../../../spec/decisions/DR-018-rx-collector-ceiling-at-plus-10pct-supply.md)

## Collector stress and latch regeneration

The original latch reached 1.41862 V at the hot, high-supply best-process corner. With 16 Ω and 100 Ω loads, the latch reached 1.36655 V with both clock stages on 5 Ω returns. That candidate also missed the 0.10 V floor on both edges at the cold, low-supply weak-process corner (positive peak 0.09774 V). Both constraints informed the final sizing. The 40 Ω latch tail resistors are common to all three runs.

| Maximum over 27 corners | Original (V) | Revised (V) | Revised governing corner |
|---|---:|---:|---|
| Latch collector | 1.41862 | 1.31076 | hbt_bcs/1.320V/125C (`latch_xl_qs1_vc_max`) |
| Clock stage 1 collector | 1.31828 | 1.30223 | hbt_wcs/1.320V/-40C (`clk_xclk_qq1b_vc_max`) |
| Clock stage 2 collector | 1.32402 | 1.30691 | hbt_bcs/1.320V/-40C (`clk_xclk_qq2a_vc_max`) |
| Latch or clock Vce | 1.30631 | 1.21923 | hbt_bcs/1.320V/125C (`latch_xl_qs1_vce_max`) |
| Latch or clock reverse Vbe | -0.30575 | -0.28420 | hbt_bcs/1.320V/125C (`latch_xl_qh1_vbe_rev_max`) |

The CTLE operating-point, AC and driven-transient benches and the pad AC bench each passed 27/27. The driven CTLE maxima were 1.31451 V collector to ground, 1.30890 V Vce and −0.33354 V reverse Vbe. The maximum DC collector voltage was 1.04471 V.

For the latch comparison, an unloaded code-7 CTLE supplies the input common mode. The complementary data pulses (±10 mV per leg, 40 mV differential peak-to-peak), 5 GHz clock, one clock-loaded latch and 20 fF per clock output are identical in both runs. The transient maximum step is 0.1 ps. In the table, output common mode is the mean of (qp + qn)/2 from 2–3 ns. Swing is differential peak-to-peak over the same window. Times are rising/falling from the hold edge. NR marks a missing threshold crossing.

| Corner | Input CM (V) | Output CM (V), old → new | Swing (Vpp), old → new | 0.10 V (ps), old → new | 0.25 V (ps), old → new |
|---|---:|---:|---:|---|---|
| hbt_typ/1.080V/-40C | 1.0380 | 1.0223 → 0.9117 | 0.2711 → 0.2912 | 20.5/19.7 → 16.6/16.1 | NR/NR → NR/NR |
| hbt_typ/1.080V/27C | 0.9614 | 1.0183 → 0.9080 | 0.3352 → 0.3622 | 19.7/18.0 → 16.1/15.2 | NR/NR → NR/NR |
| hbt_typ/1.080V/125C | 0.8366 | 1.0103 → 0.8975 | 0.4424 → 0.4808 | 20.3/17.4 → 16.8/15.5 | NR/NR → NR/NR |
| hbt_typ/1.200V/-40C | 1.0277 | 1.1215 → 0.9962 | 0.5149 → 0.5126 | 10.1/9.3 → 9.1/8.7 | 96.8/96.5 → 97.6/97.3 |
| hbt_typ/1.200V/27C | 0.9402 | 1.1202 → 1.0019 | 0.5627 → 0.5732 | 12.4/10.9 → 10.6/10.0 | 30.4/27.4 → 32.8/30.5 |
| hbt_typ/1.200V/125C | 0.8147 | 1.1113 → 0.9883 | 0.6573 → 0.6837 | 13.9/11.7 → 11.9/11.0 | 21.8/19.3 → 22.0/20.8 |
| hbt_typ/1.320V/-40C | 0.9881 | 1.2265 → 1.1059 | 0.7851 → 0.7557 | 8.1/7.3 → 7.4/7.2 | 13.7/12.8 → 15.3/15.2 |
| hbt_typ/1.320V/27C | 0.9043 | 1.2232 → 1.1038 | 0.8024 → 0.7951 | 9.7/8.4 → 8.6/8.1 | 14.6/13.1 → 15.3/14.5 |
| hbt_typ/1.320V/125C | 0.7861 | 1.2112 → 1.0782 | 0.8734 → 0.8902 | 11.4/9.3 → 9.7/8.8 | 16.2/13.9 → 15.9/14.9 |
| hbt_bcs/1.080V/-40C | 1.0323 | 1.0136 → 0.8919 | 0.3256 → 0.3280 | 14.2/13.8 → 12.1/11.8 | NR/NR → NR/NR |
| hbt_bcs/1.080V/27C | 0.9489 | 1.0102 → 0.8931 | 0.4008 → 0.4073 | 14.1/13.1 → 12.2/11.6 | NR/NR → NR/NR |
| hbt_bcs/1.080V/125C | 0.8117 | 1.0028 → 0.8888 | 0.5258 → 0.5394 | 14.7/12.9 → 13.1/12.1 | 44.5/37.6 → 49.1/43.5 |
| hbt_bcs/1.200V/-40C | 1.0151 | 1.1103 → 0.9785 | 0.6196 → 0.5781 | 7.1/6.7 → 7.1/6.8 | 29.2/26.4 → 92.8/92.5 |
| hbt_bcs/1.200V/27C | 0.9199 | 1.1104 → 0.9906 | 0.6700 → 0.6428 | 9.2/8.3 → 8.4/8.0 | 15.9/15.0 → 19.3/18.6 |
| hbt_bcs/1.200V/125C | 0.7798 | 1.1018 → 0.9821 | 0.7746 → 0.7634 | 10.7/9.2 → 9.7/9.0 | 15.7/14.1 → 16.9/16.0 |
| hbt_bcs/1.320V/-40C | 0.9693 | 1.2133 → 1.0920 | 0.9397 → 0.8512 | 6.3/5.8 → 6.2/5.9 | 10.1/9.5 → 11.9/11.8 |
| hbt_bcs/1.320V/27C | 0.8759 | 1.2107 → 1.0938 | 0.9579 → 0.8925 | 7.6/6.8 → 7.1/6.7 | 11.0/10.1 → 12.1/11.6 |
| hbt_bcs/1.320V/125C | 0.7417 | 1.1987 → 1.0692 | 1.0054 → 0.9908 | 9.2/7.7 → 8.3/7.6 | 12.6/11.0 → 13.0/12.2 |
| hbt_wcs/1.080V/-40C | 1.0447 | 1.0297 → 0.9296 | 0.2221 → 0.2554 | 35.2/33.0 → 23.6/22.7 | NR/NR → NR/NR |
| hbt_wcs/1.080V/27C | 0.9764 | 1.0252 → 0.9219 | 0.2741 → 0.3172 | 29.4/26.3 → 21.7/20.3 | NR/NR → NR/NR |
| hbt_wcs/1.080V/125C | 0.8667 | 1.0167 → 0.9056 | 0.3628 → 0.4215 | 29.3/24.5 → 21.9/20.0 | NR/NR → NR/NR |
| hbt_wcs/1.200V/-40C | 1.0430 | 1.1304 → 1.0115 | 0.4296 → 0.4528 | 14.0/12.7 → 11.6/11.0 | NR/NR → NR/NR |
| hbt_wcs/1.200V/27C | 0.9652 | 1.1281 → 1.0115 | 0.4735 → 0.5086 | 16.5/14.2 → 13.3/12.4 | NR/NR → 96.2/95.6 |
| hbt_wcs/1.200V/125C | 0.8576 | 1.1184 → 0.9917 | 0.5556 → 0.6076 | 18.3/15.0 → 14.5/13.3 | 33.7/29.5 → 29.9/28.2 |
| hbt_wcs/1.320V/-40C | 1.0109 | 1.2368 → 1.1174 | 0.6535 → 0.6659 | 10.6/9.3 → 8.9/8.7 | 20.2/18.5 → 20.4/20.4 |
| hbt_wcs/1.320V/27C | 0.9395 | 1.2325 → 1.1098 | 0.6754 → 0.7065 | 12.5/10.5 → 10.0/9.9 | 19.8/17.6 → 18.9/18.9 |
| hbt_wcs/1.320V/125C | 0.8422 | 1.2198 → 1.0797 | 0.7452 → 0.7940 | 13.8/11.1 → 11.0/10.1 | 21.0/17.9 → 19.4/18.3 |

The transient reference spans 0.74168–1.04471 V. Its largest difference from the matched `ctle_op` DC reading was 3.655 mV at hbt_bcs/1.320V/125C. A separate replay drove the revised latch at each of the 27 recorded DC voltages (0.73803–1.04471 V). All 54 floor crossings occurred within 100 ps, 18/27 corners reached the decision level on both edges within 100 ps, and the highest clock or latch collector was 1.30691 V at hbt_bcs/1.320V/-40C.

## Comparison with the November baseline

Issue #266 names the [November latch report](../20261123-102613-14d2158/latch_regen.report.json)
as its historical baseline. That run used the rail-return circuit with the data
common mode fixed at `0.8167 × VDD` and no explicit transient maximum step.
December uses the common mode of a quiescent code-7 CTLE and a 0.1 ps maximum
step in both sizing runs. The two data pulses and the hold-edge crossing
measurements stayed the same. The December original-to-revised table above uses
matched stimuli to isolate the sizing change.

Joining the November report to the revised December report by `corner_id`, all
27 corners still reached the 0.10 V floor on both edges within 100 ps. Both floor
crossings took longer at every corner in the historical comparison. At 0.25 V,
the count fell from 21/27 to 18/27. The three corners that lost both crossings
(hbt_typ/1.080V/125C, hbt_bcs/1.080V/27C and hbt_wcs/1.200V/-40C) also missed
on the original circuit with the December stimulus. The largest slowdown among
corners retaining both crossings was hbt_bcs/1.200V/-40C. Its rise/fall took
22.02/18.38 ps in November, 29.16/26.42 ps on the matched December original,
and 92.84/92.54 ps on the revised circuit. The matched December comparison
went from 17/27 to 18/27 when hbt_wcs/1.200V/27C regained both crossings.

Times are rise/fall from the hold edge. NR marks a missing threshold crossing.

| Corner | 0.10 V (ps), November → revised December | 0.25 V (ps), November → revised December |
|---|---|---|
| hbt_typ/1.080V/-40C | 10.59/10.22 → 16.57/16.08 | NR/NR → NR/NR |
| hbt_typ/1.080V/27C | 8.59/8.02 → 16.13/15.23 | NR/NR → NR/NR |
| hbt_typ/1.080V/125C | 8.15/7.31 → 16.83/15.50 | 71.40/66.17 → NR/NR |
| hbt_typ/1.200V/-40C | 4.99/4.66 → 9.07/8.70 | 85.78/84.50 → 97.58/97.32 |
| hbt_typ/1.200V/27C | 4.67/4.21 → 10.65/10.01 | 19.26/18.50 → 32.79/30.55 |
| hbt_typ/1.200V/125C | 4.86/4.36 → 11.88/10.96 | 13.75/13.13 → 21.99/20.82 |
| hbt_typ/1.320V/-40C | 3.65/3.21 → 7.38/7.18 | 13.37/11.58 → 15.29/15.15 |
| hbt_typ/1.320V/27C | 3.57/3.15 → 8.61/8.07 | 11.40/10.42 → 15.26/14.53 |
| hbt_typ/1.320V/125C | 3.77/3.37 → 9.66/8.85 | 10.06/9.56 → 15.92/14.92 |
| hbt_bcs/1.080V/-40C | 6.86/6.62 → 12.11/11.82 | NR/NR → NR/NR |
| hbt_bcs/1.080V/27C | 5.33/4.96 → 12.23/11.64 | 92.49/92.29 → NR/NR |
| hbt_bcs/1.080V/125C | 4.63/4.14 → 13.07/12.13 | 18.29/17.52 → 49.10/43.45 |
| hbt_bcs/1.200V/-40C | 3.30/3.05 → 7.09/6.83 | 22.02/18.38 → 92.84/92.54 |
| hbt_bcs/1.200V/27C | 2.74/2.37 → 8.43/8.00 | 13.48/12.17 → 19.32/18.57 |
| hbt_bcs/1.200V/125C | 2.74/2.44 → 9.65/8.96 | 10.06/9.54 → 16.89/16.03 |
| hbt_bcs/1.320V/-40C | 1.98/1.65 → 6.15/5.95 | 8.37/7.26 → 11.94/11.77 |
| hbt_bcs/1.320V/27C | 1.82/1.55 → 7.12/6.74 | 7.72/6.99 → 12.10/11.59 |
| hbt_bcs/1.320V/125C | 2.03/1.84 → 8.28/7.59 | 7.28/6.93 → 13.01/12.19 |
| hbt_wcs/1.080V/-40C | 17.52/16.77 → 23.59/22.69 | NR/NR → NR/NR |
| hbt_wcs/1.080V/27C | 14.12/13.11 → 21.68/20.27 | NR/NR → NR/NR |
| hbt_wcs/1.080V/125C | 14.10/12.57 → 21.91/20.00 | NR/NR → NR/NR |
| hbt_wcs/1.200V/-40C | 6.93/6.42 → 11.57/11.01 | 93.91/93.70 → NR/NR |
| hbt_wcs/1.200V/27C | 6.95/6.31 → 13.32/12.43 | 67.72/50.08 → 96.18/95.64 |
| hbt_wcs/1.200V/125C | 7.62/6.76 → 14.47/13.31 | 19.79/18.62 → 29.87/28.24 |
| hbt_wcs/1.320V/-40C | 5.12/4.68 → 8.88/8.70 | 20.69/18.45 → 20.44/20.39 |
| hbt_wcs/1.320V/27C | 5.19/4.70 → 9.99/9.87 | 15.30/14.33 → 18.93/18.91 |
| hbt_wcs/1.320V/125C | 5.53/4.98 → 10.99/10.11 | 13.25/12.45 → 19.41/18.29 |

## Settled R20 clock quality

The ideal quadrature sines drive identical I/Q chains with 20 fF per phase. The transient runs to 52 ns with a 0.1 ps maximum step. At the typical corner an early fine-step probe still measured the first B rise/fall after 1 ns at 1.06134/1.15921 ns. Allowing the two chains to settle matters independently of step size. The timing cards start counting at 50.04 ns with both pairs low and take each high interval from its own third rise to the following fall. Duty is 100 × high time / measured period. For quadrature the B rise and the preceding B fall lead the A rise by one and three quarter periods respectively.

| Corner | Duty A/B (%), old → new | 90°/270° lead (ps), old → new | Swing A/B (Vpp), old → new |
|---|---|---|---|
| hbt_typ/1.080V/-40C | 50.0000/49.9995 → 50.0000/49.9995 | 50.000/150.000 → 50.000/150.000 | 0.80335/0.80335 → 0.77517/0.77517 |
| hbt_typ/1.080V/27C | 50.0000/49.9996 → 50.0000/49.9997 | 50.000/150.000 → 50.000/150.000 | 0.99698/0.99698 → 0.96061/0.96061 |
| hbt_typ/1.080V/125C | 50.0000/49.9997 → 50.0000/49.9997 | 50.000/150.000 → 50.000/150.000 | 1.19890/1.19890 → 1.17361/1.17361 |
| hbt_typ/1.200V/-40C | 50.0000/49.9996 → 50.0000/49.9996 | 50.000/150.000 → 50.000/150.000 | 1.28895/1.28895 → 1.24731/1.24731 |
| hbt_typ/1.200V/27C | 50.0000/49.9996 → 50.0000/49.9996 | 50.000/150.000 → 50.000/150.000 | 1.38543/1.38543 → 1.35880/1.35880 |
| hbt_typ/1.200V/125C | 50.0000/49.9996 → 50.0000/49.9997 | 50.000/150.000 → 50.000/150.000 | 1.37998/1.37998 → 1.36177/1.36177 |
| hbt_typ/1.320V/-40C | 50.0000/49.9995 → 50.0000/49.9995 | 50.000/150.000 → 50.000/150.000 | 1.58023/1.58023 → 1.55766/1.55766 |
| hbt_typ/1.320V/27C | 50.0000/49.9995 → 50.0000/49.9996 | 50.000/150.000 → 50.000/150.000 | 1.55717/1.55717 → 1.53911/1.53911 |
| hbt_typ/1.320V/125C | 50.0000/49.9995 → 50.0000/49.9996 | 50.000/150.000 → 50.000/150.000 | 1.52516/1.52516 → 1.51143/1.51143 |
| hbt_bcs/1.080V/-40C | 50.0000/49.9995 → 50.0000/49.9995 | 50.000/150.000 → 50.000/150.000 | 0.85737/0.85737 → 0.82659/0.82659 |
| hbt_bcs/1.080V/27C | 50.0000/49.9997 → 50.0000/49.9997 | 50.000/150.000 → 50.000/150.000 | 1.06116/1.06116 → 1.02162/1.02161 |
| hbt_bcs/1.080V/125C | 50.0000/49.9997 → 50.0000/49.9997 | 50.000/150.000 → 50.000/150.000 | 1.24799/1.24799 → 1.22265/1.22265 |
| hbt_bcs/1.200V/-40C | 50.0000/49.9996 → 50.0000/49.9996 | 50.000/150.000 → 50.000/150.000 | 1.35986/1.35986 → 1.31657/1.31657 |
| hbt_bcs/1.200V/27C | 50.0000/49.9996 → 50.0000/49.9997 | 50.000/150.000 → 50.000/150.000 | 1.43301/1.43301 → 1.40703/1.40703 |
| hbt_bcs/1.200V/125C | 50.0000/49.9997 → 50.0000/49.9997 | 50.000/150.000 → 50.000/150.000 | 1.42580/1.42580 → 1.40681/1.40681 |
| hbt_bcs/1.320V/-40C | 50.0000/49.9995 → 50.0000/49.9995 | 50.000/150.000 → 49.999/150.000 | 1.63357/1.63357 → 1.61007/1.61007 |
| hbt_bcs/1.320V/27C | 50.0000/49.9996 → 50.0000/49.9996 | 50.000/150.000 → 49.999/150.000 | 1.61043/1.61043 → 1.59116/1.59116 |
| hbt_bcs/1.320V/125C | 50.0000/49.9996 → 50.0000/49.9997 | 50.000/150.000 → 50.000/150.000 | 1.57901/1.57901 → 1.56426/1.56426 |
| hbt_wcs/1.080V/-40C | 50.0000/49.9995 → 50.0000/49.9995 | 49.999/150.000 → 50.000/150.000 | 0.74532/0.74532 → 0.72046/0.72046 |
| hbt_wcs/1.080V/27C | 50.0000/49.9996 → 50.0000/49.9996 | 50.000/150.000 → 50.000/150.000 | 0.92693/0.92693 → 0.89455/0.89455 |
| hbt_wcs/1.080V/125C | 50.0000/49.9997 → 50.0000/49.9997 | 50.000/150.000 → 50.000/150.000 | 1.14227/1.14227 → 1.11623/1.11623 |
| hbt_wcs/1.200V/-40C | 50.0000/49.9996 → 50.0000/49.9996 | 50.000/150.000 → 50.000/150.000 | 1.21528/1.21528 → 1.17583/1.17583 |
| hbt_wcs/1.200V/27C | 50.0000/49.9996 → 50.0000/49.9996 | 50.000/150.000 → 50.000/150.000 | 1.33417/1.33417 → 1.30596/1.30596 |
| hbt_wcs/1.200V/125C | 50.0000/49.9996 → 50.0000/49.9996 | 50.000/150.000 → 50.000/150.000 | 1.33240/1.33240 → 1.31517/1.31517 |
| hbt_wcs/1.320V/-40C | 50.0000/49.9995 → 50.0000/49.9995 | 50.000/150.000 → 49.999/150.000 | 1.52778/1.52778 → 1.50582/1.50582 |
| hbt_wcs/1.320V/27C | 50.0000/49.9995 → 50.0000/49.9995 | 50.000/150.000 → 50.000/150.000 | 1.50553/1.50553 → 1.48834/1.48834 |
| hbt_wcs/1.320V/125C | 50.0000/49.9995 → 50.0000/49.9995 | 50.000/150.000 → 50.000/150.000 | 1.47303/1.47303 → 1.45973/1.45973 |

## Limits disclosed after EE-key review

- **Attribution of the November comparison.** The November-to-December timing table changes two bench variables together: data common mode (fixed `0.8167 × VDD` to code-7 CTLE) and the transient step cap (default 2 ps to 0.1 ps). With baseline crossings of 1.6–5.0 ps at hbt_bcs/1.320V, that table is **unattributable** to the circuit change alone. Only the matched December original-to-revised comparison isolates the circuit.
- **Missed 0.25 V crossings are swing failures.** At nine corners, on both polarities, the latch output asymptotes below 0.25 V (peak |q| 0.128–0.241 V) and never reaches it; the 100 ps window is irrelevant to them. They are reported as `pass_partial` only because `on_unreached` is null; read them as disclosed swing failures of the decision level, eight of them at the −10 % supply rail. No corner in the grid crosses either level later than 100 ps (slowest 97.58 ps at hbt_typ/1.200V/−40C). The 17/27 → 18/27 gain at hbt_wcs/1.200V/27C is 17 mV of swing (peak |q| 0.2375 → 0.2549 V), 4.9 mV clear of the level, not a timing improvement.
- **Ideal resistors.** All loads and tails are ideal `res` primitives and the 27 corners vary HBT, CAP and DIO only. This is a design choice (no resistor geometry is selected yet), not a tool gap: the PDK `rsil` model (`r3_cmc`, OSDI) loads with `osdi_preload` and klayout-tools#3818 is closed. The 9.24 mV latch and 5.49 mV driven-CTLE margins carry no mismatch. A ganged ±14 % sheet-resistance bound on the latch and clock buffer is in the [addendum](#addendum-2026-12-07-resistor-skew-bias-state-and-sensitivity); the driven CTLE's resistors and Monte Carlo mismatch are still open.
- **Tail saturation and clock load.** At hbt_bcs/1.320V/125C both clock-steering tails are saturated, simulated in the addendum (not merely reported by the EE key). The R20 results use 20 fF per output without the assembled RX's switch-base load, simulated in the addendum as 1.048 mA.

## Reproduction

The [archive](inputs-and-reports.tar.gz) holds the exact requests, decks, included design netlists and raw klt reports. `before` and `after` use identical measurement requests and stimuli. `candidate-16` isolates the rejected latch sizing on the revised clock. `dc-replay` contains the exact-bias single-corner checks. Each report identifies its model libraries and input hashes. The [PDK pin](../../../pdk.json) and [klt pin](../../../../layout/toolchain.json) are IHP-Open-PDK v0.3.0 and klt 0.9.0. The local simulator was ngspice 47. Its temporary-file wrapper redirected anonymous files to workspace storage.

From the repository root after environment setup, replay the corrected A/B comparisons with the following commands. `klt sim` returns 3 on the original latch because nine high-supply corners exceed R3. The revised latch returns `pass_partial` with 27 passing corners and nine decision-level misses on each polarity.

```sh
source scripts/env.sh
study=$(mktemp -d)
tar -xzf sim/rx/records/20261207-rx-collector-ceiling/inputs-and-reports.tar.gz -C "$study"
for design in before after; do
  klt sim --backend local "$study/$design/sim/rx/latch_regen.request.json"
  klt sim --backend local "$study/$design/sim/bench/r20_clk_quality.request.json"
done
```

The latch drives no level converter in this bench. Its changed output common mode and the missing decision crossings require loaded converter simulation before interface sign-off. Connected pad sensitivity and jitter tolerance remain open.

## Addendum 2026-12-07: resistor skew, bias state and sensitivity

Added in response to the Judge's changes-requested verdict at `17d1e3f`. Everything here is simulated, not measured. Archive: [`addendum-20261207.tar.gz`](addendum-20261207.tar.gz) (requests, decks, netlists, `report.json` per run, generator scripts). Toolchain actually used for the 15 addendum runs: PDK v0.3.0 and ngspice 47 throughout; `client_klt_version` `0.10.1.dev984+gd37da784cce8` for all 15 addendum reports (the main study above ran under klt 0.9.0). The ganged-skew units ran on the batch fleet (`engine_host: "worker"`, `runner_klt_version` `0.10.0`, `runner_compatibility: "match"`); the remaining addendum runs ran single-corner on the host. This is **off** the `layout/toolchain.json` pin (`klayout-tools==0.9.0`); the ×1.00 control reproduces the 0.9.0 study's `1.31076 / 1.30223 / 1.30691` exactly, which is the equivalence evidence offered here. The addendum runs were not repeated under the pinned venv.

### Ganged resistor-sheet skew (±14 %)

Every ideal resistor in `latch_cml.spice` and `clk_buf_quad.spice` (`Rsl`, `RLp/RLn`, `Rts/Rth`, clock `Rs*`, `RL*`, `Rt*`) scaled together by 0.86 / 1.00 / 1.14, the `rsil` sheet skew (6.02 / 7.00 / 7.98 Ω/sq, `cornerRES.lib`). Corners: hbt_bcs and hbt_wcs × −40 / 125 °C at 1.320 V, on the batch fleet (the other addendum runs were single-corner on the host; see the toolchain note above). The ×1.00 run reproduces the recorded values exactly. All four corners pass at every scale (0.10 V and 0.25 V crossings, Vce and reverse Vbe limits included).

| Worst collector-to-ground | ×0.86 | ×1.00 | ×1.14 |
|---|---:|---:|---:|
| Latch (hbt_bcs/125 °C) | 1.31293 V (margin 7.07 mV) | 1.31076 V (9.24 mV) | 1.30837 V (11.63 mV) |
| Clock stage 1 (hbt_wcs/−40 °C) | 1.30289 V (17.11 mV) | 1.30223 V (17.77 mV) | 1.30165 V (18.35 mV) |
| Clock stage 2 (hbt_bcs/−40 °C) | 1.30607 V (13.93 mV) | 1.30691 V (13.09 mV) | 1.30779 V (12.21 mV) |

R3 holds across the ganged skew; the latch margin falls to 7.07 mV at −14 %. Not covered: driven-CTLE resistors, the other 23 corners, independent per-resistor mismatch and Monte Carlo, and PDK `rsil` geometry.

### Simulated bias state, hbt_bcs/1.320 V/125 °C, 2–3 ns

| Quantity | CTLE-driven deck (input CM 0.7417 V) | Fixed-CM replay (0.738026 V) |
|---|---:|---:|
| `Qts` Vce avg / min | 0.1049 / 0.0389 V | 0.1030 / 0.0380 V |
| `Qts` base–collector bias | +0.616 V | +0.618 V |
| `Qth` Vce avg / B–C bias | 0.4268 V / +0.301 V | 0.4286 V / +0.299 V |
| Tail emitter current | 2.404 mA | 2.400 mA |
| Current reaching collectors | 1.356 mA | 1.353 mA |
| Deficit (base current from the clock buffer) | **1.048 mA (44 %)** | 1.048 mA |

Both tails are forward-biased base–collector, i.e. saturated; the cell is not current-steered at this corner. The recorded 0.2275 V `latch_xl_qts_vce_max` cannot show this. The stress and timing results above are outcomes at this bias. The 1.048 mA is a base-current load on `b0`/`b180` that the R20 duty and quadrature results (20 fF per phase only) do not include. That the nine 0.25 V misses stem from saturated-tail charge storage is a hypothesis, not tested here.

### Mechanism split and sensitivity (CTLE-driven deck, same corner)

Collector peak against return `Rsl` and load `RL` (revised circuit is 95 Ω / 180 Ω):

| Rsl \ RL | 100 Ω | 180 Ω |
|---|---:|---:|
| 0 | 1.41862 V (original) | 1.50481 V |
| 95 Ω | 1.30255 V (0.25 V crossing 89.9 ps; 0.10 V crossing 12.65 ps) | 1.31076 V (revised) |

The 95 Ω return is the dominant lever (−116 mV at 100 Ω, −194 mV at 180 Ω); raising the load alone makes the peak worse (+86 mV), and 180 Ω is what restores speed. A static argument from `v(vl)` at its maximum (1.3072 V, about 13 mV across `Rsl`) understates the return's effect and should not be used to split the 107 mV.

Sensitivity of the 9.24 mV margin: 5 ps or 80 ps data edges change the latch peak by under 0.01 mV; 40 fF on each clock input gives 13.41 mV; 20 fF on each latch output gives 21.85 mV. The bench's unloaded outputs are the worst case, and extra capacitance only adds margin.

## Erratum 2026-12-07: matched return/load control and current attribution

Appended in response to the Judge's changes-requested verdict at `8d79a86`; the text above is unchanged. Everything here is simulated, not measured. Archive: [`erratum-20261207.tar.gz`](erratum-20261207.tar.gz) (requests, decks, netlists, `report.json` and `klt sim` log per run, and `gen-pin-current.py`). All four runs are single-corner, hbt_bcs / 1.320 V / 125 °C, `klt sim --backend local`, ngspice 47, PDK v0.3.0, `client_klt_version` `0.10.1.dev1052+g88424a459fa7`. As with the first addendum this is off the `layout/toolchain.json` pin (klt 0.9.0) and was not repeated under the pinned venv.

**1. The 1.41862 V entry is not a matched control for the return.** In the 2×2 table above, the `Rsl = 0 / RL = 100 Ω` cell (1.41862 V) comes from the `before` design, where the clock loads return directly to VDD. The `A`, `B` and revised cells all use four 5 Ω clock returns. The matched control takes archived `mechanism-2x2/A` (`Rsl` 0.001 Ω, `RL` 180 Ω) and changes only `RLp` and `RLn` to 100 Ω: `latch_xl_qs1_vc_max` = **1.41598 V** (`matched-control-RL100/`). Corrected 2×2, all cells with the revised clock buffer:

| Rsl \ RL | 100 Ω | 180 Ω |
|---|---:|---:|
| 0.001 Ω | 1.41598 V (matched control) | 1.50481 V |
| 95 Ω | 1.30255 V | 1.31076 V (revised) |

Corrected differences: the 95 Ω return changes the peak by **−113.43 mV at 100 Ω** (the table above gave −116 mV) and −194.05 mV at 180 Ω (unchanged). Raising the load from 100 to 180 Ω at the near-short return adds **+88.83 mV** (the text above gave +86 mV); at the 95 Ω return it adds +8.21 mV. The 1.41862 V value remains valid only for the original whole-circuit comparison (`before` to revised, −107.86 mV), which also changes the clock-load return.

**2. Which current the 1.048 mA is.** `ideficit_avg` is tail-emitter current minus shared load-return current, both averaged over 2–3 ns. It is not the current at the clock pins. A 0 V sense source between each clock output and its latch input, with the same 2–3 ns average, gives:

| Run | `b0` pin | `b180` pin | Sum | `ideficit_avg` |
|---|---:|---:|---:|---:|
| `pin-ctle` (one latch, CTLE-driven; the `sensitivity/base` request) | 0.631408 mA | 0.427899 mA | **1.059307 mA** | 1.04784 mA |
| `pin-fixed` (one latch, fixed 0.738026 V CM; the `bias-dc-replay/base` request) | 0.632507 mA | 0.426734 mA | **1.059241 mA** | 1.04779 mA |

The deficit and the direct pin current differ by about 11 µA (1 %). The "Deficit (base current from the clock buffer)" row in the bias table above is the deficit; the pin current is the larger number and is the one the clock buffer actually supplies.

**Fan-out.** Both runs above drive one latch. The assembled RX (`design/rx/netlists/rx_top.spice`) drives four, with each clock pair feeding two latches in opposite phases (`Xlat_d0` on `b0`/`b180`, `Xlat_d180` on `b180`/`b0`, and likewise for `b90`/`b270`). `fan4-ctle` wires four latch instances as in `rx_top`, with the CTLE-driven stimulus and the 20 fF clock capacitors retained and the level converters omitted. It gives 0.646064 mA at `b0`, 0.646789 mA at `b180`, 0.634829 mA at `b90` and 0.663297 mA at `b270`: **1.292853 mA** entering the I pair and 1.298126 mA entering the Q pair. The one-latch figures above therefore understate the I-pair loading of the assembled RX by about 0.23 mA (22 %). The R20 duty and quadrature results (20 fF per phase only) include none of this load, one-latch or four. Their re-run with the pin current as a load is open, as is the loaded-converter simulation.

**Wording superseded by this erratum.** In the limits section, "simulated in the addendum as 1.048 mA" and, in the bias discussion, "The 1.048 mA is a base-current load" describe the one-latch deficit, not the direct pin current or the assembled-RX fan-out. Read them with the table above.

## Erratum 2026-12-08: reverse Vbe maxima and binding corners per R3 limit

Appended in response to the ratification EE-key request-changes verdict at `09b7a2a` (findings F1 and F2); the text above is unchanged. Everything here is read back from the archived `reports/*.report.json` in [`inputs-and-reports.tar.gz`](inputs-and-reports.tar.gz) (the `after/` and `before/` trees); no new simulation. Simulated, not measured.

**Wrong row.** The "Latch or clock reverse Vbe" row of the 27-corner table (−0.30575 V original, −0.28420 V revised, governing corner hbt_bcs/1.320V/125C) is the value of one device, `latch_xl_qh1_vbe_rev_max`, at that one corner. It is not a maximum over the 27 corners. The same erratum applies to the "Across the latch and clock transistors … −0.28420 V" sentence in DR-018. The driven-CTLE figure of −0.33354 V has the same defect.

**Corrected maxima (largest reverse Vbe magnitude over all devices and all 27 corners):**

| Bench | Original (V) | Revised (V) | Revised device and corner | Margin to 1.0 V |
|---|---:|---:|---|---:|
| Clock buffer | −0.79656 | −0.79446 | `clk_xclk_qq2b_vbe_rev_max`, hbt_wcs/1.080V/−40C | 205.5 mV |
| Latch | −0.73232 | −0.73241 | `latch_xl_qs2_vbe_rev_max`, hbt_wcs/1.080V/−40C | 267.6 mV |
| Latch or clock (R3 limit) | −0.79656 | **−0.79446** | as clock buffer | **205.5 mV** |
| Driven CTLE (`ctle_tran`) | n/a | **−0.89227** | `ctle_lo_c0_xdl0_q1_vbe_rev_max`, hbt_wcs/1.320V/−40C | **107.7 mV** |
| CTLE operating point (`ctle_op`) | n/a | −0.89485 | `ctle_c0_xd0_q1_vbe_rev_max`, hbt_wcs/1.320V/−40C | 105.2 mV |

For reference, `latch_xl_qh1` alone reaches −0.72425 V (original) and −0.69566 V (revised) at hbt_wcs/1.080V/−40C. The R3 reverse-Vbe limit is met at every corner, but with 206 mV (latch and clock) and 108 mV (CTLE) of margin, not 716 mV and 666 mV.

**Binding corner per R3 limit (revised circuit, from the same reports).** The three limits do not bind at one corner, and the hbt_bcs/1.320V/125C corner that the summary tables are keyed to binds only the latch collector ceiling and latch Vce.

| Limit | Latch | Clock buffer | Driven CTLE |
|---|---|---|---|
| Collector to ground ≤ 1.32 V | 1.31076 V, hbt_bcs/1.320V/125C | 1.30691 V, hbt_bcs/1.320V/−40C (stage 2); 1.30223 V, hbt_wcs/1.320V/−40C (stage 1) | 1.31451 V, hbt_wcs/1.320V/−40C |
| Vce ≤ 1.4 V | 1.21923 V, hbt_bcs/1.320V/125C | 1.09498 V, hbt_wcs/1.320V/−40C | 1.30890 V, hbt_wcs/1.320V/−40C |
| Reverse Vbe ≤ 1.0 V | 0.73241 V, hbt_wcs/1.080V/−40C | 0.79446 V, hbt_wcs/1.080V/−40C | 0.89227 V, hbt_wcs/1.320V/−40C |

Reverse Vbe binds at the cold, weak-process corner (the low-supply rail for the latch and clock buffer, the high-supply rail for the CTLE). The collector ceiling and Vce bind at the high-supply rail. The corrected figures change no pass/fail result.

**Not addressed here.** Finding F4 (a bound on the 9.24 mV margin at a de-saturated latch common mode) needs a new simulation and is still open; DR-018 keeps the 95/180 Ω sizing provisional on it.

## Erratum 2026-12-08 (second): sign convention of reverse Vbe; withdraws the reverse-Vbe claims of the erratum above

Appended in response to the Judge's request-changes verdict at `3cf34478` (finding E1); the text above, including the erratum of the same date above this one, is unchanged. Everything here is read back from the archived `reports/*.report.json` in [`inputs-and-reports.tar.gz`](inputs-and-reports.tar.gz); no new simulation. Simulated, not measured.

**Convention.** `sim/rx/latch_regen.sp` defines every `*_vbe_node` as `v(emitter) - v(base)`, and `latch_regen.request.json` measures `*_vbe_rev_max` as `max v(*_vbe_node)` against `limits.max = 1.0`. Reverse base-emitter bias on an NPN is `v(b) < v(e)`, so the node is **positive** under reverse bias. The worst case is the signed grid **maximum**; a negative value is forward bias, and the most negative value is the most forward-biased instant, which is the furthest point from the limit.

**Withdrawn.** The "Wrong row" paragraph, the "Corrected maxima (largest reverse Vbe magnitude …)" table and its five rows, the "`latch_xl_qh1` alone reaches …" sentence, the "206 mV … not 716 mV and 666 mV" claim, the reverse-Vbe row of the binding-corner table and the reverse-Vbe sentence after it all selected the largest magnitude, which on an all-negative signal is the grid minimum. Each figure in them reproduces exactly as the **minimum** of its set; none is a maximum. The statement that the original "Latch or clock reverse Vbe" row "is not a maximum over the 27 corners" is withdrawn: −0.28420 V (revised) and −0.30575 V (original), at hbt_bcs/1.320V/125C on `latch_xl_qh1_vbe_rev_max`, are the maxima over all devices and all 27 corners, as are the original −0.33354 V for the driven CTLE and the DR-018 sentences citing them. The original text was right.

**Reverse Vbe, signed grid maximum (the measured quantity) and grid minimum (what the erratum above reported), from `after/` unless stated.**

| Set | n | Grid max (V) | Device and corner | Grid min (V) |
|---|---:|---:|---|---:|
| Latch and clock | 378 | **−0.284198** | `latch_xl_qh1`, hbt_bcs/1.320V/125C | −0.794462 (`clk_xclk_qq2b`, hbt_wcs/1.080V/−40C) |
| Latch | 162 | −0.284198 | `latch_xl_qh1`, hbt_bcs/1.320V/125C | −0.732405 (`latch_xl_qs2`, hbt_wcs/1.080V/−40C) |
| Clock buffer | 216 | −0.485082 | `clk_xclk_qq2a`, hbt_bcs/1.320V/125C | −0.794462 (`clk_xclk_qq2b`, hbt_wcs/1.080V/−40C) |
| Driven CTLE (`ctle_tran`) | 9504 | **−0.333535** | `ctle_hi_c0_xdh0_spa2`, hbt_wcs/1.080V/125C | −0.892270 (`ctle_lo_c0_xdl0_q1`, hbt_wcs/1.320V/−40C) |
| CTLE operating point (`ctle_op`) | 4752 | −0.472029 | `ctle_c7_xd7_snb2`, hbt_bcs/1.080V/125C | −0.894849 (`ctle_c0_xd0_q1`, hbt_wcs/1.320V/−40C) |
| Latch and clock, `before/` | 378 | −0.305750 | `latch_xl_qh1`, hbt_bcs/1.320V/125C | −0.796562 (`clk_xclk_qq2b`, hbt_wcs/1.080V/−40C) |

**Margin.** Against `limits.max = 1.0 V` on the signed quantity the margin is 1.284 V for the latch and clock and 1.334 V for the driven CTLE, not 205.5 mV and 107.7 mV. No base-emitter junction is reverse-biased anywhere on the grid: the worst case is 284 mV (latch and clock) and 334 mV (driven CTLE) forward. The 716 mV and 666 mV the 2026-12-08 erratum argued against were themselves a magnitude-only reading of the same minima and are not restored either; the signed margins above are the figures to cite.

**Binding corner per R3 limit, corrected row.** The reverse-Vbe row of the binding-corner table above is replaced by this one; the collector-to-ground and Vce rows were correct and stand.

| Limit | Latch | Clock buffer | Driven CTLE |
|---|---|---|---|
| Reverse Vbe ≤ 1.0 V (signed max) | −0.284198 V, hbt_bcs/1.320V/125C | −0.485082 V, hbt_bcs/1.320V/125C | −0.333535 V, hbt_wcs/1.080V/125C |

The latch and clock reverse-Vbe limit therefore binds at hbt_bcs/1.320V/125C, the same corner as the latch collector ceiling and latch Vce. "Reverse Vbe binds at the cold, weak-process corner" is withdrawn; hbt_wcs/−40C is where the junction is most forward-biased. The corrected figures change no pass/fail result: all 378 latch and clock device-corners carry `status=pass` in both `before/` and `after/`.

**Still open.** Findings F2/F4 of the ratification EE key (a bound on the 9.24 mV margin at a de-saturated latch common mode, and the R20 bench's 20 fF-only load) are unchanged by this erratum and remain open; DR-018 keeps the 95/180 Ω sizing provisional on them.

## Erratum 2026-12-08 (third): the "grid min" column is a minimum of per-transient maxima; withdraws the forward-bias inferences of the erratum above

Appended after the Judge's request-changes verdict at `05f56f5c` (finding 1); the text above, including both errata of the same date, is unchanged. Simulated, not measured.

**Label.** In the second erratum's table, the last column ("Grid min (V)") is the **minimum, over devices and corners, of the per-transient maxima** (`*_vbe_rev_max` is `max v(*_vbe_node)` over one transient). It is not the minimum of `v(*_vbe_node)` over time, and it does not locate an instant of peak forward bias.

**Withdrawn.** The statements in the second erratum that the grid-minimum figures are "the most forward-biased instants", that "the most negative value is the most forward-biased instant", and that "hbt_wcs/−40C is where the junction is most forward-biased". A replay of the committed `latch_regen.request.json` at `hbt_wcs/1.080V/-40C` with two added `.meas tran … min v(…_vbe_node)` cards (Judge's replay at `05f56f5c`, klt 0.9.0 / ngspice 47) gave, for clock device `qq2b`, **−0.794462 V maximum and −0.933828 V minimum**, and for latch device `qs2`, **−0.732405 V maximum and −0.899435 V minimum**. The recorded maxima (−0.794462 V, −0.732405 V) match the table; the instantaneous forward bias reaches at least 0.934 V and 0.899 V on those two devices. No instantaneous-minimum measurement exists in the archive for the other devices or corners, so the peak forward bias, and the corner where it occurs, are not established by this record.

**Margin arithmetic.** The 716 mV and 666 mV figures are 1 V minus the magnitude of the signed **maxima** (1 − 0.284198 and 1 − 0.333535), not a reading of the minima. The second erratum's sentence calling them "a magnitude-only reading of the same minima" is withdrawn. They are not restored: the R3 margin is the signed margin of 1.284 V (latch and clock) and 1.334 V (driven CTLE) against the 1.0 V limit on the measured maximum, which was checked and stands. The signed maxima, their binding corner (hbt_bcs/1.320V/125C for the latch and clock), the 1.284 V and 1.334 V margins, and the pass result at all 378 latch and clock device-corners are unchanged.

## Erratum 2026-12-08 (fourth): closure-path and evidence-tier claims narrowed

Appended after the ratification EE-key request-changes verdict at `f40f6244` (the Champion routing comment on PR #268); the text above is unchanged. The figures attributed to the EE key below are from its replay and were **not** re-derived here; nothing is re-simulated. The DR's fourth erratum carries the same text.

- **F1, de-saturation is not a named closure path.** "Raising the latch input common mode and re-running the 27-corner sizing" (Consequences, first bullet) is withdrawn as a closure path. The EE key reports the `Qts` collector at or under 0.344 V at all 27 corners with the clock high at the latch base at 0.953–1.060 V, so de-saturating `Qts` by data common mode needs about 1.6 V, roughly 0.3 V above the +10 % rail. The reachable lever, a lower clock-buffer output common mode, would re-open the 5/100/225 Ω clock sizing. This DR therefore owns the saturated-tail bias as the design point of the 95/180 Ω sizing: the sizing is valid at that bias only, and no lever is claimed to remove it. The "still open (F4)" bullet of the first erratum is read the same way.
- **F2, resistor bound.** The ganged ±14 % skew holds `Rsl` and `Rtail` fixed in ratio and moved the latch margin only ±2.2 mV; the EE key attributes the peak to `v(vl)` recovering to 1.30751 V at the clock crossover, not to the DC drop. The ganged skew is withdrawn as evidence of resistor robustness. The 9.24 mV margin is unbounded under per-resistor mismatch; per-resistor mismatch and Monte Carlo are the owed evidence, and they have not been run.
- **F3, R20.** The 50.0000 % duty and 50.000/150.000 ps leads come from ideal symmetric sources into matched 20 fF loads, a bench in which duty and quadrature error cannot appear. The EE key's `rx_top`-fanout replay puts the delivered clock high at 0.953 V, not 1.305 V, so 1.56 Vppd is not the delivered swing. These figures are **not offered as R20 evidence**; R20 duty, quadrature and swing are unverified for this circuit.
- **F4, driven CTLE.** `design/rx/netlists/ctle.spice:20-21` still returns its 60 Ω loads to the rail, the topology DR-005 found cannot hold 1.32 V at +10 % supply. Its 5.49 mV pass is on ideal resistors with no resistor axis, and by F2's argument only mismatch could show it. **R3 is recorded as not established for the driven CTLE.** This PR does not change the stage; R3 is unchanged and not relaxed.
- **Unchanged.** The latch and clock collector, Vce and signed reverse-Vbe results at the 27 HBT/CAP/DIO corners with ideal resistors, and the disclosed nine 0.25 V decision-level misses.

## Erratum 2026-12-09 (fifth): citation corrections and connected-receiver qualification

Appended under the operator's scoped ruling on PR #268 (2026-12-09), after the ratification EE-key review at `5a4c8a6`; the text above is unchanged. Nothing is re-simulated and no result moves.

- **Citation corrections to the fourth erratum and the first erratum.** "DR-005" in the fourth erratum's F4 bullet means `spec/decisions/DR-005-tx-collector-ceiling-at-plus-10pct-supply.md` (the TX collector-ceiling record). A second file, `DR-005-digital-timing-budget.md`, shares the number and is not the one cited. "DR-0013" in the first and second errata is the **sibling repository's** decision, gf180-tmds-tx `decisions/0013`; it is not this repository's `DR-013-r19-extracted-clamp-iv.md`. This repository's own requirement is R3's "PVT-full" Corners column (`spec/target-spec.md`, row R3 and the PVT-full definition), which gangs the resistor corner to the process index; the 27-corner grid runs ideal `res` and so does not cover that declared set. The fourth erratum's "F1-F4" are the EE key's findings at `f40f6244`; the first erratum's "still open (F4)" is an earlier round's numbering.
- **Connected-receiver qualification of the nine 0.25 V misses.** At nine of 27 corners (eight at the 1.080 V rail, the ninth hbt_wcs/1.200 V/−40 °C) the latch output never reaches the 0.25 V decision level. That is a result of the one-latch bench with an ideal clock source and the CTLE-common-mode input. It is **not** a result for the connected receiver. With the converter, the clock path and the CTLE connected, this record does not establish whether R8 (50 mVppd at the pad, BER ≤ 1e-12 after the R14 channel) or R12 (jitter tolerance) is met at those corners, nor whether the converter's decision level is 0.25 V. Whether the misses are acceptable is open and needs connected-receiver evidence or an operator ruling. Merging this record does not accept them. All values are schematic simulations, not measurements.

## Erratum 2026-12-11 — resistor and pad bench scope

The ideal-resistor limitation describes the archived simulations. The RX layout
now implements resistor geometries. See the
[DR-018 erratum](../../../../spec/decisions/DR-018-rx-collector-ceiling-at-plus-10pct-supply.md#erratum-2026-12-11--implemented-rx-resistor-geometry-and-pad-ac-provenance)
for the drawn dimensions and the device-stress checks still owed. The 9.24 mV
latch margin remains an ideal-resistor result.

The pad AC 27/27 result is historical. The archived deck used two 50 fF
placeholder shunts and measured the current of only one source leg. The
[current pad AC record](../20261211-053744-d08c0c7-r9-extracted-pad/record.md)
uses 26.284768 fF and 26.064676 fF extracted shunts and measures half the
difference of the two source currents. Its
[27-corner report](../20261211-053744-d08c0c7-r9-extracted-pad/pad_ac.report.json)
supports the current impedance results at 0.1 and 5 GHz, not an R9 DC or
SDD11 pass. The archived CTLE runs are unchanged.

## Erratum 2026-12-11 (second) — capacitive-load sensitivity limited to the simulated cases

Appended after the Judge's request-changes verdict at `170c7ef2`; the text above is unchanged. Nothing is re-simulated here. The Judge's replay with pinned klt 0.9.0 at `hbt_bcs/1.320 V/125 °C` reproduces the archived margins.

The sentence "The bench's unloaded outputs are the worst case, and extra capacitance only adds margin" is withdrawn as a general statement. The sensitivity covers only these cases, all at `hbt_bcs/1.320 V/125 °C`:

| Case | Latch collector peak | Margin to 1.320 V |
|---|---:|---:|
| Recorded loads (20 fF on each clock-buffer output) | 1.31076 V | 9.24 mV |
| 40 fF on each clock-buffer output | 1.30659 V | 13.41 mV |
| 20 fF added on each latch output (`vl`, `vlb`) | 1.29815 V | 21.85 mV |

The worst-case margin across other loads and corners is unverified. The same limit applies to the corresponding statement in [DR-018](../../../../spec/decisions/DR-018-rx-collector-ceiling-at-plus-10pct-supply.md#erratum-2026-12-11-sixth-clock-stage-binding-corners-and-capacitive-load-scope), whose sixth erratum also corrects the clock-stage binding corners (stage 2: hbt_bcs/−40 °C; stage 1: hbt_wcs/−40 °C).

## Erratum 2026-12-11 (seventh): latch-output capacitance nodes

Appended after the ratification EE-key request-changes verdict at `d943f9e2` (finding F1); the text above is unchanged. Nothing is re-simulated. In the table of the sixth erratum above, the row "20 fF added on each latch output (`vl`, `vlb`)" names the wrong nodes. `vl` is the shared load return after `Rsl`, and the latch has no `vlb`. The deck archived at `addendum/sensitivity/cq20f` (`sim/rx/latch_regen.sp`) adds `Cqp qp 0 20f` and `Cqn qn 0 20f`, so the capacitance sits from each collector output `qp`, `qn` to ground. The 1.29815 V peak and 21.85 mV margin stand. The DR's [seventh erratum](../../../../spec/decisions/DR-018-rx-collector-ceiling-at-plus-10pct-supply.md#erratum-2026-12-11-seventh-latch-output-capacitance-nodes) carries the same correction.
