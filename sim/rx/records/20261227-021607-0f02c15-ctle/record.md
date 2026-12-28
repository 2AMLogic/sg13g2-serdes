# RX input loading and equalization after the PR #486 review

The schematic at `0f02c15` uses an 8 µm coupling MIM per input, 450 Ω bias returns, 300 Ω flat-pair emitter returns and a 440 Ω steered-cell unit. A smaller coupling capacitor and a larger bias resistance reduce the input admittance at 5 GHz. The flat-pair and steered-cell sizing retain useful boost at Nyquist. The [reviewed design control](../20261227-021119-d6822ac-r9/record.md) uses the same topology, PDK and test requests.

## Input impedance and return loss

| Simulated quantity | Reviewed circuit | Revised circuit |
|---|---:|---:|
| Nominal differential impedance at 5 GHz | 53.984 Ω | 94.200 Ω |
| Differential impedance at 5 GHz, 27 PVT corners, nominal resistors | 52.936–55.453 Ω | 93.906–94.742 Ω |
| Worst SDD11 from 1 MHz through 5 GHz, including resistor sweep | −8.454 dB | −18.089 dB |
| Cases meeting the R9 return-loss target of ≤ −10 dB | 0/81 | 81/81 |

The worst revised return loss occurs at hbt_wcs, 1.08 V, 125 °C with the four pad resistors scaled by 0.9. Worst SDD11 through 7.5 GHz is −15.660 dB. The R9 ±10% resistance window applies at DC. At 1 MHz its proxy spans 89.949–89.998 Ω on the −10% row, 99.937–99.997 Ω at nominal and 109.924–109.996 Ω on the +10% row. The low edge is below 90 Ω. Physical sheet-resistance tolerance and extracted CTLE parasitics remain open. The pad model uses the two extracted shunt capacitances, PDK clamp models and ideal resistors. [Pad AC](pad_ac.report.json) · [SDD11 and impedance](r9_sdd11.report.json)

## CTLE and TX FFE over CH-A

All 27 corners meet the proposed R10 grading rules. Code 0 spans −0.776 to −0.140 dB, code 7 spans 13.685 to 14.777 dB and the smallest adjacent increase is 0.850 dB. Across all 864 composed pairs, FFE 0 / CTLE 1 wins at every corner. Its residual ISI is 0.3541–0.3899, below the best CTLE-code-0 pair at every corner by 0.00725–0.05056. The selected main cursor spans 6.745–39.195 mV. All 27 TX corners retain their R5 grades. The lower absolute path gain is visible in the table below. [Dense complex AC](f4_ctle_ac_dense.report.json) · [Eight-code R10 grades, all ISI grids and comparison inputs](f4-grade.json)

Each pair of numbers compares the pre-PR circuit from the original F4 record with this revision. LF is 0.1 GHz. ISI is the sum of absolute off-cursor amplitudes divided by the main cursor. The final column is the revised circuit's best ISI with CTLE code 0.

