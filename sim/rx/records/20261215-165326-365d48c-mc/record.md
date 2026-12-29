# RX R3 collector-ceiling margins under per-resistor mismatch

Simulated, never measured. Two `klt sim` Monte Carlo campaigns re-run the `latch_regen` and `ctle_tran` benches with every resistor of `ctle`, `latch_cml` and `clk_buf_quad` the drawn PDK `rsil`/`rppd` device (`r3_cmc` OSDI) under the `cornerRES.lib` `res_<idx>_mismatch` section ganged to the HBT / CAP / DIO index. Each instance draws its own local mismatch (`smm_rsh` 1.2 % for `rsil`, 1.5 % for `rppd`; `smm_w` = `smm_l` = 0.01 um; Pelgrom-scaled by 1/sqrt(L*W)), independent per device. The models also carry the sheet corner and the temperature coefficient the ideal `res` lines of the 27-corner study had none of. HBT, CAP and DIO sections stay plain: HBT mismatch is **not** in this campaign. [Design decision](../../../../spec/decisions/DR-018-rx-collector-ceiling-at-plus-10pct-supply.md)

## Verdict

The R3 collector cards take the maximum over the whole transient, including start-up. They have no `from=` or `to=` bound, as in the ideal-resistor study. The 2–3 ns latch functional window applies to separate cards.

**The largest latch reading, 1.32030 V on mc48, occurred about 130 ps into start-up.**
On mc48 the same collector peaked at 1.31882 V during 2–3 ns. At the binding
corner, no operating reading exceeded 1.320 V in 100 draws at either 0.1 or
0.08 ps. The operating mean + 3 sigma was 1.32002 V and 1.31979 V respectively.
The whole-run start-up excursions remain part of the R3 grade.
The [mc48 refinement](../20261225-152400-mc48-numerics/record.md) moved the whole-run peak
by 1.01 mV between 0.2 and 0.1 ps. It was still falling at 0.08 ps, and 0.05 ps aborted.
The 0.30 mV overage has no converged numerical bound.

The latch used a 0.1 ps maximum step. The driven CTLE used ngspice’s default 2 ps maximum
step (`tran 2p 7.1n`). The archived 2.08 mV hot-typical latch and 3.15 mV cold-weak CTLE
3-sigma margins apply at those settings. See the [paired-window and timestep probes](../20261229-232900-r3-timestep/record.md)
for the selected draws. The tables below describe the archived CTLE revision.

