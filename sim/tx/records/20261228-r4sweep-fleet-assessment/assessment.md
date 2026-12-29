# TX R4 swing-shortfall assessment, 2026-12-28 (issue #286)

**Sizing evidence, not a spec result and not a measurement.** The tested range bounds the tested designs only; the proposed R3 and R4 rows of `spec/target-spec.md` remain ungraded and are not edited here.

## Scope and inputs

- Input revision: Git `1a04151d4e4320b81ac1f45fe7d7d13e7fd6a2c2` (PR #270 series load return; 21 request/deck pairs, 13 candidates; FFE off; RT1/RT2 = 50 ohm typical at RT scale 1).
- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0 (sim/pdk.json), tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`. Client and runner klt 0.10.0 (commit `9152898a2cde84ba0ec2d95b1053ba3274053108`, the repository pin `klayout-tools==0.10.0`), runner image `ami-001472b34c8e75632` (sim, us-east-1), ngspice-47 : Circuit level simulation program, runner/client match. The 13 staged model inputs are byte-identical in all 21 reports.
- Every report was checked against the submitted inputs before use: deck hash, receipt job id, netlist hash and unit count match the request at the input revision, and the bias, predriver and driver_ffe netlists match the #270 sizing baseline [`20261123-211956-ee22e3c-vce`](../20261123-211956-ee22e3c-vce/record.md).
- Rendered by `sim/tx/make_assessment_r4sweep.py`: `python3 -I sim/tx/make_assessment_r4sweep.py sim/tx/records/20261228-r4sweep-fleet-assessment --input-rev 1a04151d`.

## Fleet accounting: 21 requests, 189 candidate/corner pairs

| record | candidates | job id (state) | pass / fail / error |
|---|---|---|---|
| [`20261228-033952-1a04151d-r4sweep-wcs-current`](../20261228-033952-1a04151d-r4sweep-wcs-current/record.md) | dvb_p80, rtk_150 | `klt-sim-04bbb0f47e81` (done); `klt-sim-2ed9acec2c31` (done) | 18 / 0 / 0 |
| [`20261228-051423-5181f54c-r4sweep-wcs-fleet`](../20261228-051423-5181f54c-r4sweep-wcs-fleet/record.md) | ctl, dvb_m40, dvb_p40, dvb_p120, rtk_125, rtk_200, c_p80_r200, c_p120_r300, c_p80_r400 | `klt-sim-fc9b5bd82d8d` (failed); `klt-sim-afc5a07372f6` (failed); `klt-sim-8a224d174528` (failed); `klt-sim-fee590b2e310` (failed); `klt-sim-18302c15b8d3` (failed); `klt-sim-3841bf39df73` (failed); `klt-sim-16de2acabc76` (done); `klt-sim-93dde0802660` (done); `klt-sim-e77e84ddbb7e` (done) | 75 / 0 / 6 |
| [`20261228-053216-5181f54c-r4sweep-wcs-fleet2`](../20261228-053216-5181f54c-r4sweep-wcs-fleet2/record.md) | c_p80_r300, c_p80_r600 | `klt-sim-67793e3806fe` (failed); `klt-sim-fe17dc55c7d8` (failed) | 16 / 0 / 2 |
| [`20261228-053451-5181f54c-r4sweep-typ-fleet`](../20261228-053451-5181f54c-r4sweep-typ-fleet/record.md) | ctl, c_p80_r300, c_p80_r400, c_p80_r600 | `klt-sim-ff74141a74c1` (done); `klt-sim-efdd7d0cb2db` (done); `klt-sim-57a35f4a3ab8` (done); `klt-sim-3b7e2498f622` (failed) | 34 / 1 / 1 |
| [`20261228-053929-5181f54c-r4sweep-bcs-fleet`](../20261228-053929-5181f54c-r4sweep-bcs-fleet/record.md) | c_p80_r400, c_p80_r600 | `klt-sim-5bdbc3863f34` (failed); `klt-sim-b441ba06b4fc` (failed) | 14 / 2 / 2 |
| [`20261228-054235-5181f54c-r4sweep-bcs-fleet2`](../20261228-054235-5181f54c-r4sweep-bcs-fleet2/record.md) | ctl | `klt-sim-e8fec390b5eb` (failed) | 7 / 0 / 2 |
| [`20261228-054541-5181f54c-r4sweep-bcs-fleet3`](../20261228-054541-5181f54c-r4sweep-bcs-fleet3/record.md) | c_p80_r300 | `klt-sim-ea83a5efed95` (failed) | 8 / 0 / 1 |

Every request has a fleet report: **172 pass, 3 fail, 14 error** over 189 pairs. Nothing is missing.

**Unresolved jobs.** 15 fleet jobs were staged but never launched: the fleet accepted their `job.json` and wrote no `status.json`, so no instance booted and nothing can be collected (`klt sim <request> --job-status <id>` reports `pending`; `--attach` reports "never started"). They are superseded one for one by the re-submissions above and have no effect on the assessment.

| record | request | staged job id |
|---|---|---|
| `20261228-033952-1a04151d-r4sweep-wcs-current` | `r4sweep_ctl_wcs.request.json` | `klt-sim-73c5cdaf9ecf` |
| `20261228-033952-1a04151d-r4sweep-wcs-current` | `r4sweep_dvb_m40_wcs.request.json` | `klt-sim-4ae5673fb378` |
| `20261228-033952-1a04151d-r4sweep-wcs-current` | `r4sweep_dvb_p40_wcs.request.json` | `klt-sim-3ce348997aad` |
| `20261228-033952-1a04151d-r4sweep-wcs-current` | `r4sweep_dvb_p120_wcs.request.json` | `klt-sim-7dfd57b19afc` |
| `20261228-033952-1a04151d-r4sweep-wcs-current` | `r4sweep_rtk_125_wcs.request.json` | `klt-sim-b35ed4232846` |
| `20261228-033952-1a04151d-r4sweep-wcs-current` | `r4sweep_rtk_200_wcs.request.json` | none: refused before staging |
| `20261228-033952-1a04151d-r4sweep-wcs-current` | `r4sweep_c_p80_r200_wcs.request.json` | none: refused before staging |
| `20261228-033952-1a04151d-r4sweep-wcs-current` | `r4sweep_c_p80_r300_wcs.request.json` | none: refused before staging |
| `20261228-033952-1a04151d-r4sweep-wcs-current` | `r4sweep_c_p120_r300_wcs.request.json` | none: refused before staging |
| `20261228-033952-1a04151d-r4sweep-wcs-current` | `r4sweep_c_p80_r400_wcs.request.json` | none: refused before staging |
| `20261228-033952-1a04151d-r4sweep-wcs-current` | `r4sweep_c_p80_r600_wcs.request.json` | none: refused before staging |
| `20261228-033952-1a04151d-r4sweep-typ-current` | `r4sweep_ctl_typ.request.json` | `klt-sim-9dc6843bcab8` |
| `20261228-033952-1a04151d-r4sweep-typ-current` | `r4sweep_c_p80_r300_typ.request.json` | `klt-sim-2b7e28540cdb` |
| `20261228-033952-1a04151d-r4sweep-typ-current` | `r4sweep_c_p80_r400_typ.request.json` | `klt-sim-0f630c8014c0` |
| `20261228-033952-1a04151d-r4sweep-typ-current` | `r4sweep_c_p80_r600_typ.request.json` | `klt-sim-f49893192b5c` |
| `20261228-033952-1a04151d-r4sweep-bcs-current` | `r4sweep_ctl_bcs.request.json` | `klt-sim-94657e47e261` |
| `20261228-033952-1a04151d-r4sweep-bcs-current` | `r4sweep_c_p80_r300_bcs.request.json` | `klt-sim-54618146ed4c` |
| `20261228-033952-1a04151d-r4sweep-bcs-current` | `r4sweep_c_p80_r400_bcs.request.json` | `klt-sim-200a02503a30` |
| `20261228-033952-1a04151d-r4sweep-bcs-current` | `r4sweep_c_p80_r600_bcs.request.json` | `klt-sim-f5d4226586a9` |
| `20261228-051423-5181f54c-r4sweep-wcs-fleet` | `r4sweep_c_p80_r300_wcs.request.json` | `klt-sim-5e6d60554f96` |
| `20261228-051423-5181f54c-r4sweep-wcs-fleet` | `r4sweep_c_p80_r600_wcs.request.json` | none: refused before staging |
| `20261228-053929-5181f54c-r4sweep-bcs-fleet` | `r4sweep_ctl_bcs.request.json` | none: refused before staging |
| `20261228-053929-5181f54c-r4sweep-bcs-fleet` | `r4sweep_c_p80_r300_bcs.request.json` | none: refused before staging |
| `20261228-054235-5181f54c-r4sweep-bcs-fleet2` | `r4sweep_c_p80_r300_bcs.request.json` | `klt-sim-56216f14646e` |

- 13 staged jobs and 6 never-submitted requests are the first batch's: its WCS client was stopped at the 1200 s session limit with five jobs staged but not launched and six never submitted, and the launch of every TYP and BCS job was refused for capacity for 600 s (`not_launched`).
- 2 staged jobs and 3 refused submissions are from this collection: a transient loss of the `batch-runner-submit` instance credentials (`Ec2InstanceMetadata: No credentials found`). Each was re-submitted and collected in a later record of this set. The staged prefixes remain in the fleet store as `pending`.

### Fleet against local cross-check

The same 21 decks were run locally (ngspice 47, klt 0.10.0; [`20261228-041658-1a04151d-r4sweep-wcs-local`](../20261228-041658-1a04151d-r4sweep-wcs-local/record.md), [`20261228-041658-1a04151d-r4sweep-typ-local`](../20261228-041658-1a04151d-r4sweep-typ-local/record.md), [`20261228-041658-1a04151d-r4sweep-bcs-local`](../20261228-041658-1a04151d-r4sweep-bcs-local/record.md)): identical status in all 189 pairs (0 mismatches), largest static swing difference 0.000 mVppd and largest PRBS-run difference 0.000 mVppd at the reports' precision. The local solver errors and failed limits are the same corners and cards as the fleet's.

## Control cross-check: as-designed control against the #270 sizing baseline

The `ctl` deck is the baseline `tx_sizing_ffe0` deck plus ideal 0 V sense sources and a 0 V bias offset, so at `dvb = 0` it is the as-designed circuit. Static = `r4_steady_hi - r4_steady_lo` at 1.35 / 2.55 ns; PRBS-run = `r4_prbs_run_hi - r4_prbs_run_lo` at 6.59 / 4.39 ns. mVppd, FFE off unless stated.

| corner | baseline FFE off | `ctl` static | delta | `ctl` PRBS-run | baseline, all slices on (de-emphasis) |
|---|---:|---:|---:|---:|---:|
| wcs/1.080V/-40C | 194.138 | 194.138 | +0.000 | 193.822 | 123.788 |
| typ/1.200V/27C | 402.155 | 402.155 | +0.000 | 401.416 | 257.268 |

The all-slices-on level is the same circuit with the three post-cursor slices on. It is a de-emphasis measurement from the baseline record, not a VOD figure, and is not compared with R4.

## 1.08 V comparison (FFE off, fixed 100 ohm differential load behind the R18 pad model)

Static swing at each 1.08 V temperature, then the smallest of the three. Margins are swing minus 500 and 300 mVppd.

| candidate | dvb mV | RT scale | process | static mVppd at -40 / 27 / 125 C | min static (corner) | PRBS-run there | vs 500 | vs 300 |
|---|---:|---:|---|---|---|---:|---:|---:|
| ctl | +0 | 1.00 | wcs | 194.138 / 237.659 / 287.199 | 194.138 (wcs/1.080V/-40C) | 193.822 | -305.862 | -105.862 |
| ctl | +0 | 1.00 | typ | 212.441 / 262.016 / 320.599 | 212.441 (typ/1.080V/-40C) | 212.055 | -287.559 | -87.559 |
| ctl | +0 | 1.00 | bcs | 230.840 / 286.078 / 353.337 | 230.840 (bcs/1.080V/-40C) | 230.343 | -269.160 | -69.160 |
| dvb_m40 | -40 | 1.00 | wcs | 126.335 / 163.252 / n/a | 126.335 (wcs/1.080V/-40C) | 125.711 | -373.665 | -173.665 |
| dvb_p40 | +40 | 1.00 | wcs | 224.038 / 281.526 / 345.271 | 224.038 (wcs/1.080V/-40C) | 223.828 | -275.962 | -75.962 |
| dvb_p80 | +80 | 1.00 | wcs | 237.811 / 304.654 / 382.375 | 237.811 (wcs/1.080V/-40C) | 237.532 | -262.189 | -62.189 |
| dvb_p120 | +120 | 1.00 | wcs | 233.889 / 312.451 / 403.603 | 233.889 (wcs/1.080V/-40C) | 233.462 | -266.111 | -66.111 |
| rtk_125 | +0 | 1.25 | wcs | 217.501 / 262.856 / n/a | 217.501 (wcs/1.080V/-40C) | 217.144 | -282.499 | -82.499 |
| rtk_150 | +0 | 1.50 | wcs | 236.536 / 282.908 / 333.253 | 236.536 (wcs/1.080V/-40C) | 236.142 | -263.464 | -63.464 |
| rtk_200 | +0 | 2.00 | wcs | 265.668 / 312.798 / 362.386 | 265.668 (wcs/1.080V/-40C) | 265.216 | -234.332 | -34.332 |
| c_p80_r200 | +80 | 2.00 | wcs | 324.883 / 400.153 / 476.488 | 324.883 (wcs/1.080V/-40C) | 324.509 | -175.117 | +24.883 |
| c_p80_r300 | +80 | 3.00 | wcs | 370.019 / 446.376 / 438.862 | 370.019 (wcs/1.080V/-40C) | 369.610 | -129.981 | +70.019 |
| c_p80_r300 | +80 | 3.00 | typ | 430.184 / 514.807 / 490.145 | 430.184 (typ/1.080V/-40C) | 429.666 | -69.816 | +130.184 |
| c_p80_r300 | +80 | 3.00 | bcs | 502.854 / 591.521 / 550.500 | 502.854 (bcs/1.080V/-40C) | 502.104 | +2.854 | +202.854 |
| c_p120_r300 | +120 | 3.00 | wcs | 363.541 / 456.460 / 413.634 | 363.541 (wcs/1.080V/-40C) | 362.929 | -136.459 | +63.541 |
| c_p80_r400 | +80 | 4.00 | wcs | 397.394 / 445.850 / 344.008 | 344.008 (wcs/1.080V/125C) | 344.576 | -155.992 | +44.008 |
| c_p80_r400 | +80 | 4.00 | typ | 465.187 / 499.296 / 389.198 | 389.198 (typ/1.080V/125C) | 389.909 | -110.802 | +89.198 |
| c_p80_r400 | +80 | 4.00 | bcs | 548.274 / 561.392 / 442.641 | 442.641 (bcs/1.080V/125C) | 443.551 | -57.359 | +142.641 |
| c_p80_r600 | +80 | 6.00 | wcs | 410.640 / 318.556 / 145.633 | 145.633 (wcs/1.080V/125C) | 146.974 | -354.367 | -154.367 |
| c_p80_r600 | +80 | 6.00 | typ | 461.862 / 359.984 / 173.180 | 173.180 (typ/1.080V/125C) | 174.983 | -326.820 | -126.820 |
| c_p80_r600 | +80 | 6.00 | bcs | 520.609 / 409.596 / 205.622 | 205.622 (bcs/1.080V/125C) | 208.156 | -294.378 | -94.378 |

At WCS the smallest 1.08 V swing of every tested candidate (13 of 13) is below 500 mVppd; the largest of these minima is **370.019 mVppd** (c_p80_r300, wcs/1.080V/-40C). Among the four candidates run at every process pairing, the smallest 1.08 V swings are ctl 194.138 mVppd (wcs/1.080V/-40C), c_p80_r300 370.019 mVppd (wcs/1.080V/-40C), c_p80_r400 344.008 mVppd (wcs/1.080V/125C), c_p80_r600 145.633 mVppd (wcs/1.080V/125C).
Static and PRBS-run agree closely at 1.08 V: the largest difference is 2.534 mVppd. Over all 175 completed corners at every supply the largest is 19.622 mVppd (`c_p80_r600`, bcs/1.320V/-40C), so with FFE off the preamble sample and the settled PRBS-run sample read the same level at the supply of this comparison.

## Tail bias against back termination at the limiting corner

`wcs/1.080V/-40C`, FFE off. XQTM is the driver main-tail device: Ic and Ie are its collector and emitter currents; tail Vce min is `vce_min_drv_tail_main` over the transient; pair Vce min is the smaller of `vce_min_drv_pair_p/n`.

| candidate | axis | tail Ic mA | tail Ie mA | tail Vce min mV | pair Vce min V | static mVppd | vs `ctl` mVppd |
|---|---|---:|---:|---:|---:|---:|---:|
| ctl | control | 4.299 | 4.312 | 96.265 | 0.769 | 194.138 | n/a |
| dvb_m40 | bias only | 2.789 | 2.793 | 118.102 | 0.803 | 126.335 | -67.803 |
| dvb_p40 | bias only | 4.983 | 5.045 | 86.891 | 0.752 | 224.038 | +29.900 |
| dvb_p80 | bias only | 5.382 | 5.563 | 82.069 | 0.740 | 237.811 | +43.673 |
| dvb_p120 | bias only | 5.673 | 6.043 | 81.628 | 0.731 | 233.889 | +39.751 |
| rtk_125 | back termination only | 4.298 | 4.312 | 95.956 | 0.738 | 217.501 | +23.363 |
| rtk_150 | back termination only | 4.298 | 4.311 | 95.725 | 0.709 | 236.536 | +42.398 |
| rtk_200 | back termination only | 4.297 | 4.310 | 95.397 | 0.653 | 265.668 | +71.530 |
| c_p80_r200 | both | 5.374 | 5.555 | 81.263 | 0.595 | 324.883 | +130.745 |
| c_p80_r300 | both | 5.366 | 5.548 | 80.778 | 0.462 | 370.019 | +175.881 |

The same single-knob candidates at WCS, 1.08 V, 125 C, the hot end of the same supply:

| candidate | tail Ic mA | tail Vce min mV | static mVppd | vs `ctl` mVppd |
|---|---:|---:|---:|---:|
| ctl | 4.986 | 128.007 | 287.199 | n/a |
| dvb_m40 | n/a | n/a | n/a | n/a |
| dvb_p40 | 6.004 | 115.925 | 345.271 | +58.072 |
| dvb_p80 | 6.678 | 109.754 | 382.375 | +95.176 |
| dvb_p120 | 7.133 | 107.856 | 403.603 | +116.404 |
| rtk_125 | n/a | n/a | n/a | n/a |
| rtk_150 | 4.986 | 128.214 | 333.253 | +46.054 |
| rtk_200 | 4.984 | 128.573 | 362.386 | +75.187 |

What the data establish about tail headroom:

- **Bias axis.** The tail current rises with the offset while the tail device's minimum Vce falls: `ctl` 4.299 mA at 96.265 mV, +80 mV 5.382 mA at 82.069 mV, +120 mV 5.673 mA at 81.628 mV. From +80 to +120 mV the current still rises and the swing does not (237.811 to 233.889 mVppd). The bias axis saturates as the tail device is pushed toward its saturation voltage: tail headroom is a binding limit on this axis.
- **Back-termination axis.** The tail current and its Vce are unchanged (`ctl` 4.299 mA / 96.265 mV; RT x1.5 4.298 mA / 95.725 mV; RT x2 4.297 mA / 95.397 mV) while the swing rises to 236.536 and 265.668 mVppd. Raising RT moves the limit without spending tail headroom, so headroom is not the only limit: at this corner the shortfall is also current into the load.
- **Neither knob alone reaches 300 mVppd here**: +80 mV bias gives 237.811 and RT x1.5 gives 236.536 mVppd. Both together (`c_p80_r200`) give 324.883 mVppd at 5.374 mA and 81.263 mV tail Vce min, and RT x3 on top of the same bias (`c_p80_r300`) gives 370.019 mVppd at 5.366 mA and 80.778 mV.

At 125 C the `dvb_m40`, `rtk_125` points are solver errors (below), so the hot end of the single-knob axes is known only for the other candidates.

## Operating points at every process pairing: swing and R3 stress

Smallest static swing at 1.08 V over the nine process/temperature pairs, its margins to 500 and 300 mVppd, and the smallest R3 margin per device family over every completed corner at all three supplies (limit minus value: collector <= 1.32 V, reverse Vbe <= 1.0 V, Vce <= 1.4 V), with card and corner.

| candidate | min static at 1.08 V (corner) | vs 500 | vs 300 | driver margin (card, corner) | predriver margin (card, corner) | bias margin (card, corner) | completed corners | failed / errored |
|---|---|---:|---:|---|---|---|---:|---|
| ctl | 194.138 (wcs/1.080V/-40C) | -305.862 | -105.862 | 0.0239 (`vc_max_drv_out_n`, bcs/1.320V/-40C) | 0.0087 (`vc_max_pre_main_outn`, wcs/1.320V/-40C) | 0.2604 (`vc_max_bias_vbn`, wcs/1.320V/-40C) | 24 of 27 | 3 |
| c_p80_r300 | 370.019 (wcs/1.080V/-40C) | -129.981 | +70.019 | 0.3445 (`vc_max_drv_out_n`, wcs/1.320V/-40C) | 0.0092 (`vc_max_pre_main_outn`, wcs/1.320V/-40C) | 0.2635 (`vc_max_bias_vbn`, typ/1.320V/-40C) | 25 of 27 | 2 |
| c_p80_r400 | 344.008 (wcs/1.080V/125C) | -155.992 | +44.008 | 0.4799 (`vc_max_drv_out_n`, wcs/1.320V/-40C) | -0.0240 (`vc_max_pre_post_outp`, bcs/1.320V/-40C) | 0.2729 (`vc_max_bias_vbn`, bcs/1.320V/-40C) | 26 of 27 | 2 |
| c_p80_r600 | 145.633 (wcs/1.080V/125C) | -354.367 | -154.367 | 0.7438 (`vc_max_drv_out_n`, bcs/1.320V/-40C) | -0.0172 (`vc_max_pre_post_outn`, bcs/1.320V/-40C) | 0.2888 (`vc_max_bias_vbn`, bcs/1.320V/-40C) | 24 of 27 | 5 |

**Best supported operating point on this grid: `c_p80_r300`** (+80 mV main-tail bias, RT1 = RT2 = 3 x the main value, about 150 ohm typical), FFE off. Worst static swing **370.019 mVppd** at wcs/1.080V/-40C: **-129.981 mV** to the 500 mVppd target and **+70.019 mV** to the 300 mVppd fallback. Its worst PRBS-run swing at 1.08 V is 369.610 mVppd. It clears the 300 mVppd fallback at 9 of its 9 completed 1.08 V corners and misses the 500 mVppd target at 5 of them.

- R3 extrema over its 25 completed corners: driver 0.3445 (`vc_max_drv_out_n`, wcs/1.320V/-40C); predriver 0.0092 (`vc_max_pre_main_outn`, wcs/1.320V/-40C); bias 0.2635 (`vc_max_bias_vbn`, typ/1.320V/-40C). No completed corner of this point violates R3; its errored corners are listed below.

### Device checks at +10 % supply (1.32 V)

Largest collector voltage (limit 1.32 V), reverse Vbe (limit 1.0 V) and Vce (limit 1.4 V) per family over the completed 1.32 V corners. Values in V.

| candidate | family | max collector V (card, corner) | max reverse Vbe (card, corner) | max Vce (card, corner) |
|---|---|---|---|---|
| ctl | driver_ffe | 1.2961 (`vc_max_drv_out_n`, bcs/1.320V/-40C) | 0.2158 (`vbe_rev_max_drv_post0_n`, typ/1.320V/125C) | 1.0668 (`vce_max_drv_tail_post0`, typ/1.320V/125C) |
| ctl | predriver | 1.3113 (`vc_max_pre_main_outn`, wcs/1.320V/-40C) | -0.5048 (`vbe_rev_max_pre_post_p`, typ/1.320V/125C) | 1.0071 (`vce_max_pre_post_pair_n`, wcs/1.320V/-40C) |
| ctl | bias | 1.0596 (`vc_max_bias_vbn`, wcs/1.320V/-40C) | -0.8048 (`vbe_rev_max_bias_ref`, typ/1.320V/125C) | 0.9747 (`vce_max_bias_ref`, wcs/1.320V/-40C) |
| c_p80_r300 | driver_ffe | 0.9755 (`vc_max_drv_out_n`, wcs/1.320V/-40C) | 0.0002 (`vbe_rev_max_drv_post0_tail`, typ/1.320V/27C) | 0.8341 (`vce_max_drv_tail_post0`, wcs/1.320V/-40C) |
| c_p80_r300 | predriver | 1.3108 (`vc_max_pre_main_outn`, wcs/1.320V/-40C) | -0.5051 (`vbe_rev_max_pre_post_p`, typ/1.320V/125C) | 1.0054 (`vce_max_pre_post_pair_p`, wcs/1.320V/-40C) |
| c_p80_r300 | bias | 1.0565 (`vc_max_bias_vbn`, typ/1.320V/-40C) | -0.8048 (`vbe_rev_max_bias_ref`, typ/1.320V/125C) | 0.9711 (`vce_max_bias_ref`, wcs/1.320V/-40C) |
| c_p80_r400 | driver_ffe | 0.8401 (`vc_max_drv_out_n`, wcs/1.320V/-40C) | 0.0002 (`vbe_rev_max_drv_post0_tail`, bcs/1.320V/27C) | 0.7246 (`vce_max_drv_tail_post0`, wcs/1.320V/-40C) |
| c_p80_r400 | predriver | 1.3440 (`vc_max_pre_post_outp`, bcs/1.320V/-40C) | -0.5052 (`vbe_rev_max_pre_post_p`, typ/1.320V/125C) | 1.0012 (`vce_max_pre_post_pair_n`, wcs/1.320V/-40C) |
| c_p80_r400 | bias | 1.0471 (`vc_max_bias_vbn`, bcs/1.320V/-40C) | -0.8047 (`vbe_rev_max_bias_ref`, typ/1.320V/125C) | 0.9677 (`vce_max_bias_ref`, wcs/1.320V/-40C) |
| c_p80_r600 | driver_ffe | 0.5762 (`vc_max_drv_out_n`, bcs/1.320V/-40C) | 0.0005 (`vbe_rev_max_drv_post1_tail`, bcs/1.320V/125C) | 0.4959 (`vce_max_drv_tail_post0`, bcs/1.320V/-40C) |
| c_p80_r600 | predriver | 1.3372 (`vc_max_pre_post_outn`, bcs/1.320V/-40C) | -0.4997 (`vbe_rev_max_pre_main_p`, bcs/1.320V/125C) | 0.9832 (`vce_max_pre_post_pair_n`, wcs/1.320V/-40C) |
| c_p80_r600 | bias | 1.0312 (`vc_max_bias_vbn`, bcs/1.320V/-40C) | -0.7971 (`vbe_rev_max_bias_ref`, bcs/1.320V/125C) | 0.9588 (`vce_max_bias_ref`, wcs/1.320V/-40C) |

- `ctl`: smallest main-tail Vce at 1.32 V is 0.1603 V (`vce_min_drv_tail_main`, wcs/1.320V/27C); smallest driver pair Vce is 0.3942 V (`vce_min_drv_pair_p`, typ/1.320V/125C); 2 of its nine 1.32 V corners errored.
- `c_p80_r300`: smallest main-tail Vce at 1.32 V is 0.1238 V (`vce_min_drv_tail_main`, bcs/1.320V/27C); smallest driver pair Vce is 0.0680 V (`vce_min_drv_pair_n`, typ/1.320V/125C); 2 of its nine 1.32 V corners errored.
- `c_p80_r400`: smallest main-tail Vce at 1.32 V is 0.1048 V (`vce_min_drv_tail_main`, bcs/1.320V/27C); smallest driver pair Vce is 0.0527 V (`vce_min_drv_pair_n`, typ/1.320V/125C); 1 of its nine 1.32 V corners errored.
- `c_p80_r600`: smallest main-tail Vce at 1.32 V is 0.0839 V (`vce_min_drv_tail_main`, bcs/1.320V/125C); smallest driver pair Vce is 0.0329 V (`vce_min_drv_pair_n`, bcs/1.320V/125C); 3 of its nine 1.32 V corners errored.

Raising the back termination lowers the driver collector extrema and the main pair's Vce at 1.32 V: the largest `vc_max_drv_out_*` falls from 1.2961 V (`ctl`) to 0.9755 V (`c_p80_r300`) to 0.8401 V (`c_p80_r400`) to 0.5762 V (`c_p80_r600`), and the main pair's smallest Vce from 0.3942 V (`ctl`) to 0.0680 V (`c_p80_r300`) to 0.0527 V (`c_p80_r400`) to 0.0329 V (`c_p80_r600`). At RT x6 the main pair's minimum Vce is 0.0329 V at bcs/1.320V/125C. Vce carries no R3 card below the 1.4 V ceiling, so this is a headroom observation for the sizing decision, not a limit violation.

### The two hot 1.32 V errors of `c_p80_r300`

These corners stop ngspice at its initial transient operating point and produce no measurement:

| corner | diagnostics | runtime s | local run |
|---|---|---:|---|
| bcs/1.320V/125C | analysis_aborted, nonconvergence, timestep_too_small | 0.617 | same corner, same codes |
| wcs/1.320V/125C | analysis_aborted, nonconvergence, timestep_too_small | 0.421 | same corner, same codes |

Effect on the assessment. The 1.08 V comparison does not touch 1.32 V, so the swing result is unaffected. The R3 extrema of `c_p80_r300` rest on its 7 completed 1.32 V corners; the two hot corners are unmeasured. Every R3 minimum in the operating-point table above is at 1.32 V, -40 C, and the largest predriver post-cursor collector voltage of this point is at -40 C at every process pairing (wcs 1.3105 (`vc_max_pre_post_outn`, wcs/1.320V/-40C), typ 1.3094 (`vc_max_pre_post_outn`, typ/1.320V/-40C), bcs 1.3086 (`vc_max_pre_post_outn`, bcs/1.320V/-40C)), so the missing hot corners are not where its stress extrema are found. That is an inference from the completed corners, not a measurement of the hot corners. Resolving them needs a solver-settings retry on the same decks at these two corners, which changes the request and is not part of this archived grid.

## Errored and failed corners

| candidate | corner | result | detail |
|---|---|---|---|
| c_p80_r300 | bcs/1.320V/125C | error | analysis_aborted, nonconvergence, timestep_too_small at the initial transient operating point; no measurement |
| c_p80_r300 | wcs/1.320V/125C | error | analysis_aborted, nonconvergence, timestep_too_small at the initial transient operating point; no measurement |
| c_p80_r400 | bcs/1.320V/125C | error | analysis_aborted, nonconvergence, timestep_too_small at the initial transient operating point; no measurement |
| c_p80_r600 | bcs/1.320V/27C | error | analysis_aborted, dc_homotopy_recovery, timestep_too_small at the initial transient operating point; no measurement |
| c_p80_r600 | typ/1.320V/27C | error | analysis_aborted, dc_homotopy_recovery, timestep_too_small at the initial transient operating point; no measurement |
| c_p80_r600 | wcs/1.320V/27C | error | analysis_aborted, dc_homotopy_recovery, timestep_too_small at the initial transient operating point; no measurement |
| ctl | bcs/1.200V/125C | error | analysis_aborted, nonconvergence, timestep_too_small at the initial transient operating point; no measurement |
| ctl | bcs/1.320V/125C | error | analysis_aborted, nonconvergence, timestep_too_small at the initial transient operating point; no measurement |
| ctl | wcs/1.320V/125C | error | analysis_aborted, nonconvergence, timestep_too_small at the initial transient operating point; no measurement |
| dvb_m40 | wcs/1.080V/125C | error | analysis_aborted, nonconvergence, timestep_too_small at the initial transient operating point; no measurement |
| dvb_p120 | wcs/1.200V/125C | error | analysis_aborted, nonconvergence, timestep_too_small at the initial transient operating point; no measurement |
| dvb_p40 | wcs/1.200V/125C | error | analysis_aborted, nonconvergence, timestep_too_small at the initial transient operating point; no measurement |
| rtk_125 | wcs/1.080V/125C | error | analysis_aborted, nonconvergence, timestep_too_small at the initial transient operating point; no measurement |
| rtk_200 | wcs/1.320V/125C | error | analysis_aborted, nonconvergence, timestep_too_small at the initial transient operating point; no measurement |
| c_p80_r400 | bcs/1.320V/-40C | fail | `vc_max_pre_post_outp` 1.34396 V (margin -23.960 mV), `vc_max_pre_post_outn` 1.34358 V (margin -23.580 mV) |
| c_p80_r600 | bcs/1.320V/-40C | fail | `vc_max_pre_post_outp` 1.33696 V (margin -16.960 mV), `vc_max_pre_post_outn` 1.33724 V (margin -17.240 mV) |
| c_p80_r600 | typ/1.320V/-40C | fail | `vc_max_pre_post_outp` 1.32306 V (margin -3.060 mV), `vc_max_pre_post_outn` 1.32311 V (margin -3.110 mV) |

## Tested grid against the proposed R4 PVT-full grid

- The tested grid is the TX HBT sizing grid: three HBT pairings (`hbt_wcs`, `hbt_typ`, `hbt_bcs`) with the capacitor, resistor and diode corners ganged to the same index, three supplies (1.08 / 1.20 / 1.32 V) and three temperatures (-40 / 27 / 125 C); 13 candidates at WCS and 4 at TYP and BCS, 189 pairs, FFE off, a fixed 100 ohm differential load behind the R18 pad stand-in (4 ohm + 70.66 fF extracted pad C + PDK ESD clamp diodes).
- R4's PVT-full grid (`spec/target-spec.md`) is 5 MOS corners x 3 HBT corners x 3 supplies x 3 temperatures = 135 per candidate, measured as PRBS-7 steady-state swing. This bench has no MOS corner axis (the bias, predriver and driver_ffe are HBT cells), four candidates per pairing, and the PRBS-run figure is a two-sample reading of a 48-bit PRBS-7 slice, not R4's steady-state method.
- So this is sizing evidence on the tested grid. It bounds the tested designs and is not an R4 grade; the proposed R3 and R4 rows remain ungraded.

## Conflict for #249

The swing gains at 1.08 V come with predriver-node R3 overshoot at the +10 % supply:

- `c_p80_r400` at bcs/1.320V/-40C: `vc_max_pre_post_outp` 1.34396 V, -23.960 mV over R3's 1.32 V, `vc_max_pre_post_outn` 1.34358 V, -23.580 mV over R3's 1.32 V.
- `c_p80_r600` at bcs/1.320V/-40C: `vc_max_pre_post_outp` 1.33696 V, -16.960 mV over R3's 1.32 V, `vc_max_pre_post_outn` 1.33724 V, -17.240 mV over R3's 1.32 V.
- `c_p80_r600` at typ/1.320V/-40C: `vc_max_pre_post_outp` 1.32306 V, -3.060 mV over R3's 1.32 V, `vc_max_pre_post_outn` 1.32311 V, -3.110 mV over R3's 1.32 V.
- The points without a failed corner: `ctl` (smallest predriver margin 0.0087 (`vc_max_pre_main_outn`, wcs/1.320V/-40C), driver 0.0239 (`vc_max_drv_out_n`, bcs/1.320V/-40C), 24 completed corners); `c_p80_r300` (smallest predriver margin 0.0092 (`vc_max_pre_main_outn`, wcs/1.320V/-40C), driver 0.3445 (`vc_max_drv_out_n`, wcs/1.320V/-40C), 25 completed corners).
- The as-designed control's smallest predriver margin is 0.0087 (`vc_max_pre_main_outn`, wcs/1.320V/-40C): the overshoot the swing gains buy is an increase on a stress that already sits close to the limit at 1.32 V, -40 C.
- Disposition belongs to #249, which owns the R3 collector-overshoot decision; no spec row is relaxed here. The conflict is demonstrated at 1.32 V, -40 C for `c_p80_r400`, `c_p80_r600` and is not demonstrated, but not excluded at their hot 1.32 V corners, for `c_p80_r300`.

## Reproduce

Each record's `record.md` lists its request and deck hashes and job ids. From a fleet-enabled worker (`source scripts/env.sh`), collect a report again with the job id from the record's set manifest:

```sh
klt sim sim/tx/r4sweep_ctl_wcs.request.json --backend batch --attach klt-sim-fc9b5bd82d8d \
  -o sim/tx/records/<copy>/batch/r4sweep_ctl_wcs
```