| Corner | LF code 0 (dB) | LF code 7 (dB) | 5 GHz code 0 (dB) | 5 GHz code 7 (dB) | Main cursor (mV) | Chosen ISI | Revised CTLE 0 ISI |
|---|---:|---:|---:|---:|---:|---:|---:|
| hbt_bcs/1.080V/-40C | -17.29 / -19.31 | -12.75 / -19.03 | -17.01 / -20.08 | -2.42 / -4.82 | 8.43 / 9.01 | 0.3922 / 0.3662 | 0.4168 |
| hbt_bcs/1.080V/125C | -13.89 / -16.32 | -9.67 / -16.04 | -13.92 / -16.94 | 0.63 / -1.88 | 19.14 / 19.72 | 0.4021 / 0.3663 | 0.3941 |
| hbt_bcs/1.080V/27C | -14.84 / -17.17 | -10.42 / -16.88 | -14.92 / -17.94 | -0.00 / -2.46 | 13.70 / 14.45 | 0.4017 / 0.3624 | 0.4058 |
| hbt_bcs/1.200V/-40C | -13.64 / -16.09 | -9.16 / -15.79 | -13.86 / -16.79 | 1.40 / -1.10 | 21.19 / 22.44 | 0.3933 / 0.3611 | 0.4001 |
| hbt_bcs/1.200V/125C | -13.20 / -15.70 | -9.05 / -15.41 | -13.34 / -16.29 | 1.27 / -1.30 | 28.67 / 29.57 | 0.3909 / 0.3656 | 0.3928 |
| hbt_bcs/1.200V/27C | -13.39 / -15.86 | -9.02 / -15.57 | -13.62 / -16.56 | 1.50 / -1.01 | 24.67 / 26.00 | 0.3849 / 0.3547 | 0.3968 |
| hbt_bcs/1.320V/-40C | -12.85 / -15.35 | -8.40 / -15.06 | -13.14 / -15.99 | 2.21 / -0.32 | 32.76 / 34.70 | 0.3861 / 0.3656 | 0.3965 |
| hbt_bcs/1.320V/125C | -12.87 / -15.40 | -8.77 / -15.12 | -13.09 / -15.98 | 1.31 / -1.43 | 38.11 / 39.19 | 0.3993 / 0.3710 | 0.3979 |
| hbt_bcs/1.320V/27C | -12.85 / -15.36 | -8.52 / -15.07 | -13.13 / -16.02 | 2.03 / -0.51 | 35.52 / 37.41 | 0.4086 / 0.3541 | 0.3952 |
| hbt_typ/1.080V/-40C | -17.87 / -19.80 | -12.82 / -19.47 | -17.27 / -20.38 | -3.11 / -5.33 | 7.34 / 7.91 | 0.4087 / 0.3776 | 0.4203 |
| hbt_typ/1.080V/125C | -14.11 / -16.50 | -9.61 / -16.16 | -14.08 / -17.11 | 0.29 / -2.05 | 16.95 / 17.71 | 0.3938 / 0.3779 | 0.3993 |
| hbt_typ/1.080V/27C | -15.15 / -17.43 | -10.32 / -17.08 | -15.13 / -18.20 | -0.42 / -2.69 | 12.14 / 12.99 | 0.3985 / 0.3737 | 0.4147 |
| hbt_typ/1.200V/-40C | -13.87 / -16.27 | -8.91 / -15.91 | -14.06 / -17.02 | 1.12 / -1.21 | 19.09 / 20.58 | 0.3863 / 0.3814 | 0.4007 |
| hbt_typ/1.200V/125C | -13.38 / -15.84 | -8.97 / -15.50 | -13.49 / -16.44 | 1.02 / -1.41 | 25.48 / 26.70 | 0.3803 / 0.3763 | 0.4053 |
| hbt_typ/1.200V/27C | -13.58 / -16.02 | -8.83 / -15.67 | -13.79 / -16.76 | 1.24 / -1.10 | 22.15 / 23.74 | 0.4058 / 0.3708 | 0.4040 |
| hbt_typ/1.320V/-40C | -13.04 / -15.50 | -8.12 / -15.14 | -13.32 / -16.20 | 1.99 / -0.37 | 29.67 / 32.02 | 0.4072 / 0.3870 | 0.3943 |
| hbt_typ/1.320V/125C | -13.01 / -15.51 | -8.68 / -15.18 | -13.20 / -16.09 | 1.25 / -1.39 | 34.01 / 35.52 | 0.3929 / 0.3836 | 0.3957 |
| hbt_typ/1.320V/27C | -13.02 / -15.49 | -8.32 / -15.14 | -13.30 / -16.21 | 1.81 / -0.57 | 31.97 / 34.27 | 0.3979 / 0.3735 | 0.4013 |
| hbt_wcs/1.080V/-40C | -18.67 / -20.48 | -13.18 / -20.09 | -17.52 / -20.62 | -4.06 / -6.12 | 6.27 / 6.74 | 0.4387 / 0.3793 | 0.4109 |
| hbt_wcs/1.080V/125C | -14.37 / -16.72 | -9.77 / -16.33 | -14.23 / -17.28 | -0.13 / -2.30 | 14.75 / 15.57 | 0.3883 / 0.3888 | 0.4036 |
| hbt_wcs/1.080V/27C | -15.53 / -17.75 | -10.41 / -17.35 | -15.34 / -18.45 | -0.95 / -3.05 | 10.58 / 11.43 | 0.3991 / 0.3845 | 0.4214 |
| hbt_wcs/1.200V/-40C | -14.12 / -16.47 | -8.77 / -16.06 | -14.26 / -17.25 | 0.80 / -1.38 | 17.12 / 18.72 | 0.4103 / 0.3769 | 0.4091 |
| hbt_wcs/1.200V/125C | -13.58 / -16.01 | -9.11 / -15.62 | -13.63 / -16.59 | 0.71 / -1.58 | 22.40 / 23.73 | 0.4016 / 0.3870 | 0.4001 |
| hbt_wcs/1.200V/27C | -13.80 / -16.20 | -8.80 / -15.79 | -13.96 / -16.96 | 0.93 / -1.26 | 19.75 / 21.42 | 0.3975 / 0.3859 | 0.4109 |
| hbt_wcs/1.320V/-40C | -13.23 / -15.65 | -7.93 / -15.23 | -13.49 / -16.39 | 1.76 / -0.46 | 26.86 / 29.44 | 0.3981 / 0.3798 | 0.4016 |
| hbt_wcs/1.320V/125C | -13.19 / -15.65 | -8.82 / -15.26 | -13.32 / -16.21 | 1.09 / -1.42 | 30.01 / 31.74 | 0.3861 / 0.3899 | 0.3973 |
| hbt_wcs/1.320V/27C | -13.20 / -15.64 | -8.27 / -15.23 | -13.45 / -16.38 | 1.57 / -0.68 | 28.65 / 31.12 | 0.3874 / 0.3895 | 0.4069 |

