# TX mux at 0.400 Vpp per clock input across 45 corners: 8 µm control against 6 µm candidate 20261227-162959-0ad7e272-mux-w6-pvt

**Sizing evidence, not a spec result and not a measurement.** **Simulated, not measured.** This record pairs the two archived 45-corner batch requests of `records/20261203-192946-4dd9cdc-cold-ckswing/` (issue #336) at 0.400 Vpp per clock input: `control` is the production `mux2to1_cml` with both second-inverter NMOS devices at 8 µm; `w6` narrows `XMN2a` and `XMN2b` to 6 µm and changes nothing else. Where both reports returned they are paired by process, supply and temperature. No `spec/` row is graded, DR-015 is not edited and nothing in `design/` or `layout/` changes.

## Pins and inputs
- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0 (sim/pdk.json), tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`
- requests and decks: the `batch/` members of `records/20261203-192946-4dd9cdc-cold-ckswing/inputs-and-reports.zip`, byte for byte (`python3 -I sim/tx/mux_cold.py <dir> {control,w6} --pvt` at generator commit `4dd9cdc`)
- `control.sp` sha256 `81e8e8a603faa8832e70b0a03c6d8e7c4310484e425c2de9f148255f5d13c52d`; `control.request.json` sha256 `ae7af2b2896eb46c6c8a57fb92bc9eb432a84dfa62ec29b42eee27c77be154a5`
- `w6.sp` sha256 `205c22fbb99e9f3d8a497dae300a84751cb2878778cb6d3437dd55d2f820e47f`; `w6.request.json` sha256 `7e44ffb50e190e18113c46e0242de2214aaa3a91bbebe0e82aada3fb29cc1505`
- client klt `0.10.0` (the layout/toolchain.json pin), fleet runner klt `0.10.0` (`runner_compatibility` `match`), image `ami-001472b34c8e75632`
- ideal complementary 5 GHz clock about 0.6 V with 20 ps transitions, 0.400 Vpp per side (the DR-015 lower bound); data A held 1 / B held 0; production predriver load with 20 fF per predriver output; `.tran 2p 10n`, settled window 6-10 ns

## Run
- w6 exit=1; control exit=4; w6 exit=1; w6 exit=0
- control (8 µm `XMN2a`/`XMN2b`): status **error** (43/45 corners pass, 0 fail, 2 error), backend job `klt-sim-a626597d505a` on `m6i.4xlarge` (spot, us-east-1b), 21 s after launch, state `failed`
- w6 (6 µm `XMN2a`/`XMN2b`): status **pass** (45/45 corners pass, 0 fail, 0 error), backend job `klt-sim-a39781c35217` on `m6i.4xlarge` (spot, us-east-1b), 20 s after launch, state `done`
- An `error` corner is one whose fixed +-30 mV `rise_pm30mv_s` / `fall_pm30mv_s` cards never cross because the output never reaches either threshold; its 40 `sw400_*` cycle cards are `fail`. The cycle grading below reads the `sw400_*` values, not the corner status.
- The earlier `w6` lines above are kept failed attempts, one per saved stderr file: `w6.attempt1.stderr.txt` (client-side refusal: klt's `.klt/sim` output directory was owned by the concurrent control client; nothing was submitted); `w6.attempt2.stderr.txt` (`batch_no_capacity`: the fleet's shared vCPU budget was spent through the client's capacity wait, so no instance launched). None of them simulated anything; the `w6` report read here is the attempt of the last `w6` line.

## Failing or erroring corners (kept, not dropped)

- control/ss_wcs/1.080V/-40C: error measurement measurement 'rise_pm30mv_s' produced no value -- ngspice reported: out of interval -- the analysis completed but the target was never reached inside the analysis window (not a simulator failure): lengthen the window, or set `on_unreached: "
- control/ss_wcs/1.080V/27C: error measurement measurement 'rise_pm30mv_s' produced no value -- ngspice reported: out of interval -- the analysis completed but the target was never reached inside the analysis window (not a simulator failure): lengthen the window, or set `on_unreached: "

## Switching against +-33 mV

Each of the 20 settled 200 ps periods in 6-10 ns must reach both +33 mV and -33 mV on `v(mp)-v(mn)` (3 mV beyond each existing +-30 mV timing threshold). The margin is the smaller of the weakest positive peak and the magnitude of the weakest negative peak, minus 33 mV. A corner passes when all 20 cycles pass.

| Cell | NMOS width per device (µm) | Corners passing 20/20 | Corners failing | No cycle values | Worst passing margin (mV) | Smallest margin (mV) |
|---|---:|---:|---:|---:|---:|---:|
| control | 8 | 43 of 45 | 2 | 0 | 0.6529 (`fs_typ/1.080V/-40C`) | -31.3099 (`ss_wcs/1.080V/-40C`) |
| w6 | 6 | 45 of 45 | 0 | 0 | 4.1707 (`ss_wcs/1.080V/-40C`) | 4.1707 (`ss_wcs/1.080V/-40C`) |

- control fails `ss_wcs/1.080V/-40C`: 0/20 cycles, weakest high 1.9312 mV, weakest low -1.6901 mV, margin -31.3099 mV, klt status `error`.
- control fails `ss_wcs/1.080V/27C`: 0/20 cycles, weakest high 14.2997 mV, weakest low -13.0149 mV, margin -19.9851 mV, klt status `error`.

Smallest margin per process pairing (mV; a negative value is a failing corner):

| Process | Control (8 µm) | Candidate (6 µm) |
|---|---:|---:|
| tt_typ | 2.2860 | 76.1330 |
| ff_bcs | 84.6100 | 99.7890 |
| ss_wcs | -31.3099 | 4.1707 |
| fs_typ | 0.6529 | 74.1630 |
| sf_typ | 5.2757 | 78.8860 |

## Stress and cost against the control

Worst value of each quantity over the grid with its corner, how many corners exceed the limit, and the range of candidate minus control. The current and power are the loaded bench's (bias, mux, predriver, 20 fF per predriver output) averaged over 6-10 ns; the power is that current times the corner's own supply.

| Quantity | Limit | Control | Candidate | Corners over limit, control / candidate | Candidate minus control |
|---|---|---|---|---:|---|
| Collector peak, `vc_max_mux_out*` | 1.32 V | `ss_wcs/1.320V/-40C` 1318.4800 mV | `sf_typ/1.320V/-40C` 1299.5800 mV | 0 / 0 | -31.4200 (`ss_wcs/1.080V/125C`) to -4.9900 (`ff_bcs/1.320V/125C`) |
| Reverse Vbe, worst HBT | 1 V | `ff_bcs/1.320V/125C` -143.9760 mV | `ff_bcs/1.320V/125C` -147.3750 mV | 0 / 0 | -145.1910 (`fs_typ/1.080V/-40C`) to -0.6820 (`ff_bcs/1.320V/27C`) |
| Vce, worst HBT | 1.4 V | `fs_typ/1.320V/-40C` 949.0920 mV | `ss_wcs/1.320V/-40C` 954.9920 mV | 0 / 0 | -0.6530 (`sf_typ/1.320V/27C`) to +60.3140 (`ss_wcs/1.080V/-40C`) |
| Supply current `idd_avg` | none | `ff_bcs/1.320V/-40C` 14.1982 mA | `ff_bcs/1.320V/-40C` 14.4280 mA | n/a | +0.1888 (`ff_bcs/1.320V/125C`) to +1.1909 (`ss_wcs/1.200V/-40C`) |
| Output swing `out_diff_max - out_diff_min` | none | `ff_bcs/1.320V/125C` 844.9750 mV | `fs_typ/1.320V/125C` 858.6000 mV | n/a | +3.5020 (`ff_bcs/1.320V/-40C`) to +245.3327 (`ss_wcs/1.200V/-40C`) |

- Additional loaded-bench power of the candidate: mean **0.5646 mW**, largest **1.4291 mW** (`ss_wcs/1.200V/-40C`); additional supply current mean **0.4784 mA**, largest **1.1909 mA**.

- At `ss_wcs/1.080V/-40C`: control 0/20 cycles, margin -31.3099 mV, 4.1062 mVpp, 3.2788 mA; candidate 20/20 cycles, margin 4.1707 mV, 76.5707 mVpp, 3.6425 mA (+0.3928 mW at 1.08 V). Tail gates: control 256.7200 to 524.5790 mV, candidate 543.0650 to 736.7430 mV; mean tail current per side control 6.9863 uA, candidate 236.9395 uA.

### Per-corner comparison

Margins and swings in mV; `cyc` is cycles passing of 20; `Vc` is the higher collector peak; `dI` and `dP` are candidate minus control.

| Corner | Control margin | cyc | Candidate margin | cyc | Control mVpp | Candidate mVpp | Control Vc | Candidate Vc | dI (mA) | dP (mW) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| tt_typ/1.080V/-40C | 2.2860 | 20 | 76.1330 | 20 | 72.1072 | 218.7530 | 1079.3900 | 1067.2600 | +0.8365 | +0.9034 |
| tt_typ/1.080V/27C | 66.0240 | 20 | 130.8580 | 20 | 199.2552 | 327.9860 | 1078.8700 | 1063.4300 | +0.7385 | +0.7976 |
| tt_typ/1.080V/125C | 157.3910 | 20 | 192.5470 | 20 | 381.0360 | 451.3030 | 1070.7900 | 1057.6100 | +0.4054 | +0.4378 |
| tt_typ/1.200V/-40C | 148.7490 | 20 | 179.1700 | 20 | 364.2340 | 425.1920 | 1198.6600 | 1183.8100 | +0.6354 | +0.7625 |
| tt_typ/1.200V/27C | 212.0300 | 20 | 230.0620 | 20 | 490.7140 | 526.7950 | 1191.8700 | 1179.1900 | +0.4145 | +0.4974 |
| tt_typ/1.200V/125C | 272.4850 | 20 | 289.0570 | 20 | 611.3870 | 644.5260 | 1179.3300 | 1170.8100 | +0.2978 | +0.3574 |
| tt_typ/1.320V/-40C | 269.0960 | 20 | 275.3440 | 20 | 605.2420 | 617.6720 | 1309.5800 | 1298.0500 | +0.3487 | +0.4603 |
| tt_typ/1.320V/27C | 322.6340 | 20 | 329.8550 | 20 | 711.9850 | 726.3840 | 1299.9900 | 1291.3100 | +0.3078 | +0.4063 |
| tt_typ/1.320V/125C | 375.6400 | 20 | 387.2640 | 20 | 817.6280 | 840.8540 | 1289.0400 | 1281.9200 | +0.2682 | +0.3540 |
| ff_bcs/1.080V/-40C | 84.6100 | 20 | 99.7890 | 20 | 235.5130 | 265.9720 | 1078.3000 | 1069.2700 | +0.4027 | +0.4349 |
| ff_bcs/1.080V/27C | 137.6830 | 20 | 146.2560 | 20 | 341.7660 | 358.8910 | 1073.4800 | 1065.3500 | +0.2627 | +0.2837 |
| ff_bcs/1.080V/125C | 199.6930 | 20 | 207.5350 | 20 | 465.5740 | 481.4290 | 1064.2300 | 1058.1700 | +0.1950 | +0.2105 |
| ff_bcs/1.200V/-40C | 184.1170 | 20 | 187.4630 | 20 | 435.2850 | 441.9200 | 1191.7900 | 1183.8700 | +0.2559 | +0.3071 |
| ff_bcs/1.200V/27C | 234.5430 | 20 | 238.0460 | 20 | 535.8920 | 542.8600 | 1184.7300 | 1177.9300 | +0.2223 | +0.2668 |
| ff_bcs/1.200V/125C | 294.2680 | 20 | 299.9270 | 20 | 655.0170 | 666.3200 | 1175.2800 | 1169.9200 | +0.1927 | +0.2313 |
| ff_bcs/1.320V/-40C | 275.4090 | 20 | 277.1920 | 20 | 617.9680 | 621.4700 | 1303.0400 | 1295.8800 | +0.2298 | +0.3033 |
| ff_bcs/1.320V/27C | 329.7040 | 20 | 332.1270 | 20 | 726.2170 | 731.0180 | 1295.8400 | 1289.5000 | +0.2102 | +0.2775 |
| ff_bcs/1.320V/125C | 389.2920 | 20 | 394.3190 | 20 | 844.9750 | 854.9960 | 1286.0100 | 1281.0200 | +0.1888 | +0.2492 |
| ss_wcs/1.080V/-40C | -31.3099 | 0 | 4.1707 | 20 | 4.1062 | 76.5707 | 1079.7300 | 1071.8100 | +0.3637 | +0.3928 |
| ss_wcs/1.080V/27C | -19.9851 | 0 | 61.4415 | 20 | 31.2188 | 198.3729 | 1078.9200 | 1056.7600 | +0.7545 | +0.8148 |
| ss_wcs/1.080V/125C | 39.6041 | 20 | 145.8130 | 20 | 148.0481 | 359.1010 | 1076.9000 | 1045.4800 | +0.8079 | +0.8725 |
| ss_wcs/1.200V/-40C | 17.3167 | 20 | 141.0420 | 20 | 104.0393 | 349.3720 | 1199.5000 | 1181.7200 | +1.1909 | +1.4291 |
| ss_wcs/1.200V/27C | 84.1090 | 20 | 201.3670 | 20 | 239.0760 | 469.5660 | 1199.2000 | 1176.1900 | +1.0674 | +1.2809 |
| ss_wcs/1.200V/125C | 183.4840 | 20 | 257.3830 | 20 | 433.6800 | 581.1240 | 1190.0300 | 1168.9700 | +0.6390 | +0.7668 |
| ss_wcs/1.320V/-40C | 213.8930 | 20 | 260.8030 | 20 | 494.4000 | 588.4090 | 1318.4800 | 1297.9600 | +0.8077 | +1.0662 |
| ss_wcs/1.320V/27C | 276.1160 | 20 | 310.2870 | 20 | 618.6760 | 687.1080 | 1309.6300 | 1292.4200 | +0.5721 | +0.7552 |
| ss_wcs/1.320V/125C | 325.0590 | 20 | 357.5180 | 20 | 716.3850 | 781.3100 | 1294.4200 | 1282.8900 | +0.4118 | +0.5436 |
| fs_typ/1.080V/-40C | 0.6529 | 20 | 74.1630 | 20 | 68.6940 | 214.8530 | 1079.3800 | 1066.6800 | +0.8419 | +0.9093 |
| fs_typ/1.080V/27C | 63.0844 | 20 | 131.1730 | 20 | 193.4707 | 328.8760 | 1078.8000 | 1062.4900 | +0.7838 | +0.8465 |
| fs_typ/1.080V/125C | 157.1310 | 20 | 196.3660 | 20 | 380.5900 | 459.2650 | 1069.9200 | 1056.3300 | +0.4568 | +0.4934 |
| fs_typ/1.200V/-40C | 148.7410 | 20 | 182.3280 | 20 | 364.1690 | 431.5160 | 1198.3200 | 1182.7400 | +0.6864 | +0.8236 |
| fs_typ/1.200V/27C | 214.5650 | 20 | 234.6080 | 20 | 495.6810 | 535.9030 | 1190.5100 | 1177.8700 | +0.4469 | +0.5363 |
| fs_typ/1.200V/125C | 278.4600 | 20 | 296.1430 | 20 | 623.2620 | 658.7080 | 1177.5700 | 1169.4900 | +0.3169 | +0.3802 |
| fs_typ/1.320V/-40C | 274.0770 | 20 | 280.5040 | 20 | 615.2790 | 628.0800 | 1307.1000 | 1296.7500 | +0.3584 | +0.4731 |
| fs_typ/1.320V/27C | 328.9940 | 20 | 336.3150 | 20 | 724.7600 | 739.3590 | 1297.9800 | 1289.5400 | +0.3167 | +0.4180 |
| fs_typ/1.320V/125C | 384.2260 | 20 | 396.1260 | 20 | 834.8360 | 858.6000 | 1287.0700 | 1280.4300 | +0.2801 | +0.3697 |
| sf_typ/1.080V/-40C | 5.2757 | 20 | 78.8860 | 20 | 78.2526 | 224.3080 | 1079.4000 | 1067.8300 | +0.8315 | +0.8980 |
| sf_typ/1.080V/27C | 68.9020 | 20 | 129.5560 | 20 | 204.8950 | 325.5940 | 1078.9600 | 1064.3400 | +0.6937 | +0.7492 |
| sf_typ/1.080V/125C | 155.2010 | 20 | 186.9970 | 20 | 376.6850 | 440.3400 | 1072.0100 | 1058.9800 | +0.3719 | +0.4017 |
| sf_typ/1.200V/-40C | 150.6180 | 20 | 176.1200 | 20 | 367.9450 | 419.0420 | 1198.8300 | 1184.9500 | +0.5678 | +0.6814 |
| sf_typ/1.200V/27C | 208.9240 | 20 | 224.8190 | 20 | 484.4800 | 516.2680 | 1193.1200 | 1180.5900 | +0.3827 | +0.4592 |
| sf_typ/1.200V/125C | 264.8490 | 20 | 280.3350 | 20 | 596.0800 | 627.0410 | 1181.7900 | 1172.4700 | +0.2805 | +0.3366 |
| sf_typ/1.320V/-40C | 264.1600 | 20 | 269.8230 | 20 | 595.2720 | 606.5500 | 1311.4200 | 1299.5800 | +0.3316 | +0.4377 |
| sf_typ/1.320V/27C | 315.1420 | 20 | 321.9220 | 20 | 696.9240 | 710.4580 | 1302.5400 | 1292.9400 | +0.2962 | +0.3910 |
| sf_typ/1.320V/125C | 364.6670 | 20 | 375.9640 | 20 | 795.6560 | 818.2230 | 1291.3300 | 1283.8100 | +0.2565 | +0.3386 |

### Cross-check with the archived single-corner runs

The archived local runs (`swing.csv` of `records/20261203-192946-4dd9cdc-cold-ckswing/`, klt 0.9.0) and this fleet record at `ss_wcs/1.080V/-40C`: control: fleet weakest high 1.9312 against archived 1.9312 mV, weakest low -1.6901 against archived -1.6901 mV (0/20 archived); w6: fleet weakest high 37.8468 against archived 37.8468 mV, weakest low -37.1707 against archived -37.1707 mV (20/20 archived).

## What the comparison supports

- The candidate passes the +-33 mV criterion in all 20 settled cycles at all 45 corners at 0.400 Vpp per input; its smallest margin is 4.1707 mV at `ss_wcs/1.080V/-40C`. The control fails at 2 of 45: `ss_wcs/1.080V/-40C` (-31.3099 mV), `ss_wcs/1.080V/27C` (-19.9851 mV).
- Stress: 0 candidate corners exceed the 1.32 V collector ceiling (control 0), 0 exceed the 1.0 V reverse-Vbe limit (control 0), 0 exceed the 1.4 V Vce limit (control 0).
- Cost: 0.5646 mW mean and 1.4291 mW largest additional loaded-bench power; output swing is never below the control's.
- Verdict: on this schematic evidence the 6 µm cell meets the 0.400 Vpp per-input bound at all 45 corners with no collector, reverse-Vbe or Vce limit exceeded, at the power cost above. The comparison supports adoption. Adoption still needs the xschem cell, both exported netlists and the TX layout regenerated and re-verified (extracted widths, DRC, LVS), the errata that DR-016 owes every record pinning the production netlists, and a separately ratified DR-015 update. None of that is in this record.

## Caveats

- Simulated, not measured. One transient per corner on the batch fleet; the input drive is ideal and the load is the production predriver with 20 fF per output, not the extracted top level.
- The +-33 mV criterion is the bench's stated alternating-output test (3 mV beyond the +-30 mV timing thresholds), not a ratified spec row. DR-015's bound is a lower bound on the clock; its 'not switched' note at the slow corner is removed only by a ratified PR.
- The candidate exists only in this bench deck. Schematic, netlists and layout still specify 8 µm; extracted parasitics, mismatch Monte Carlo and the loaded-pad R4 verification are not covered here.
- Values are ngspice's print (0.01 mV in V) with no rounding added.