- **Latch: R3 is not met by the whole-run readings at hbt_bcs/1.320V/125C.** **3 of 100 samples exceed 1.320 V** at hbt_bcs/1.320V/125C. The highest observed collector reading is 1.32030 V (`latch_xl_qs1_vc_max`, hbt_bcs/1.320V/125C/mc48). The largest mean + 3 sigma is **1.32128 V** (hbt_bcs/1.320V/125C, `latch_xl_qs1_vc_max`, 100 samples, -1.28 mV margin). No complete 3-sigma window at hbt_typ/1.320V/-40C, hbt_bcs/1.320V/-40C. Each collector needs at least two readings.
- **Latch coverage is incomplete**: no converged collector reading at hbt_typ/1.320V/-40C, hbt_bcs/1.320V/-40C.
- **Clock buffer: R3 coverage is incomplete.** The highest observed collector reading is 1.30861 V (`clk_xclk_qq2a_vc_max`, hbt_wcs/1.320V/-40C/mc54). The largest mean + 3 sigma is 1.30873 V (stage 2, hbt_wcs/1.320V/-40C, 21 samples). No complete 3-sigma window at hbt_typ/1.320V/-40C, hbt_bcs/1.320V/-40C. Each collector needs at least two readings. Converged samples at the ideal study's binding corners (stage 1 hbt_wcs/1.320V/-40C: 21 of 100, stage 2 hbt_bcs/1.320V/-40C: 0 of 100). The binding-corner margins with incomplete coverage are **still unbounded**.
- **Latch regeneration missed the 100 ps decision-level limit in 4 samples.** 4 at hbt_wcs/1.080V/125C (up to 100.880 ps). [Sample timings](#regeneration)
- **Decision level (0.25 V): 970 of 2421 converged samples do not reach it on at least one edge within one data period**, 908 of them on neither edge. [Census](#regeneration)
- **Driven CTLE at +10 % supply: Whole-run readings and 3-sigma estimates are within R3 at the campaign timestep.** 898 of 898 converged samples keep every collector at or under 1.320 V. The highest observed collector reading is 1.31673 V (`ctle_hi_c7_xdh7_q1_vc_max`, hbt_wcs/1.320V/-40C/mc57). The largest mean + 3 sigma is 1.31685 V (hbt_wcs/1.320V/-40C, `ctle_hi_c7_xdh7_spa2_vc_max`, 3.15 mV margin). The ideal-resistor study recorded 1.31451 V (5.49 mV margin). 2 of 900 samples aborted.
- **Vce and reverse Vbe**: highest observed Vce 1.31163 V (limit 1.4 V), highest observed reverse Vbe -0.26038 V (limit 1.0 V). No observed sample exceeds either limit.
- **Statistical claim: the per-corner 3-sigma window of the converged draws, and nothing beyond it.** The campaign has no seeded degradation control and supports no tail probability, yield or defect rate.

**Partially closed.** The latch and clock-buffer bound is still owed at: hbt_typ/1.320V/-40C (100 of 100 samples aborted); hbt_bcs/1.320V/-40C (100 of 100 samples aborted); hbt_wcs/1.320V/-40C (79 of 100 samples aborted).

## Provenance

| | `latch_regen_mc` | `ctle_tran_mc` |
|---|---|---|
| ngspice | 47 | 47 |
| engine host | worker | worker |
| backend | batch | batch |
| client klt | ['0.10.6.dev9+g0e5aeb0852e6'] | ['0.10.6.dev9+g0e5aeb0852e6'] |
| runner klt | ['0.10.0'] | ['0.10.0'] |
| runner compatibility | match | match |
| fleet jobs | 47 | 32 |
| instance type | ['c6i.8xlarge', 'c7i.4xlarge', 'c7i.8xlarge', 'm6i.4xlarge', 'm7i.4xlarge'] | ['c7i.4xlarge', 'm7i.4xlarge'] |
| completed / total units | 2700 / 2700 | 900 / 900 |
| r3_cmc.osdi sha256 (runner) | ['4fead17bc2e9cbfe3df6f106e9dbd6f2cdcd48c002af9c56c2ca0b0712fce350'] | ['4fead17bc2e9cbfe3df6f106e9dbd6f2cdcd48c002af9c56c2ca0b0712fce350'] |
| netlist content hash | sha256:6d4b1f346797f970a4826a3d93c9c6c35862f910ef774dd47de2f180e27d94de | sha256:c76ce9d3a3f66524273a2a2ecde3a761f2a6b7bfc5eea6e317bb2a308018b2ac |
| samples per corner | 100 | 100 |
| seed | 20261215 | 20261215 |
| variation | mismatch | mismatch |
| seed scope | point | point |
| quantiles | [1.0, 5.0, 50.0, 95.0, 99.0] | [1.0, 5.0, 50.0, 95.0, 99.0] |

The decks and requests for both benches come from `sim/rx/tools/gen_requests.py`. The raw reports list the staged model input hashes in `environment.staged_model_inputs`.

## Latch and clock buffer: `latch_regen_mc`, 27 corners x 100 samples

Status `error`: 2700 units, 2412 pass, 9 fail, 279 errored. Mean, sigma, mean + 3 sigma and max are over the valid samples of each corner. The latch mean and sigma are for `latch_xl_qs1_vc_max`. The windows and peaks are the largest across each device family, and n/err counts device readings. `n/s` marks an unavailable statistic.

| Corner | Latch mean (V) | sigma (mV) | mean+3sigma (V) | max (V) | over 1.32 V | Latch n/err | Clock 1 mean+3sigma / max (V) | Clock 2 mean+3sigma / max (V) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| hbt_typ/1.080V/-40C | 1.07581 | 0.28 | 1.07665 | 1.07733 | 0 | 600/0 | 1.07797 (400/0) / 1.07794 | 1.07084 (400/0) / 1.07081 |
| hbt_typ/1.080V/27C | 1.04864 | 3.10 | 1.05795 | 1.05646 | 0 | 600/0 | 1.07350 (400/0) / 1.07347 | 1.06954 (400/0) / 1.06937 |
| hbt_typ/1.080V/125C | 0.99728 | 2.60 | 1.00509 | 1.00529 | 0 | 600/0 | 1.06680 (400/0) / 1.06667 | 1.06680 (400/0) / 1.06676 |
| hbt_typ/1.200V/-40C | 1.19142 | 0.97 | 1.19434 | 1.19454 | 0 | 600/0 | 1.19163 (400/0) / 1.19145 | 1.18905 (400/0) / 1.18901 |
| hbt_typ/1.200V/27C | 1.14518 | 4.94 | 1.15998 | 1.15681 | 0 | 600/0 | 1.18599 (400/0) / 1.18538 | 1.18732 (400/0) / 1.18715 |
| hbt_typ/1.200V/125C | 1.17044 | 2.41 | 1.17767 | 1.17602 | 0 | 600/0 | 1.17887 (400/0) / 1.17878 | 1.18540 (400/0) / 1.18522 |
| hbt_typ/1.320V/-40C | n/s | n/s | n/s | n/s | n/s | 0/600 | n/s (0/400) / n/s | n/s (0/400) / n/s |
| hbt_typ/1.320V/27C | 1.27266 | 3.14 | 1.28207 | 1.28005 | 0 | 600/0 | 1.29578 (400/0) / 1.29499 | 1.30694 (400/0) / 1.30668 |
| hbt_typ/1.320V/125C | 1.31463 | 1.09 | 1.31792 | 1.31676 | 0 | 600/0 | 1.28647 (400/0) / 1.28599 | 1.30530 (400/0) / 1.30518 |
| hbt_bcs/1.080V/-40C | 1.07777 | 0.70 | 1.07987 | 1.07932 | 0 | 600/0 | 1.07725 (400/0) / 1.07726 | 1.07059 (400/0) / 1.07046 |
| hbt_bcs/1.080V/27C | 1.05567 | 3.17 | 1.06518 | 1.06096 | 0 | 600/0 | 1.07269 (400/0) / 1.07269 | 1.06871 (400/0) / 1.06860 |
| hbt_bcs/1.080V/125C | 1.00922 | 2.50 | 1.01672 | 1.01579 | 0 | 600/0 | 1.06562 (400/0) / 1.06542 | 1.06547 (400/0) / 1.06541 |
| hbt_bcs/1.200V/-40C | 1.19641 | 1.48 | 1.20087 | 1.19988 | 0 | 600/0 | 1.18949 (400/0) / 1.18925 | 1.18836 (400/0) / 1.18824 |
| hbt_bcs/1.200V/27C | 1.14956 | 5.17 | 1.16507 | 1.16054 | 0 | 600/0 | 1.18385 (400/0) / 1.18362 | 1.18628 (400/0) / 1.18619 |
| hbt_bcs/1.200V/125C | 1.18007 | 1.86 | 1.18564 | 1.18419 | 0 | 600/0 | 1.17765 (400/0) / 1.17754 | 1.18396 (400/0) / 1.18399 |
| hbt_bcs/1.320V/-40C | n/s | n/s | n/s | n/s | n/s | 0/600 | n/s (0/400) / n/s | n/s (0/400) / n/s |
| hbt_bcs/1.320V/27C | 1.28260 | 2.71 | 1.29072 | 1.28853 | 0 | 600/0 | 1.29425 (400/0) / 1.29318 | 1.30583 (400/0) / 1.30584 |
| hbt_bcs/1.320V/125C | 1.31841 | 0.96 | 1.32128 | 1.32030 | 3 | 600/0 | 1.28529 (400/0) / 1.28527 | 1.30348 (400/0) / 1.30347 |
| hbt_wcs/1.080V/-40C | 1.07499 | 0.35 | 1.07604 | 1.07565 | 0 | 600/0 | 1.07869 (400/0) / 1.07868 | 1.07088 (400/0) / 1.07062 |
| hbt_wcs/1.080V/27C | 1.04284 | 3.31 | 1.05278 | 1.05010 | 0 | 600/0 | 1.07432 (400/0) / 1.07429 | 1.07014 (400/0) / 1.07004 |
| hbt_wcs/1.080V/125C | 0.98179 | 2.60 | 0.98961 | 0.98877 | 0 | 600/0 | 1.06775 (400/0) / 1.06760 | 1.06793 (400/0) / 1.06779 |
| hbt_wcs/1.200V/-40C | 1.19066 | 1.19 | 1.19422 | 1.19331 | 0 | 600/0 | 1.19281 (400/0) / 1.19263 | 1.18987 (400/0) / 1.18979 |
| hbt_wcs/1.200V/27C | 1.14259 | 5.43 | 1.15887 | 1.15582 | 0 | 600/0 | 1.18818 (400/0) / 1.18763 | 1.18830 (400/0) / 1.18816 |
| hbt_wcs/1.200V/125C | 1.15200 | 3.10 | 1.16130 | 1.15952 | 0 | 600/0 | 1.17982 (400/0) / 1.17961 | 1.18679 (400/0) / 1.18659 |
| hbt_wcs/1.320V/-40C | 1.29928 | 2.89 | 1.30794 | 1.30510 | 0 | 126/474 | 1.30156 (84/316) / 1.30148 | 1.30873 (84/316) / 1.30861 |
| hbt_wcs/1.320V/27C | 1.25270 | 4.43 | 1.26600 | 1.26152 | 0 | 600/0 | 1.29745 (400/0) / 1.29669 | 1.30802 (400/0) / 1.30815 |
| hbt_wcs/1.320V/125C | 1.30533 | 2.30 | 1.31222 | 1.31037 | 0 | 600/0 | 1.28809 (400/0) / 1.28729 | 1.30674 (400/0) / 1.30637 |

Aborted samples in this run: 279 of 2700 (`analysis_aborted` x279, `dc_homotopy_recovery` x8, `singular_matrix` x4, `timestep_too_small` x279).

### Latch input common mode

The latch bench takes its data common mode from a quiescent code-7 CTLE in the same deck. The table compares it with the ideal-resistor study.

| Corner | Ideal-resistor CM (V) | Mean (V) | sigma (mV) | min (V) | max (V) |
|---|---:|---:|---:|---:|---:|
| hbt_bcs/1.320V/125C | 0.7417 | 0.68306 | 3.62 | 0.67416 | 0.68986 |
| hbt_typ/1.320V/125C | 0.7861 | 0.71282 | 4.37 | 0.70151 | 0.72510 |
| hbt_wcs/1.320V/125C | 0.8422 | 0.75515 | 5.07 | 0.73913 | 0.77051 |

### Vce and signed reverse Vbe, latch and clock buffer

Max over all devices, corners and valid samples of the transient maxima. The limits are 1.4 V and 1.0 V.

| Limit | Worst sample (V) | Device | Corner |
|---|---:|---|---|
| Vce | 1.26992 | `latch_xl_qs1_vce_max` | hbt_bcs/1.320V/125C/mc96 |
| Reverse Vbe (signed) | -0.26038 | `latch_xl_qh1_vbe_rev_max` | hbt_bcs/1.320V/125C/mc48 |

### Regeneration

Floor level (0.10 V): both crossings were available in 2421 of 2700 samples. Every sample with both crossings met the 100 ps floor-level limit. Largest observed delay: 36.66 ps (`latch_t_regen_up_lo`, hbt_wcs/1.080V/-40C/mc8).

Decision level (0.25 V, `on_unreached: null`): an unreached crossing has no timing value. A crossing is counted only within one data period (400 ps); these recorded readings were later than that, are a following bit's crossing, and are counted as unreached: hbt_bcs/1.200V/-40C/mc81 `latch_t_regen_up` 498.661 ps, hbt_bcs/1.200V/-40C/mc93 `latch_t_regen_up` 498.630 ps.

Converged samples that do not reach 0.25 V, per corner (rising `up`, falling `dn`). Corners where every converged sample reaches it on both edges are omitted. `q max` is `latch_q_max_v`.

| Corner | Converged | No up | No dn | Either edge | Neither edge | q max median / min / max (V) |
|---|---:|---:|---:|---:|---:|---:|
| hbt_typ/1.080V/-40C | 100 | 100 | 100 | 100 | 100 | 0.1294 / 0.1258 / 0.1322 |
| hbt_typ/1.080V/27C | 100 | 100 | 100 | 100 | 100 | 0.1805 / 0.1760 / 0.1840 |
| hbt_typ/1.200V/-40C | 100 | 100 | 100 | 100 | 100 | 0.2332 / 0.2282 / 0.2378 |
| hbt_bcs/1.080V/-40C | 100 | 100 | 100 | 100 | 100 | 0.1367 / 0.1332 / 0.1399 |
| hbt_bcs/1.080V/27C | 100 | 100 | 100 | 100 | 100 | 0.1894 / 0.1860 / 0.1929 |
| hbt_bcs/1.200V/-40C | 100 | 58 | 61 | 78 | 41 | 0.2495 / 0.2452 / 0.2541 |
| hbt_wcs/1.080V/-40C | 100 | 100 | 100 | 100 | 100 | 0.1210 / 0.1180 / 0.1234 |
| hbt_wcs/1.080V/27C | 100 | 100 | 100 | 100 | 100 | 0.1694 / 0.1668 / 0.1731 |
| hbt_wcs/1.080V/125C | 100 | 87 | 72 | 92 | 67 | 0.2476 / 0.2399 / 0.2550 |
| hbt_wcs/1.200V/-40C | 100 | 100 | 100 | 100 | 100 | 0.2173 / 0.2129 / 0.2212 |

The following simulated crossings exceeded the 100 ps decision-level limit.

| Sample | Card | Time (ps) | Margin (ps) |
|---|---|---:|---:|
| hbt_wcs/1.080V/125C/mc8 | `latch_t_regen_dn` | 100.489 | -0.489 |
| hbt_wcs/1.080V/125C/mc52 | `latch_t_regen_dn` | 100.880 | -0.880 |
| hbt_wcs/1.080V/125C/mc56 | `latch_t_regen_up` | 100.105 | -0.105 |
| hbt_wcs/1.080V/125C/mc86 | `latch_t_regen_dn` | 100.347 | -0.347 |

## Driven CTLE at +10 % supply: `ctle_tran_mc`, the 1.320 V row x 100 samples

Status `error`: 900 units, 898 pass, 0 fail, 2 errored (hbt_typ/1.320V/125C/mc12, hbt_bcs/1.320V/125C/mc72; `analysis_aborted` x2, `nonconvergence` x2, `singular_matrix` x1, `timestep_too_small` x2). The binding copy in each row is the device with the largest mean + 3 sigma, or the device with the highest reading if the window is unavailable.

| Corner | Binding device | Mean (V) | sigma (mV) | mean+3sigma (V) | Margin at 3 sigma (mV) | Max (V) | n/err |
|---|---|---:|---:|---:|---:|---:|---:|
| hbt_typ/1.320V/-40C | `ctle_hi_c7_xdh7_q1_vc_max` | 1.31226 | 0.11 | 1.31259 | 7.41 | 1.31260 | 100/0 |
| hbt_typ/1.320V/27C | `ctle_hi_c7_xdh7_q1_vc_max` | 1.27005 | 0.93 | 1.27285 | 47.15 | 1.27205 | 100/0 |
| hbt_typ/1.320V/125C | `ctle_hi_c7_xdh7_q1_vc_max` | 1.11309 | 3.50 | 1.12357 | 196.43 | 1.12123 | 99/1 |
| hbt_bcs/1.320V/-40C | `ctle_hi_c7_xdh7_q1_vc_max` | 1.31095 | 0.17 | 1.31146 | 8.54 | 1.31131 | 100/0 |
| hbt_bcs/1.320V/27C | `ctle_hi_c7_xdh7_q2_vc_max` | 1.26017 | 1.10 | 1.26347 | 56.53 | 1.26260 | 100/0 |
| hbt_bcs/1.320V/125C | `ctle_hi_c7_xdh7_q1_vc_max` | 1.08298 | 3.89 | 1.09466 | 225.34 | 1.09228 | 99/1 |
| hbt_wcs/1.320V/-40C | `ctle_hi_c7_xdh7_q1_vc_max` | 1.31646 | 0.13 | 1.31685 | 3.15 | 1.31673 | 100/0 |
| hbt_wcs/1.320V/27C | `ctle_hi_c7_xdh7_q1_vc_max` | 1.28127 | 0.68 | 1.28332 | 36.68 | 1.28305 | 100/0 |
| hbt_wcs/1.320V/125C | `ctle_hi_c7_xdh7_q2_vc_max` | 1.15206 | 3.01 | 1.16109 | 158.91 | 1.15993 | 100/0 |

Worst Vce over all devices and valid samples is 1.31163 V (`ctle_hi_c7_xdh7_qfa_vce_max`) (limit 1.4 V).

Worst Reverse Vbe (signed) over all devices and valid samples is -0.43285 V (`ctle_hi_c4_xdh4_sna2_vbe_rev_max`) (limit 1.0 V).

## Limits of this record

- HBT, capacitor and diode mismatch are not varied; a resistor-only bound, one axis of the PVT-full definition. Extracted resistor parasitics and the leaf's `vss` strap impedance are not in the deck.
- Convergence: The clock-buffer stage margins at the corners without a converged sample (hbt_typ/1.320V/-40C, hbt_bcs/1.320V/-40C) are unbounded. The latch has no converged sample at hbt_typ/1.320V/-40C, hbt_bcs/1.320V/-40C, so its margin there is unbounded.
- 100 requested samples per latch corner. The 3-sigma windows summarize the available draws. Estimating a tail probability requires more evidence.
- The latch bench keeps every limit of the ideal-resistor study: one latch, ideal clock, CTLE common mode, 20 fF per clock output, unloaded latch outputs. R3 is unchanged and not relaxed.
- The driven CTLE windows cover resistor mismatch. HBT mismatch remains outside this campaign.

## Reproduction

To run a new campaign on the design in your checkout, start at the root and provision it with `scripts/setup-env.sh`.

```bash
source scripts/env.sh && sim/rx/run_sizing.sh mc
```

The netlist check uses the project's klt. For both Monte Carlo submissions, the script runs `uvx --isolated --from klayout-tools==0.10.0 klt sim` with the same PDK environment.

`run_sizing.sh mc` creates a new `sim/rx/records/<id>-mc/` directory for both raw `klt` reports (`latch_regen_mc.report.json`, `ctle_tran_mc.report.json`: every sample's measurements), each client's stderr and `exit-codes.txt`; `r3-mc-summary.json` is the per-corner statistics rendered above. Report status: latch `error`, CTLE `error` (`status: error` when units errored, which `run_sizing.sh` records as found).

Campaign history of this record (resume, archive, probes): [campaign-notes.md](campaign-notes.md).

## Erratum (2026-12-29, issue #349, PR #424)

Commit `a4743560` integrates the CTLE changes from `main` into both live physical-resistor decks.
The archived CTLE used 220 Ω tail resistors, 2 kΩ high-pass returns and 10 × 10 µm capacitors.
The new decks use 300 Ω, 450 Ω and 8 × 8 µm respectively. The latch bench also uses the CTLE to
set its input common mode. The figures in this record describe the archived circuit only.

| File under `sim/rx/` | Campaign SHA-256 at `365d48c` | SHA-256 at `a4743560` |
|---|---|---|
| `latch_regen_mc.sp` | `6d4b1f346797f970a4826a3d93c9c6c35862f910ef774dd47de2f180e27d94de` | `d6df130362d489c31346972f139e280b479ab3cde5ed677dc9b4ffbed84130a2` |
| `ctle_tran_mc.sp` | `c76ce9d3a3f66524273a2a2ecde3a761f2a6b7bfc5eea6e317bb2a308018b2ac` | `b1eae8d394e9755ffdba53382d3fc34551153470a1ed5153124ed66c63d1da32` |

Both as-run decks and their requests are in the [campaign input archive](inputs.tar.gz).
The [paired-window probes](../20261229-232900-r3-timestep/record.md) replay those bytes.