## Device stress, latch and behavioural link

All 42,768 CTLE operating-point and transient stress measurements match the earlier record by request, corner and device quantity. Both revisions have zero missing values and zero violations. Every Vc is ≤ 1.32 V, Vce ≤ 1.40 V and reverse Vbe ≤ 1.0 V. Across the 50 and 800 mVppd input tests, the highest collector voltage is 1.26630 V and the highest Vce is 1.25025 V, both at hbt_wcs, 1.32 V, −40 °C. The preceding 26 µm circuit reached 1.2967 V and 1.2867 V, respectively. Nominal code-7 output common mode is 0.936656 V. [Operating points](ctle_op.report.json) · [Driven stress](ctle_tran.report.json) · [Earlier comparison](../20261227-003105-0cc209d-vce/comparison.md)

All 27 latch simulations completed, with 1,134 stress readings inside the same limits. The highest collector is 1.31369 V. Nine corners miss the 0.25 V level on both edges, so the report status is `pass_partial`. [Latch report](latch_regen.report.json)

The link bench automatically selected the [revised AC fit](ctle_ac.report.json). At the nominal corner on CH-A, 500 mVppd, CTLE code 7, the quick R12 sweep meets the mask with the RTL loop. The proportional-only KP=8, KI=0 what-if reaches 2.93 UIpp at 0.3 MHz against a 5 UIpp mask. The extrapolated 1e−12 eye width is 0.310 UI in both runs. These are behavioural, single-corner results. [RTL settings](r12-rtl.txt) · [Proportional-only settings](r12-whatif.txt)

## Reproduction and model coverage

At the circuit revision above, source `scripts/env.sh` after provisioning the pinned IHP v0.3.0 PDK and OSDI models. Each raw report was produced by klt 0.10.0 and ngspice 47 using the local backend. Fleet submission with a 600 s capacity wait could not start because this worker had no batch-runner submission profile. The reports carry their model and deck provenance. The CTLE include SHA-256 is `9fea193a9c02793f8bc135c8915b6f1ce672e6378a8690a847739d15165b977a`.

From `sim/rx`, set `out` to the absolute path of a fresh output directory and run the commands below. Only the dense AC request lives in `sim/bench`.

```bash
for bench in pad_ac r9_sdd11 ctle_ac ctle_op ctle_tran latch_regen; do
    klt sim --backend local --format json --report-out "$out/$bench.report.json" "$bench.request.json"
done
(cd ../bench && klt sim --backend local --format json --report-out "$out/f4_ctle_ac_dense.report.json" f4_ctle_ac_dense.request.json)
```

From the repository root, `python3 -I sim/rx/records/20261227-021607-0f02c15-ctle/replay_f4.py` writes the published grade to stdout. It verifies the recorded deck hashes and the TX request snapshots, then uses the F4 grader to compose the local CTLE result with the three existing [fleet TX pulse jobs](../../../bench/records/20261226-221150-5f06a9b-f4-ffe-ctle/record.md). The comparison pins the [pre-PR F4 grade](../../../bench/records/20261226-122000-43fbdc0-f4-ffe-ctle-composed/record.md). To repeat the R12 checks run `python3 -I sim/bench/link_bench.py r12 --quick --corners hbt_typ/1.200V/27C`, then repeat with `--kp 8 --ki 0`.

The 27 points cover HBT, capacitor and diode process sections, three supplies and three temperatures. The SDD11 sweep also varies the ideal pad resistors by ±10%. The F4 result uses ideal CTLE resistors and drive, an 80 fF output load and the committed CH-A channel. MOS process spread, mismatch and post-layout CTLE AC are outside this sweep. Layout matching and the extracted-response follow-up are described in the [routed top record](../../../../layout/analog/top/records/2026-12-27-t021727-0f02c15/record.md).
