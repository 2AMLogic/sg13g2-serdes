# mux2to1_cml clock-swing sweep record 20261201-004324-4bdf179-ckswing

**Sizing evidence, not a spec result and not a measurement.** Per-side clock swing swept at a fixed 0.6 V centre; no `spec/` row is graded here.

## Pins and inputs
- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0 (sim/pdk.json), tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`
- klt: `5dbbad05ff42265c92a6f3d2f20d1bbcd2957d49`
- `design/tx/netlists/mux2to1_cml.spice` sha256 `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f`
- `tx_mosck_mux2to1_cml_sw100.sp` sha256 `a3c12faf54cad932055b09ad2071f51a34177b49a5ae4820b96a74626d2bb652`, request sha256 `f7943d0a0475ee08982706e641d4ba65c68fbb0f957e28b3599df5d5307b4cec`
- `tx_mosck_mux2to1_cml_sw200.sp` sha256 `e3e4d2e747530493d91d05c9c29c4c5ef24cbea626c3da39f2df7b24757a9960`, request sha256 `1017f82c9d1919dfc1db2fa77ed92a459f8dc647d2b0659d370cfae4ae467f66`
- `tx_mosck_mux2to1_cml_sw300.sp` sha256 `bcbd14d89497afb661b0eb9bda4b4a322dc907eeac9bae489cda8dc007d817bc`, request sha256 `3fc0758a9dcb4d0025bb0625048e7cdfe8215cde212ea9f601c711b24881c9ec`

## Run
- tx_mosck_mux2to1_cml_sw100 exit=4; tx_mosck_mux2to1_cml_sw200 exit=4; tx_mosck_mux2to1_cml_sw300 exit=4

## Output differential swing per corner (V, min of out_diff_min / max of out_diff_max)

- swing 0.1 V per side: **error**, 29/45 pass, 0 fail, 16 error, job `klt-sim-bc060fdb3e6e`
- swing 0.2 V per side: **error**, 34/45 pass, 0 fail, 11 error, job `klt-sim-a18577e28dff`
- swing 0.3 V per side: **error**, 38/45 pass, 1 fail, 6 error, job `klt-sim-cf68dea8b53b`

### 0.1 V per side (0.2 V differential peak-to-peak)

| corner | status | out max (V) | out min (V) | peak-peak (V) |
|---|---|---|---|---|
| ff_bcs/1.080V/-40C | error | 0.01693 | -0.01712 | 0.03405 |
| ff_bcs/1.080V/125C | pass | 0.0786 | -0.07852 | 0.1571 |
| ff_bcs/1.080V/27C | pass | 0.03743 | -0.03738 | 0.07481 |
| ff_bcs/1.200V/-40C | pass | 0.05868 | -0.05869 | 0.1174 |
| ff_bcs/1.200V/125C | pass | 0.1412 | -0.1412 | 0.2824 |
| ff_bcs/1.200V/27C | pass | 0.09276 | -0.09277 | 0.1855 |
| ff_bcs/1.320V/-40C | pass | 0.1309 | -0.1309 | 0.2618 |
| ff_bcs/1.320V/125C | pass | 0.2165 | -0.2165 | 0.4329 |
| ff_bcs/1.320V/27C | pass | 0.1729 | -0.1729 | 0.3457 |
| fs_typ/1.080V/-40C | error | 0.003037 | -0.002547 | 0.005584 |
| fs_typ/1.080V/125C | pass | 0.0355 | -0.03576 | 0.07127 |
| fs_typ/1.080V/27C | error | 0.01082 | -0.01056 | 0.02139 |
| fs_typ/1.200V/-40C | error | 0.01986 | -0.02043 | 0.04028 |
| fs_typ/1.200V/125C | pass | 0.07893 | -0.0788 | 0.1577 |
| fs_typ/1.200V/27C | pass | 0.04009 | -0.04055 | 0.08063 |
| fs_typ/1.320V/-40C | pass | 0.06567 | -0.06568 | 0.1313 |
| fs_typ/1.320V/125C | pass | 0.1397 | -0.1397 | 0.2794 |
| fs_typ/1.320V/27C | pass | 0.09688 | -0.0969 | 0.1938 |
| sf_typ/1.080V/-40C | error | 0.002398 | -0.002154 | 0.004552 |
| sf_typ/1.080V/125C | pass | 0.03598 | -0.03655 | 0.07253 |
| sf_typ/1.080V/27C | error | 0.009752 | -0.01001 | 0.01976 |
| sf_typ/1.200V/-40C | error | 0.01959 | -0.01997 | 0.03956 |
| sf_typ/1.200V/125C | pass | 0.08042 | -0.08049 | 0.1609 |
| sf_typ/1.200V/27C | pass | 0.04034 | -0.04052 | 0.08086 |
| sf_typ/1.320V/-40C | pass | 0.06608 | -0.06612 | 0.1322 |
| sf_typ/1.320V/125C | pass | 0.1418 | -0.1418 | 0.2835 |
| sf_typ/1.320V/27C | pass | 0.09777 | -0.09777 | 0.1955 |
| ss_wcs/1.080V/-40C | error | 9.222e-05 | -4.008e-05 | 0.0001323 |
| ss_wcs/1.080V/125C | error | 0.0119 | -0.01027 | 0.02217 |
| ss_wcs/1.080V/27C | error | 0.001148 | -0.001204 | 0.002352 |
| ss_wcs/1.200V/-40C | error | 0.002698 | -0.002363 | 0.005061 |
| ss_wcs/1.200V/125C | pass | 0.03347 | -0.03426 | 0.06773 |
| ss_wcs/1.200V/27C | error | 0.00963 | -0.01004 | 0.01967 |
| ss_wcs/1.320V/-40C | error | 0.02233 | -0.02281 | 0.04513 |
| ss_wcs/1.320V/125C | pass | 0.07476 | -0.07514 | 0.1499 |
| ss_wcs/1.320V/27C | pass | 0.0409 | -0.0414 | 0.08229 |
| tt_typ/1.080V/-40C | error | 0.002819 | -0.00244 | 0.005259 |
| tt_typ/1.080V/125C | pass | 0.03623 | -0.03667 | 0.0729 |
| tt_typ/1.080V/27C | error | 0.01068 | -0.01055 | 0.02123 |
| tt_typ/1.200V/-40C | error | 0.01971 | -0.02022 | 0.03993 |
| tt_typ/1.200V/125C | pass | 0.08013 | -0.08004 | 0.1602 |
| tt_typ/1.200V/27C | pass | 0.04053 | -0.04072 | 0.08125 |
| tt_typ/1.320V/-40C | pass | 0.06519 | -0.06519 | 0.1304 |
| tt_typ/1.320V/125C | pass | 0.1411 | -0.1411 | 0.2822 |
| tt_typ/1.320V/27C | pass | 0.09709 | -0.0971 | 0.1942 |

### 0.2 V per side (0.4 V differential peak-to-peak)

| corner | status | out max (V) | out min (V) | peak-peak (V) |
|---|---|---|---|---|
| ff_bcs/1.080V/-40C | pass | 0.04595 | -0.04609 | 0.09204 |
| ff_bcs/1.080V/125C | pass | 0.1584 | -0.1583 | 0.3167 |
| ff_bcs/1.080V/27C | pass | 0.09021 | -0.09006 | 0.1803 |
| ff_bcs/1.200V/-40C | pass | 0.1451 | -0.1451 | 0.2902 |
| ff_bcs/1.200V/125C | pass | 0.2607 | -0.2606 | 0.5213 |
| ff_bcs/1.200V/27C | pass | 0.2021 | -0.202 | 0.4041 |
| ff_bcs/1.320V/-40C | pass | 0.2653 | -0.2652 | 0.5305 |
| ff_bcs/1.320V/125C | pass | 0.3603 | -0.3603 | 0.7206 |
| ff_bcs/1.320V/27C | pass | 0.3157 | -0.3157 | 0.6314 |
| fs_typ/1.080V/-40C | error | 0.006643 | -0.005946 | 0.01259 |
| fs_typ/1.080V/125C | pass | 0.0781 | -0.07831 | 0.1564 |
| fs_typ/1.080V/27C | error | 0.02653 | -0.02688 | 0.05341 |
| fs_typ/1.200V/-40C | pass | 0.05727 | -0.05833 | 0.1156 |
| fs_typ/1.200V/125C | pass | 0.1744 | -0.1742 | 0.3486 |
| fs_typ/1.200V/27C | pass | 0.1037 | -0.1036 | 0.2074 |
| fs_typ/1.320V/-40C | pass | 0.1799 | -0.1799 | 0.3598 |
| fs_typ/1.320V/125C | pass | 0.2948 | -0.2947 | 0.5895 |
| fs_typ/1.320V/27C | pass | 0.2394 | -0.2394 | 0.4787 |
| sf_typ/1.080V/-40C | error | 0.006571 | -0.006198 | 0.01277 |
| sf_typ/1.080V/125C | pass | 0.08054 | -0.0811 | 0.1616 |
| sf_typ/1.080V/27C | error | 0.02712 | -0.02774 | 0.05486 |
| sf_typ/1.200V/-40C | pass | 0.05986 | -0.06091 | 0.1208 |
| sf_typ/1.200V/125C | pass | 0.1758 | -0.1758 | 0.3517 |
| sf_typ/1.200V/27C | pass | 0.1072 | -0.1072 | 0.2144 |
| sf_typ/1.320V/-40C | pass | 0.1821 | -0.1821 | 0.3641 |
| sf_typ/1.320V/125C | pass | 0.2888 | -0.2888 | 0.5775 |
| sf_typ/1.320V/27C | pass | 0.2387 | -0.2386 | 0.4773 |
| ss_wcs/1.080V/-40C | error | 3.227e-05 | -0.0001102 | 0.0001424 |
| ss_wcs/1.080V/125C | error | 0.02473 | -0.02323 | 0.04796 |
| ss_wcs/1.080V/27C | error | 0.002939 | -0.002573 | 0.005512 |
| ss_wcs/1.200V/-40C | error | 0.008571 | -0.007642 | 0.01621 |
| ss_wcs/1.200V/125C | pass | 0.07626 | -0.07768 | 0.1539 |
| ss_wcs/1.200V/27C | error | 0.02869 | -0.02938 | 0.05807 |
| ss_wcs/1.320V/-40C | pass | 0.07129 | -0.07272 | 0.144 |
| ss_wcs/1.320V/125C | pass | 0.1705 | -0.1709 | 0.3415 |
| ss_wcs/1.320V/27C | pass | 0.1124 | -0.1135 | 0.2259 |
| tt_typ/1.080V/-40C | error | 0.006652 | -0.006103 | 0.01276 |
| tt_typ/1.080V/125C | pass | 0.08003 | -0.0804 | 0.1604 |
| tt_typ/1.080V/27C | error | 0.02712 | -0.02761 | 0.05473 |
| tt_typ/1.200V/-40C | pass | 0.0578 | -0.05899 | 0.1168 |
| tt_typ/1.200V/125C | pass | 0.176 | -0.1759 | 0.3518 |
| tt_typ/1.200V/27C | pass | 0.1053 | -0.1053 | 0.2106 |
| tt_typ/1.320V/-40C | pass | 0.179 | -0.179 | 0.358 |
| tt_typ/1.320V/125C | pass | 0.2928 | -0.2927 | 0.5855 |
| tt_typ/1.320V/27C | pass | 0.2385 | -0.2385 | 0.4771 |

### 0.3 V per side (0.6 V differential peak-to-peak)

| corner | status | out max (V) | out min (V) | peak-peak (V) |
|---|---|---|---|---|
| ff_bcs/1.080V/-40C | pass | 0.08464 | -0.0845 | 0.1691 |
| ff_bcs/1.080V/125C | pass | 0.2115 | -0.2114 | 0.4229 |
| ff_bcs/1.080V/27C | pass | 0.1435 | -0.1435 | 0.287 |
| ff_bcs/1.200V/-40C | pass | 0.2021 | -0.202 | 0.4041 |
| ff_bcs/1.200V/125C | pass | 0.3102 | -0.3101 | 0.6203 |
| ff_bcs/1.200V/27C | pass | 0.2538 | -0.2536 | 0.5074 |
| ff_bcs/1.320V/-40C | pass | 0.3007 | -0.3006 | 0.6013 |
| ff_bcs/1.320V/125C | pass | 0.4063 | -0.4063 | 0.8126 |
| ff_bcs/1.320V/27C | pass | 0.3528 | -0.3527 | 0.7054 |
| fs_typ/1.080V/-40C | error | 0.01449 | -0.01437 | 0.02886 |
| fs_typ/1.080V/125C | pass | 0.1352 | -0.1351 | 0.2703 |
| fs_typ/1.080V/27C | pass | 0.05428 | -0.05498 | 0.1093 |
| fs_typ/1.200V/-40C | pass | 0.1182 | -0.1181 | 0.2363 |
| fs_typ/1.200V/125C | pass | 0.2667 | -0.2666 | 0.5334 |
| fs_typ/1.200V/27C | pass | 0.19 | -0.1898 | 0.3797 |
| fs_typ/1.320V/-40C | pass | 0.2779 | -0.2778 | 0.5557 |
| fs_typ/1.320V/125C | pass | 0.3852 | -0.3851 | 0.7703 |
| fs_typ/1.320V/27C | pass | 0.3346 | -0.3345 | 0.669 |
| sf_typ/1.080V/-40C | error | 0.0162 | -0.01645 | 0.03266 |
| sf_typ/1.080V/125C | pass | 0.1382 | -0.1381 | 0.2763 |
| sf_typ/1.080V/27C | pass | 0.05777 | -0.05856 | 0.1163 |
| sf_typ/1.200V/-40C | pass | 0.1233 | -0.1235 | 0.2468 |
| sf_typ/1.200V/125C | pass | 0.2599 | -0.2598 | 0.5197 |
| sf_typ/1.200V/27C | pass | 0.192 | -0.1919 | 0.3839 |
| sf_typ/1.320V/-40C | pass | 0.2727 | -0.2726 | 0.5453 |
| sf_typ/1.320V/125C | pass | 0.3681 | -0.368 | 0.7361 |
| sf_typ/1.320V/27C | pass | 0.3237 | -0.3237 | 0.6474 |
| ss_wcs/1.080V/-40C | error | 0.0002202 | -0.000247 | 0.0004672 |
| ss_wcs/1.080V/125C | pass | 0.04386 | -0.0434 | 0.08726 |
| ss_wcs/1.080V/27C | error | 0.006988 | -0.005689 | 0.01268 |
| ss_wcs/1.200V/-40C | error | 0.0218 | -0.02134 | 0.04314 |
| ss_wcs/1.200V/125C | pass | 0.1401 | -0.1413 | 0.2814 |
| ss_wcs/1.200V/27C | pass | 0.06274 | -0.06418 | 0.1269 |
| ss_wcs/1.320V/-40C | fail | 0.1536 | -0.1553 | 0.3089 |
| ss_wcs/1.320V/125C | pass | 0.2877 | -0.2876 | 0.5753 |
| ss_wcs/1.320V/27C | pass | 0.221 | -0.221 | 0.442 |
| tt_typ/1.080V/-40C | error | 0.01509 | -0.01517 | 0.03026 |
| tt_typ/1.080V/125C | pass | 0.1377 | -0.1376 | 0.2753 |
| tt_typ/1.080V/27C | pass | 0.05618 | -0.05694 | 0.1131 |
| tt_typ/1.200V/-40C | pass | 0.1193 | -0.1194 | 0.2387 |
| tt_typ/1.200V/125C | pass | 0.2645 | -0.2644 | 0.529 |
| tt_typ/1.200V/27C | pass | 0.191 | -0.1908 | 0.3818 |
| tt_typ/1.320V/-40C | pass | 0.2745 | -0.2744 | 0.5488 |
| tt_typ/1.320V/125C | pass | 0.3776 | -0.3775 | 0.7551 |
| tt_typ/1.320V/27C | pass | 0.3294 | -0.3293 | 0.6587 |

## Erratum (2026-12-03, [PR #315](https://github.com/2AMLogic/sg13g2-serdes/pull/315))

This sweep covers 0.1, 0.2 and 0.3 Vpp per clock input. The 0.4 Vpp point
comes from the [2026-11-23 mux simulation](../20261123-211956-ee22e3c-vce/tx_mos_mux2to1_cml.report.json).
At the slow corner (`ss_wcs`, 1.08 V, −40 °C), that drive produced only
**4.1 mVpp differential** at the mux output. DR-015’s switching target at
**0.4 Vpp per clock input** (0.8 Vpp differential) is **not met** at this
corner. The operator retained the target and assigned the mux design work
to [issue #336](https://github.com/2AMLogic/sg13g2-serdes/issues/336).

## 2026-12-04 erratum on R3 margins and squarer gain

Of the 29 clock-drive/corner combinations that previously failed R3,
28 now have simulator status `pass`. Six of those have unresolved
sub-millivolt margins. Headroom below is 1.320 V minus the larger of
`vc_max_mux_outp` and `vc_max_mux_outn` in the 6–10 ns window.

**Measurement-level accounting (counted over all 135 samples).** The
29-to-1 drop is the count of overall corner status `fail` and stands.
Counted instead from the collector measurements (larger of the two
peaks, before any status filter), the November 10 reports hold **30**
points above 1.320 V and this re-run holds **1**. The extra November
point is 0.100 Vpp per input at `ss_wcs/1.320V/-40C`: it missed both
timing crossings, so its overall status was `error` rather than `fail`,
yet its collectors measured 1.32018 and 1.32020 V. On this re-run the
same point is still a timing `error`, with collectors at 1.31915 and
1.31914 V, **0.85 mV** below R3. That is a seventh sampled margin
below 1 mV; the six listed in the table are corners with overall status
`pass`.

| Count across 135 samples | November 10 | December 1 |
|---|---:|---:|
| Overall corner status `fail` | 29 | 1 |
| Collector peak above 1.320 V | 30 | 1 |
| Collector headroom 0 to under 1 mV | 3 | 7 |

| Input Vpp per side | Process at 1.320 V | Temperature (°C) | Headroom (mV) |
|---:|---|---:|---:|
| 0.100 | sf_typ | −40 | 0.76 |
| 0.200 | tt_typ | −40 | 0.35 |
| 0.200 | ss_wcs | −40 | 0.15 |
| 0.200 | ss_wcs | 27 | 0.70 |
| 0.200 | fs_typ | −40 | 0.62 |
| 0.200 | sf_typ | −40 | 0.13 |

At `ss_wcs/1.320V/-40C` the larger collector peak is 1.31915, 1.31985,
**1.32032** and 1.31848 V at 0.100, 0.200, 0.300 and 0.400 Vpp per input,
respectively. Both collectors exceed R3 by 0.32 mV at 0.300 Vpp. Five
of the 15 high-supply corners have their largest sampled peak at 0.200 Vpp.
The peak between samples is unbounded by these runs. The timestep and
tolerance study found a spread of 0.07 mV at 0.400 Vpp at the failing
corner’s process, supply and temperature. The lower drives have no such
numerical bound. [0.400 Vpp study](../20261201-005047-addc0c5-mux-vc-bound/record.md) · [Open R3 follow-up #338](https://github.com/2AMLogic/sg13g2-serdes/issues/338)

Each drive uses five MOS × HBT pairings at three supplies and three
temperatures, or 45 points. PVT-full crosses all 15 pairings. The other
90 of 135 mux points per drive remain unverified. The worst pairing for
this mixed stage is unknown, and ganging CAP/RES/DIO to the HBT index
remains a proposal. [PVT-full definition and R3](../../../../spec/target-spec.md)

The A-side squarer gain is `(sq_a_max − sq_a_min) / input Vpp per side`.
The first three rows come from this sweep. The fourth comes from the
[November 23 mux report](../20261123-211956-ee22e3c-vce/tx_mos_mux2to1_cml.report.json).

| Input Vpp per side | Gain at tt_typ, 1.20 V, 27 °C (V/V) | Gain at ss_wcs, 1.08 V, −40 °C (V/V) |
|---:|---:|---:|
| 0.100 | 3.154 | 0.576 |
| 0.200 | 3.169 | 0.561 |
| 0.300 | 3.060 | 0.545 |
| 0.400 | 2.780 | 0.653 |

At the cold, low-supply corner the production second squarer stage
underdrives the tail switches. The subsequent fixed-drive simulation
brackets switching at 0.640 Vpp per input (0/20 cycles pass) and 0.641 Vpp
(20/20 pass) for the ±33 mV differential output criterion. The gain
figures alone do not establish a switching threshold. [Cold-corner record](../20261203-192946-4dd9cdc-cold-ckswing/record.md) · [Design follow-up #336](https://github.com/2AMLogic/sg13g2-serdes/issues/336)

## 2026-12-06 correction following the lower-drive study

PR #339 completed the solver checks called for in the December 4 erratum.
At `ss_wcs`, 1.320 V, −40 °C and 0.300 Vpp/input, both mux collectors
exceed R3’s 1.320 V collector-to-ground ceiling throughout the solver
ladder. Each peaks at 1.32032 V with the default settings and 1.32028 V
with the 0.1 ps maximum timestep over 6–10 ns. The seven marginal
samples stayed below R3 at their original drives on all three settings,
with at least 0.09 mV headroom. At the same supply and temperature the
interior `sf_typ` peak at 0.175 Vpp/input gives 1.31999, 1.32002 and
1.32001 V (base, medium, fine). Its margin changes sign with the solver.
The confirmed `ss_wcs` violation requires design correction. Range
verification after correction includes both peaks and the outstanding
drive and PVT coverage.
[PR #339](https://github.com/2AMLogic/sg13g2-serdes/pull/339) · [Peak data](../20261204-092628-09ffe70-mux-r3-swing/peaks.csv) · [Design correction #249](https://github.com/2AMLogic/sg13g2-serdes/issues/249) · [Range verification #338](https://github.com/2AMLogic/sg13g2-serdes/issues/338)

Across this record’s 540 mux-device samples (three drives, 45 corners,
four HBTs), the highest collector-emitter voltage is 0.944034 V on
`vce_max_mux_b1` at 0.300 Vpp/input, `fs_typ`, 1.320 V, −40 °C.
This leaves 0.456 V to the separate 1.4 V minimum BVCEO. The collector
peak measurements establish the R3 violation. Its current path remains
unverified.
[0.300 Vpp report](tx_mosck_mux2to1_cml_sw300.report.json) · [R3 limits](../../../../spec/target-spec.md)

## 2026-12-28 input note (PR #315)

For replay, recover the decks and requests from
[`9bc1cb0`](https://github.com/2AMLogic/sg13g2-serdes/tree/9bc1cb0464cd9bd7bf515c90a8a95fdf295e7036/sim/tx)
and check them against the hashes above. This sweep used the 8 µm mux.
The generated decks for new runs use the 6 µm mux adopted in `5689840b`.

## Erratum (2026-12-30, PR #315) — clock-swing deck hashes

Replay the December 1 sweep with the decks at `9bc1cb0`. They inline the
8 µm mux with series-returned predriver and mux loads. PR #315 regenerated
the same three paths with the 6 µm mux and the same load returns. Recover
those replacement decks at `e173a537`. The cell adoption commit
(`5689840b`) still carries 8 µm clock-swing decks at these paths.

| Deck under `sim/tx/` | As-run SHA-256 (`9bc1cb0`) | Replacement SHA-256 (`e173a537`) |
|---|---|---|
| `tx_mosck_mux2to1_cml_sw100.sp` | `a3c12faf54cad932055b09ad2071f51a34177b49a5ae4820b96a74626d2bb652` | `d5ed7a99c6485d40620872a32b9bcf37389b4fedd240678dc0594eec88ba7ab5` |
| `tx_mosck_mux2to1_cml_sw200.sp` | `e3e4d2e747530493d91d05c9c29c4c5ef24cbea626c3da39f2df7b24757a9960` | `0dc257bc27a2f927f122eb1a523ccad2ec06421918c0277c6a2967f424446864` |
| `tx_mosck_mux2to1_cml_sw300.sp` | `bcbd14d89497afb661b0eb9bda4b4a322dc907eeac9bae489cda8dc007d817bc` | `514fb74f95200648b3db7eda642d81f17a2bcd76f53b830f3546dad531b9cc58` |

## Erratum (2026-12-31, issue #520)

Issue #520 widens the first squarer inverter of `mux2to1_cml` (`XMP1a`/`XMP1b` 8 to 12 µm, `XMN1a`/`XMN1b` 4 to 6 µm), so these pinned inputs changed:

- `sim/tx/tx_mosck_mux2to1_cml_sw100.sp`: `d5ed7a99c6485d40620872a32b9bcf37389b4fedd240678dc0594eec88ba7ab5` -> `90b03fa8b2da84b12d0e79822a21f2d82757439ce9148dc4ee1de7e6dd450c61`
- `sim/tx/tx_mosck_mux2to1_cml_sw200.sp`: `0dc257bc27a2f927f122eb1a523ccad2ec06421918c0277c6a2967f424446864` -> `a1ea65a14f6dc50eb06394720ab57b9dda7b7a54a746c7952455557eca8fa906`
- `sim/tx/tx_mosck_mux2to1_cml_sw300.sp`: `514fb74f95200648b3db7eda642d81f17a2bcd76f53b830f3546dad531b9cc58` -> `f87c3a9219b2654b86cd46d43bb9ea8962b34219e2ede0b758105e81752c0e8b`

Nothing here was re-simulated and no figure changes. Current-cell evidence at 0.400 Vpp is in `sim/tx/records/20261231-074500-30b4148a-mux-inv1/`.

## Erratum (2027-01-01, issue #338, PR #524)

- `sim/tx/tx_mosck_mux2to1_cml_sw100.request.json`
  - Cited SHA-256 at `470a7178`
    `f7943d0a0475ee08982706e641d4ba65c68fbb0f957e28b3599df5d5307b4cec`
  - SHA-256 at `8e788157`
    `7c66ca7f1a57fb173374fe850b1ad7c390119a8a828f5c7375b57df0f1f11785`

- `sim/tx/tx_mosck_mux2to1_cml_sw200.request.json`
  - Cited SHA-256 at `470a7178`
    `1017f82c9d1919dfc1db2fa77ed92a459f8dc647d2b0659d370cfae4ae467f66`
  - SHA-256 at `8e788157`
    `dd3b27bce6a5d4b5931cdae1a2d91cfb10f02fd10a6f9ba4fd022202fd2215ad`

- `sim/tx/tx_mosck_mux2to1_cml_sw300.request.json`
  - Cited SHA-256 at `470a7178`
    `3fc0758a9dcb4d0025bb0625048e7cdfe8215cde212ea9f601c711b24881c9ec`
  - SHA-256 at `8e788157`
    `79b0db4ed70ff141de12bb2fcc2b7fd12d846c9fd1dae343382e4df40a9fe427`

The requests at `9bc1cb0` still match the cited hashes. Use that
revision for replay with the original decks.
All three archived klt reports list `limits: null` for the four
`vce_max_mux_*` measurements.

With PR #524, klt enforces a 1.4 V maximum Vce on each mux HBT over
6–10 ns. The archived results and statuses still describe the cited inputs.
The [range study](../20270101-054000-470a7178-mux-r3-range/record.md)
reports the new runs.
