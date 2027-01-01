# TX MOS-cell sizing record 20261123-035024-5214c04-mos

**Sizing evidence, not a spec result and not a measurement.** Simulated, first-cut sizes, ideal-source drive. No `spec/` row is graded here.

## Pins and inputs
- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0 (sim/pdk.json), tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`
- klt: `5dbbad05ff42265c92a6f3d2f20d1bbcd2957d49`
- `tx_mos_mux2to1_cml.sp` sha256 `d2fb5ffc8337849ed1fb2d95228b30c09ac5878006eb8035aa1e36d9ffe37ba0`, `tx_mos_mux2to1_cml.request.json` sha256 `db5f3400639d5d17a914887a4ab5b23504e6680b17f1a185efe63f07e39adcf8`
- netlist `design/tx/netlists/mux2to1_cml.spice` sha256 `612cb14e2bb4526e87ed79c5799034d8993f7c936f58c00f38fc622c92a22adc`
- `tx_mos_tx_lvl_cml2cmos.sp` sha256 `d3b1199587e8270e68c05440acef1d2d836373e94242ef75f7b7f739b9bac6e0`, `tx_mos_tx_lvl_cml2cmos.request.json` sha256 `2aea31d41456ce90c393d5fd7eb6c2beb13b4065f35872e626601901d6d1e740`
- netlist `design/tx/netlists/tx_lvl_cml2cmos.spice` sha256 `fa1f86408c106ca6fa3f6069004398d97a9a129a86049ff28519c34466f1b5d9`
- `tx_mos_ffe_en.sp` sha256 `aff84b6e7f59fb900b9e523f8df3be6a2b2b5683cac8050255c8ebe7ab9aac97`, `tx_mos_ffe_en.request.json` sha256 `f51dc102d5f4dc7f1e6f51750cce2c9117a14ad84ba77d92a66730a621c15b3d`
- netlist `design/tx/netlists/ffe_en.spice` sha256 `1d3f8b9d5b58779edb3aa9776a635327dc42f69739bf2ae0d920ffecff4f1094`
- bias cell netlists also inlined: `bias`, `predriver` (mux bench), `bias` (ffe_en bench)

## Run
- tx_mos_ffe_en exit=0; tx_mos_mux2to1_cml exit=4; tx_mos_tx_lvl_cml2cmos exit=0
- mux2to1_cml: status **error** (36/45 corners pass, 7 fail, 2 error), backend job `klt-sim-395731564709`
- tx_lvl_cml2cmos: status **pass** (45/45 corners pass, 0 fail, 0 error), backend job `klt-sim-c7c943ad2951`
- ffe_en: status **pass** (45/45 corners pass, 0 fail, 0 error), backend job `klt-sim-14d0bec32f33`

## Failing or erroring corners (kept, not dropped)

- mux2to1_cml/tt_typ/1.320V/-40C: fail
- mux2to1_cml/ff_bcs/1.320V/-40C: fail
- mux2to1_cml/ss_wcs/1.080V/-40C: error measurement measurement 'rise_pm30mv_s' produced no value -- ngspice reported: out of interval
- mux2to1_cml/ss_wcs/1.080V/27C: error measurement measurement 'rise_pm30mv_s' produced no value -- ngspice reported: out of interval
- mux2to1_cml/ss_wcs/1.320V/-40C: fail
- mux2to1_cml/ss_wcs/1.320V/27C: fail
- mux2to1_cml/fs_typ/1.320V/-40C: fail
- mux2to1_cml/sf_typ/1.320V/-40C: fail
- mux2to1_cml/sf_typ/1.320V/27C: fail

## mux2to1_cml (5 GHz clock, A=1/B=0, 10 Gb/s 1010 output)

| corner | out max (V) | out min (V) | cm (V) | rise (ps) | fall (ps) | Idd (mA) | sq_a hi/lo (V) |
|---|---|---|---|---|---|---|---|
| ff_bcs/1.080V/-40C | 0.1178 | -0.1177 | 1.039 | 17.29 | -182.7 | 6.008 | 0.9621 / 0.02635 |
| ff_bcs/1.080V/125C | 0.2329 | -0.2328 | 0.9859 | 6.588 | 6.591 | 7.249 | 1.048 / 0.01009 |
| ff_bcs/1.080V/27C | 0.171 | -0.1709 | 1.016 | 8.78 | -191.2 | 6.635 | 1.026 / 0.01178 |
| ff_bcs/1.200V/-40C | 0.2179 | -0.2177 | 1.116 | 6.007 | 6.012 | 10.13 | 1.194 / -0.007479 |
| ff_bcs/1.200V/125C | 0.3278 | -0.3277 | 1.064 | 4.457 | 4.458 | 9.95 | 1.191 / 0.0002356 |
| ff_bcs/1.200V/27C | 0.2682 | -0.268 | 1.093 | 5.038 | 5.041 | 10.02 | 1.198 / -0.006543 |
| ff_bcs/1.320V/-40C | 0.3093 | -0.3092 | 1.194 | 3.795 | 3.797 | 14.35 | 1.335 / -0.01413 |
| ff_bcs/1.320V/125C | 0.4232 | -0.4231 | 1.14 | 3.322 | 3.322 | 12.78 | 1.319 / -0.002891 |
| ff_bcs/1.320V/27C | 0.3635 | -0.3633 | 1.169 | 3.448 | 3.449 | 13.54 | 1.332 / -0.01179 |
| fs_typ/1.080V/-40C | 0.03413 | -0.03456 | 1.069 | 76.12 | -123.7 | 4.216 | 0.65 / 0.1255 |
| fs_typ/1.080V/125C | 0.1904 | -0.1903 | 1.007 | 9.658 | 9.662 | 5.733 | 0.9177 / 0.04914 |
| fs_typ/1.080V/27C | 0.09661 | -0.09681 | 1.047 | 25.9 | 25.99 | 4.868 | 0.7729 / 0.08169 |
| fs_typ/1.200V/-40C | 0.1823 | -0.182 | 1.139 | 10.76 | 10.77 | 7.931 | 1.034 / 0.02514 |
| fs_typ/1.200V/125C | 0.3119 | -0.3118 | 1.076 | 5.753 | -194.2 | 8.194 | 1.138 / 0.01497 |
| fs_typ/1.200V/27C | 0.248 | -0.2478 | 1.11 | 7.187 | -192.8 | 8.106 | 1.107 / 0.015 |
| fs_typ/1.320V/-40C | 0.308 | -0.3078 | 1.204 | 4.931 | 4.935 | 11.88 | 1.303 / -0.007128 |
| fs_typ/1.320V/125C | 0.4182 | -0.4181 | 1.148 | 4.078 | 4.078 | 10.66 | 1.294 / 0.003137 |
| fs_typ/1.320V/27C | 0.3627 | -0.3625 | 1.178 | 4.378 | 4.379 | 11.27 | 1.305 / -0.004986 |
| sf_typ/1.080V/-40C | 0.03889 | -0.03935 | 1.068 | 67.78 | -132.1 | 4.266 | 0.72 / 0.1428 |
| sf_typ/1.080V/125C | 0.1885 | -0.1883 | 1.009 | 9.587 | 9.591 | 5.729 | 0.9716 / 0.04984 |
| sf_typ/1.080V/27C | 0.1022 | -0.1026 | 1.046 | 25.91 | 26 | 4.918 | 0.8435 / 0.09022 |
| sf_typ/1.200V/-40C | 0.1841 | -0.1839 | 1.139 | 11.56 | -188.4 | 7.955 | 1.093 / 0.02507 |
| sf_typ/1.200V/125C | 0.2983 | -0.2982 | 1.084 | 5.9 | -194.1 | 8.106 | 1.163 / 0.01301 |
| sf_typ/1.200V/27C | 0.2424 | -0.2423 | 1.114 | 7.237 | -192.8 | 8.057 | 1.145 / 0.01311 |
| sf_typ/1.320V/-40C | 0.2979 | -0.2978 | 1.21 | 5.083 | 5.085 | 11.74 | 1.317 / -0.007513 |
| sf_typ/1.320V/125C | 0.3984 | -0.3984 | 1.159 | 4.24 | 4.24 | 10.53 | 1.307 / 0.00243 |
| sf_typ/1.320V/27C | 0.3488 | -0.3486 | 1.186 | 4.558 | 4.559 | 11.13 | 1.317 / -0.005549 |
| ss_wcs/1.080V/-40C | 0.002147 | -0.00196 | 1.079 | n/a | n/a | 3.28 | 0.5246 / 0.2636 |
| ss_wcs/1.080V/125C | 0.07386 | -0.07439 | 1.049 | 25.8 | 25.58 | 4.236 | 0.7239 / 0.1494 |
| ss_wcs/1.080V/27C | 0.01643 | -0.0148 | 1.073 | n/a | n/a | 3.604 | 0.6009 / 0.2413 |
| ss_wcs/1.200V/-40C | 0.05153 | -0.05252 | 1.184 | 54.31 | -145.6 | 5.754 | 0.7649 / 0.1344 |
| ss_wcs/1.200V/125C | 0.2171 | -0.2172 | 1.116 | 8.634 | 8.641 | 6.416 | 1.013 / 0.06032 |
| ss_wcs/1.200V/27C | 0.1188 | -0.1202 | 1.16 | 20.19 | 20.44 | 5.992 | 0.8756 / 0.09222 |
| ss_wcs/1.320V/-40C | 0.2474 | -0.2471 | 1.239 | 7.919 | 7.919 | 9.411 | 1.172 / 0.02212 |
| ss_wcs/1.320V/125C | 0.3589 | -0.3588 | 1.178 | 5.564 | 5.565 | 8.719 | 1.248 / 0.01977 |
| ss_wcs/1.320V/27C | 0.3096 | -0.3094 | 1.211 | 6.416 | 6.419 | 9.097 | 1.225 / 0.01678 |
| tt_typ/1.080V/-40C | 0.03583 | -0.03627 | 1.069 | 72.78 | -127 | 4.237 | 0.6844 / 0.1361 |
| tt_typ/1.080V/125C | 0.1906 | -0.1905 | 1.008 | 9.585 | 9.589 | 5.745 | 0.9479 / 0.04985 |
| tt_typ/1.080V/27C | 0.09945 | -0.09975 | 1.047 | 25.8 | 25.9 | 4.898 | 0.8096 / 0.08689 |
| tt_typ/1.200V/-40C | 0.1823 | -0.182 | 1.14 | 11.31 | 11.28 | 7.93 | 1.062 / 0.02652 |
| tt_typ/1.200V/125C | 0.306 | -0.3059 | 1.079 | 5.814 | -194.2 | 8.158 | 1.151 / 0.01397 |
| tt_typ/1.200V/27C | 0.2455 | -0.2454 | 1.112 | 7.227 | -192.8 | 8.083 | 1.127 / 0.01469 |
| tt_typ/1.320V/-40C | 0.3029 | -0.3027 | 1.207 | 5.054 | 5.057 | 11.8 | 1.309 / -0.006985 |
| tt_typ/1.320V/125C | 0.4095 | -0.4094 | 1.153 | 4.15 | 4.15 | 10.61 | 1.301 / 0.002824 |
| tt_typ/1.320V/27C | 0.3563 | -0.3562 | 1.182 | 4.481 | 4.483 | 11.2 | 1.311 / -0.005111 |

Rise/fall are the time between the fixed +-30 mV differential crossings, NOT a conforming 20-80 % figure (ngspice cannot reference an earlier `.meas` as a threshold). 'n/a' = no crossing in the window (swing under 30 mV or no edge).

### Node stress (R3: collector <= 1.32 V, reverse Vbe <= 1.0 V)

| check | worst value (V) | limit (V) | corner |
|---|---|---|---|
| vbe_rev_max_mux_a1 | -0.4430 | 1.0 | ff_bcs/1.320V/125C |
| vbe_rev_max_mux_a2 | -0.1430 | 1.0 | ff_bcs/1.320V/125C |
| vbe_rev_max_mux_b1 | -0.1434 | 1.0 | ff_bcs/1.320V/125C |
| vbe_rev_max_mux_b2 | -0.4434 | 1.0 | ff_bcs/1.320V/125C |
| vc_max_mux_outn | 1.3247 **VIOLATION** | 1.32 | ss_wcs/1.320V/-40C |
| vc_max_mux_outp | 1.3247 **VIOLATION** | 1.32 | ss_wcs/1.320V/-40C |

- nodes beyond the R3 limits in this grid: **2**

Informational Vce max per mux HBT (open-base BVCEO is 1.4 V):

- vce_max_mux_a1: 0.8876 V (ss_wcs/1.320V/-40C)
- vce_max_mux_a2: 0.9757 V (fs_typ/1.320V/-40C)
- vce_max_mux_b1: 0.9759 V (fs_typ/1.320V/-40C)
- vce_max_mux_b2: 0.8878 V (ss_wcs/1.320V/-40C)

## tx_lvl_cml2cmos (625 MHz input, period 1600 ps from the reports; 20 fF load; DR-014)

| corner | out hi (V) | out lo (V) | duty (%) | tpd LH (ps) | tpd HL (ps) | Idd (mA) |
|---|---|---|---|---|---|---|
| ff_bcs/1.080V/-40C | 1.109 | -0.02067 | n/a | 144.5 | 94.32 | 0.2829 |
| ff_bcs/1.080V/125C | 1.087 | -0.01583 | n/a | 137.4 | 85.95 | 0.3236 |
| ff_bcs/1.080V/27C | 1.102 | -0.01812 | n/a | 141 | 89.62 | 0.2984 |
| ff_bcs/1.200V/-40C | 1.221 | -0.01809 | n/a | 125.7 | 75.74 | 0.3541 |
| ff_bcs/1.200V/125C | 1.189 | -0.01567 | n/a | 126.5 | 71.53 | 0.4027 |
| ff_bcs/1.200V/27C | 1.212 | -0.01692 | n/a | 125.1 | 73.14 | 0.372 |
| ff_bcs/1.320V/-40C | 1.329 | -0.01675 | n/a | 113.7 | 62.84 | 0.4315 |
| ff_bcs/1.320V/125C | 1.278 | -0.01563 | n/a | 121.1 | 60.56 | 0.4925 |
| ff_bcs/1.320V/27C | 1.313 | -0.01641 | n/a | 115.6 | 61.22 | 0.4549 |
| fs_typ/1.080V/-40C | 1.114 | -0.02847 | n/a | 181.5 | 119.4 | 0.2446 |
| fs_typ/1.080V/125C | 1.091 | -0.01972 | n/a | 173.4 | 109.7 | 0.279 |
| fs_typ/1.080V/27C | 1.105 | -0.0239 | n/a | 178.5 | 114.6 | 0.2579 |
| fs_typ/1.200V/-40C | 1.225 | -0.02285 | n/a | 155.5 | 94.38 | 0.3088 |
| fs_typ/1.200V/125C | 1.195 | -0.01858 | n/a | 157.3 | 90 | 0.3479 |
| fs_typ/1.200V/27C | 1.216 | -0.02051 | n/a | 155.6 | 92.23 | 0.3231 |
| fs_typ/1.320V/-40C | 1.334 | -0.0196 | n/a | 138.5 | 77.32 | 0.3768 |
| fs_typ/1.320V/125C | 1.286 | -0.01796 | n/a | 150 | 75.08 | 0.4257 |
| fs_typ/1.320V/27C | 1.32 | -0.01866 | n/a | 141.8 | 76.22 | 0.395 |
| sf_typ/1.080V/-40C | 1.12 | -0.02409 | n/a | 173.5 | 124.7 | 0.2223 |
| sf_typ/1.080V/125C | 1.102 | -0.01577 | n/a | 160.1 | 111.6 | 0.2525 |
| sf_typ/1.080V/27C | 1.113 | -0.01969 | n/a | 168.2 | 117.6 | 0.2341 |
| sf_typ/1.200V/-40C | 1.233 | -0.01943 | n/a | 146.2 | 96.73 | 0.2847 |
| sf_typ/1.200V/125C | 1.214 | -0.01507 | n/a | 141.6 | 91.4 | 0.3159 |
| sf_typ/1.200V/27C | 1.226 | -0.01708 | n/a | 144.1 | 93.34 | 0.2968 |
| sf_typ/1.320V/-40C | 1.345 | -0.01678 | n/a | 128.1 | 78.83 | 0.3499 |
| sf_typ/1.320V/125C | 1.32 | -0.01473 | n/a | 129.9 | 77.22 | 0.3862 |
| sf_typ/1.320V/27C | 1.338 | -0.01567 | n/a | 128.3 | 77.32 | 0.3631 |
| ss_wcs/1.080V/-40C | 1.128 | -0.03523 | n/a | 215.5 | 152 | 0.1951 |
| ss_wcs/1.080V/125C | 1.106 | -0.02148 | n/a | 202.4 | 137.9 | 0.2202 |
| ss_wcs/1.080V/27C | 1.119 | -0.02881 | n/a | 211.5 | 144.9 | 0.2045 |
| ss_wcs/1.200V/-40C | 1.239 | -0.02708 | n/a | 179 | 116.1 | 0.252 |
| ss_wcs/1.200V/125C | 1.219 | -0.01902 | n/a | 175.9 | 111.8 | 0.277 |
| ss_wcs/1.200V/27C | 1.231 | -0.02292 | n/a | 178.5 | 113.6 | 0.2616 |
| ss_wcs/1.320V/-40C | 1.349 | -0.02147 | n/a | 155.1 | 93.65 | 0.3115 |
| ss_wcs/1.320V/125C | 1.327 | -0.01761 | n/a | 159.2 | 93.66 | 0.3384 |
| ss_wcs/1.320V/27C | 1.342 | -0.01936 | n/a | 156.8 | 93.18 | 0.3214 |
| tt_typ/1.080V/-40C | 1.118 | -0.02624 | n/a | 177.2 | 120.4 | 0.2327 |
| tt_typ/1.080V/125C | 1.098 | -0.01755 | n/a | 165.6 | 108.3 | 0.2656 |
| tt_typ/1.080V/27C | 1.11 | -0.02165 | n/a | 172.6 | 113.9 | 0.2455 |
| tt_typ/1.200V/-40C | 1.23 | -0.0211 | n/a | 150.4 | 94.32 | 0.2958 |
| tt_typ/1.200V/125C | 1.206 | -0.01661 | n/a | 148.1 | 89.06 | 0.3315 |
| tt_typ/1.200V/27C | 1.222 | -0.01861 | n/a | 149.1 | 91.19 | 0.3093 |
| tt_typ/1.320V/-40C | 1.341 | -0.01808 | n/a | 132.8 | 77.19 | 0.3621 |
| tt_typ/1.320V/125C | 1.306 | -0.01613 | n/a | 137.8 | 74.98 | 0.4056 |
| tt_typ/1.320V/27C | 1.331 | -0.017 | n/a | 134 | 75.63 | 0.378 |

Delay is from the differential input zero crossing to the output vdd/2 crossing. 'n/a' = no crossing, or no valid duty.

Duty is n/a in 45 of 45 corners: `t_high_s` / `t_period_s` came out outside 0..100 % (negative `t_high_s`). `t_high_s` pairs a `trig` and a `targ` edge that ngspice searches independently from their own `td`; here the `targ` edge it finds precedes the `trig` edge (different cycles), so the difference is not a pulse width. No same-cycle duty is measured; tpd, out hi/lo and Idd are unaffected.

## ffe_en (vbp0..2 minus vbn at each enable code; slices enabled = 0..3)

| corner | code | vbn (V) | vbp0-vbn (V) | vbp1-vbn (V) | vbp2-vbn (V) |
|---|---|---|---|---|---|
| ff_bcs/1.080V/-40C | 0 | 0.8188 | -0.4237 | -0.4237 | -0.4237 |
| ff_bcs/1.080V/-40C | 1 | 0.8742 | -6.695e-07 | -0.4383 | -0.4383 |
| ff_bcs/1.080V/-40C | 2 | 0.9164 | 1.406e-06 | 7.137e-07 | -0.4482 |
| ff_bcs/1.080V/-40C | 3 | 0.954 | 2.361e-06 | 2.361e-06 | 1.709e-06 |
| ff_bcs/1.080V/125C | 0 | 0.7327 | -0.4761 | -0.4761 | -0.4761 |
| ff_bcs/1.080V/125C | 1 | 0.7755 | -1.386e-05 | -0.4988 | -0.4988 |
| ff_bcs/1.080V/125C | 2 | 0.8164 | -1.217e-05 | -1.185e-05 | -0.5196 |
| ff_bcs/1.080V/125C | 3 | 0.8569 | -1.105e-05 | -1.105e-05 | -1.083e-05 |
| ff_bcs/1.080V/27C | 0 | 0.7812 | -0.4667 | -0.4667 | -0.4667 |
| ff_bcs/1.080V/27C | 1 | 0.832 | -1.645e-06 | -0.4873 | -0.4873 |
| ff_bcs/1.080V/27C | 2 | 0.8756 | 1.079e-06 | 2.068e-07 | -0.5037 |
| ff_bcs/1.080V/27C | 3 | 0.9164 | 2.301e-06 | 2.301e-06 | 1.475e-06 |
| ff_bcs/1.200V/-40C | 0 | 0.8638 | -0.5182 | -0.5182 | -0.5182 |
| ff_bcs/1.200V/-40C | 1 | 0.913 | 2.179e-07 | -0.5384 | -0.5384 |
| ff_bcs/1.200V/-40C | 2 | 0.9569 | 2.407e-06 | 1.704e-06 | -0.5552 |
| ff_bcs/1.200V/-40C | 3 | 0.9997 | 3.405e-06 | 3.405e-06 | 2.749e-06 |
| ff_bcs/1.200V/125C | 0 | 0.7725 | -0.5361 | -0.5361 | -0.5361 |
| ff_bcs/1.200V/125C | 1 | 0.8149 | -1.429e-05 | -0.5621 | -0.5621 |
| ff_bcs/1.200V/125C | 2 | 0.857 | -1.185e-05 | -1.235e-05 | -0.5874 |
| ff_bcs/1.200V/125C | 3 | 0.9001 | -1.078e-05 | -1.078e-05 | -1.135e-05 |
| ff_bcs/1.200V/27C | 0 | 0.8248 | -0.5432 | -0.5432 | -0.5432 |
| ff_bcs/1.200V/27C | 1 | 0.8718 | -1.353e-06 | -0.5682 | -0.5682 |
| ff_bcs/1.200V/27C | 2 | 0.9164 | 1.948e-06 | 5.823e-07 | -0.5909 |
| ff_bcs/1.200V/27C | 3 | 0.9607 | 3.181e-06 | 3.181e-06 | 1.9e-06 |
| ff_bcs/1.320V/-40C | 0 | 0.9032 | -0.5905 | -0.5905 | -0.5905 |
| ff_bcs/1.320V/-40C | 1 | 0.9502 | 1.33e-06 | -0.6151 | -0.6151 |
| ff_bcs/1.320V/-40C | 2 | 0.9962 | 3.253e-06 | 2.693e-06 | -0.6382 |
| ff_bcs/1.320V/-40C | 3 | 1.043 | 4.282e-06 | 4.282e-06 | 3.756e-06 |
| ff_bcs/1.320V/125C | 0 | 0.8103 | -0.5864 | -0.5864 | -0.5864 |
| ff_bcs/1.320V/125C | 1 | 0.8528 | -1.515e-05 | -0.6148 | -0.6148 |
| ff_bcs/1.320V/125C | 2 | 0.8963 | -1.156e-05 | -1.34e-05 | -0.6434 |
| ff_bcs/1.320V/125C | 3 | 0.9416 | -1.057e-05 | -1.057e-05 | -1.246e-05 |
| ff_bcs/1.320V/27C | 0 | 0.8641 | -0.603 | -0.603 | -0.603 |
| ff_bcs/1.320V/27C | 1 | 0.91 | -4.588e-07 | -0.631 | -0.631 |
| ff_bcs/1.320V/27C | 2 | 0.9558 | 2.711e-06 | 1.306e-06 | -0.6583 |
| ff_bcs/1.320V/27C | 3 | 1.003 | 3.914e-06 | 3.914e-06 | 2.6e-06 |
| fs_typ/1.080V/-40C | 0 | 0.8104 | -0.4404 | -0.4404 | -0.4404 |
| fs_typ/1.080V/-40C | 1 | 0.8711 | -5.842e-07 | -0.4569 | -0.4569 |
| fs_typ/1.080V/-40C | 2 | 0.9167 | 1.365e-06 | 7.765e-07 | -0.4678 |
| fs_typ/1.080V/-40C | 3 | 0.9571 | 2.375e-06 | 2.375e-06 | 1.817e-06 |
| fs_typ/1.080V/125C | 0 | 0.7286 | -0.4955 | -0.4955 | -0.4955 |
| fs_typ/1.080V/125C | 1 | 0.7739 | -7.827e-06 | -0.521 | -0.521 |
| fs_typ/1.080V/125C | 2 | 0.8172 | -6.652e-06 | -5.715e-06 | -0.5444 |
| fs_typ/1.080V/125C | 3 | 0.8603 | -5.319e-06 | -5.319e-06 | -4.538e-06 |
| fs_typ/1.080V/27C | 0 | 0.7742 | -0.4853 | -0.4853 | -0.4853 |
| fs_typ/1.080V/27C | 1 | 0.8293 | -9.675e-07 | -0.509 | -0.509 |
| fs_typ/1.080V/27C | 2 | 0.876 | 1.225e-06 | 7.55e-07 | -0.5275 |
| fs_typ/1.080V/27C | 3 | 0.9197 | 2.511e-06 | 2.511e-06 | 2.008e-06 |
| fs_typ/1.200V/-40C | 0 | 0.8562 | -0.5413 | -0.5413 | -0.5413 |
| fs_typ/1.200V/-40C | 1 | 0.9102 | -1.592e-07 | -0.565 | -0.565 |
| fs_typ/1.200V/-40C | 2 | 0.9579 | 2.384e-06 | 1.416e-06 | -0.5844 |
| fs_typ/1.200V/-40C | 3 | 1.004 | 3.483e-06 | 3.483e-06 | 2.575e-06 |
| fs_typ/1.200V/125C | 0 | 0.7693 | -0.5578 | -0.5578 | -0.5578 |
| fs_typ/1.200V/125C | 1 | 0.8138 | -7.594e-06 | -0.5867 | -0.5867 |
| fs_typ/1.200V/125C | 2 | 0.8584 | -6.147e-06 | -5.551e-06 | -0.6151 |
| fs_typ/1.200V/125C | 3 | 0.9043 | -4.831e-06 | -4.831e-06 | -4.41e-06 |
| fs_typ/1.200V/27C | 0 | 0.8192 | -0.566 | -0.566 | -0.566 |
| fs_typ/1.200V/27C | 1 | 0.8697 | -1.084e-06 | -0.5945 | -0.5945 |
| fs_typ/1.200V/27C | 2 | 0.9174 | 2.119e-06 | 7.859e-07 | -0.6205 |
| fs_typ/1.200V/27C | 3 | 0.9651 | 3.446e-06 | 3.446e-06 | 2.108e-06 |
| fs_typ/1.320V/-40C | 0 | 0.8974 | -0.6175 | -0.6175 | -0.6175 |
| fs_typ/1.320V/-40C | 1 | 0.9482 | 9.098e-07 | -0.646 | -0.646 |
| fs_typ/1.320V/-40C | 2 | 0.9982 | 3.253e-06 | 2.415e-06 | -0.6728 |
| fs_typ/1.320V/-40C | 3 | 1.049 | 4.422e-06 | 4.422e-06 | 3.646e-06 |
| fs_typ/1.320V/125C | 0 | 0.8077 | -0.6096 | -0.6096 | -0.6096 |
| fs_typ/1.320V/125C | 1 | 0.8523 | -7.853e-06 | -0.641 | -0.641 |
| fs_typ/1.320V/125C | 2 | 0.8983 | -5.676e-06 | -6e-06 | -0.6729 |
| fs_typ/1.320V/125C | 3 | 0.9465 | -4.42e-06 | -4.42e-06 | -4.919e-06 |
| fs_typ/1.320V/27C | 0 | 0.8598 | -0.6282 | -0.6282 | -0.6282 |
| fs_typ/1.320V/27C | 1 | 0.9086 | -4.798e-07 | -0.6599 | -0.6599 |
| fs_typ/1.320V/27C | 2 | 0.9577 | 2.905e-06 | 1.297e-06 | -0.691 |
| fs_typ/1.320V/27C | 3 | 1.009 | 4.228e-06 | 4.228e-06 | 2.63e-06 |
| sf_typ/1.080V/-40C | 0 | 0.8397 | -0.3825 | -0.3825 | -0.3825 |
| sf_typ/1.080V/-40C | 1 | 0.8862 | 3.065e-07 | -0.3892 | -0.3892 |
| sf_typ/1.080V/-40C | 2 | 0.9233 | 1.395e-06 | 1.399e-06 | -0.394 |
| sf_typ/1.080V/-40C | 3 | 0.957 | 2.116e-06 | 2.116e-06 | 2.112e-06 |
| sf_typ/1.080V/125C | 0 | 0.7372 | -0.469 | -0.469 | -0.469 |
| sf_typ/1.080V/125C | 1 | 0.7799 | -1.551e-06 | -0.4879 | -0.4879 |
| sf_typ/1.080V/125C | 2 | 0.8205 | -4.309e-07 | 7.94e-07 | -0.5047 |
| sf_typ/1.080V/125C | 3 | 0.8603 | 9.811e-07 | 9.811e-07 | 2.1e-06 |
| sf_typ/1.080V/27C | 0 | 0.7928 | -0.4414 | -0.4414 | -0.4414 |
| sf_typ/1.080V/27C | 1 | 0.8405 | 2.61e-08 | -0.4541 | -0.4541 |
| sf_typ/1.080V/27C | 2 | 0.8815 | 1.347e-06 | 1.631e-06 | -0.4637 |
| sf_typ/1.080V/27C | 3 | 0.9196 | 2.39e-06 | 2.39e-06 | 2.625e-06 |
| sf_typ/1.200V/-40C | 0 | 0.8721 | -0.4987 | -0.4987 | -0.4987 |
| sf_typ/1.200V/-40C | 1 | 0.9199 | 3.308e-07 | -0.5122 | -0.5122 |
| sf_typ/1.200V/-40C | 2 | 0.9629 | 2.379e-06 | 1.62e-06 | -0.5231 |
| sf_typ/1.200V/-40C | 3 | 1.004 | 3.224e-06 | 3.224e-06 | 2.485e-06 |
| sf_typ/1.200V/125C | 0 | 0.7738 | -0.5415 | -0.5415 | -0.5415 |
| sf_typ/1.200V/125C | 1 | 0.8171 | -5.537e-07 | -0.5665 | -0.5665 |
| sf_typ/1.200V/125C | 2 | 0.8603 | 2.913e-07 | 1.694e-06 | -0.5903 |
| sf_typ/1.200V/125C | 3 | 0.9042 | 1.743e-06 | 1.743e-06 | 2.982e-06 |
| sf_typ/1.200V/27C | 0 | 0.8282 | -0.5383 | -0.5383 | -0.5383 |
| sf_typ/1.200V/27C | 1 | 0.8759 | 3.076e-07 | -0.5593 | -0.5593 |
| sf_typ/1.200V/27C | 2 | 0.9208 | 2.234e-06 | 1.976e-06 | -0.5775 |
| sf_typ/1.200V/27C | 3 | 0.9651 | 3.386e-06 | 3.386e-06 | 3.064e-06 |
| sf_typ/1.320V/-40C | 0 | 0.9055 | -0.5899 | -0.5899 | -0.5899 |
| sf_typ/1.320V/-40C | 1 | 0.954 | 8.303e-07 | -0.6112 | -0.6112 |
| sf_typ/1.320V/-40C | 2 | 1.001 | 3.253e-06 | 2.146e-06 | -0.6304 |
| sf_typ/1.320V/-40C | 3 | 1.049 | 4.229e-06 | 4.229e-06 | 3.17e-06 |
| sf_typ/1.320V/125C | 0 | 0.8102 | -0.5996 | -0.5996 | -0.5996 |
| sf_typ/1.320V/125C | 1 | 0.8543 | 4.684e-07 | -0.6285 | -0.6285 |
| sf_typ/1.320V/125C | 2 | 0.8994 | 9.694e-07 | 2.492e-06 | -0.6575 |
| sf_typ/1.320V/125C | 3 | 0.9465 | 2.403e-06 | 2.403e-06 | 3.708e-06 |
| sf_typ/1.320V/27C | 0 | 0.8644 | -0.6114 | -0.6114 | -0.6114 |
| sf_typ/1.320V/27C | 1 | 0.9121 | 3.705e-07 | -0.6385 | -0.6385 |
| sf_typ/1.320V/27C | 2 | 0.9597 | 3.026e-06 | 2.001e-06 | -0.6643 |
| sf_typ/1.320V/27C | 3 | 1.009 | 4.234e-06 | 4.234e-06 | 3.168e-06 |
| ss_wcs/1.080V/-40C | 0 | 0.8371 | -0.3902 | -0.3902 | -0.3902 |
| ss_wcs/1.080V/-40C | 1 | 0.8866 | 7.014e-07 | -0.3971 | -0.3971 |
| ss_wcs/1.080V/-40C | 2 | 0.9255 | 1.356e-06 | 1.751e-06 | -0.4019 |
| ss_wcs/1.080V/-40C | 3 | 0.9607 | 2.081e-06 | 2.081e-06 | 2.453e-06 |
| ss_wcs/1.080V/125C | 0 | 0.7368 | -0.4809 | -0.4809 | -0.4809 |
| ss_wcs/1.080V/125C | 1 | 0.7815 | -4.231e-07 | -0.5009 | -0.5009 |
| ss_wcs/1.080V/125C | 2 | 0.8238 | 4.737e-07 | 1.925e-06 | -0.5184 |
| ss_wcs/1.080V/125C | 3 | 0.8652 | 1.903e-06 | 1.903e-06 | 3.283e-06 |
| ss_wcs/1.080V/27C | 0 | 0.791 | -0.4504 | -0.4504 | -0.4504 |
| ss_wcs/1.080V/27C | 1 | 0.8414 | 5.867e-07 | -0.4635 | -0.4635 |
| ss_wcs/1.080V/27C | 2 | 0.8841 | 1.356e-06 | 2.129e-06 | -0.4731 |
| ss_wcs/1.080V/27C | 3 | 0.9238 | 2.391e-06 | 2.391e-06 | 3.105e-06 |
| ss_wcs/1.200V/-40C | 0 | 0.8686 | -0.5134 | -0.5134 | -0.5134 |
| ss_wcs/1.200V/-40C | 1 | 0.9199 | 7.683e-07 | -0.5279 | -0.5279 |
| ss_wcs/1.200V/-40C | 2 | 0.9653 | 2.342e-06 | 2.011e-06 | -0.5392 |
| ss_wcs/1.200V/-40C | 3 | 1.009 | 3.22e-06 | 3.22e-06 | 2.872e-06 |
| ss_wcs/1.200V/125C | 0 | 0.7737 | -0.5567 | -0.5567 | -0.5567 |
| ss_wcs/1.200V/125C | 1 | 0.8189 | 7.596e-07 | -0.5835 | -0.5835 |
| ss_wcs/1.200V/125C | 2 | 0.8639 | 1.226e-06 | 3.046e-06 | -0.6091 |
| ss_wcs/1.200V/125C | 3 | 0.9098 | 2.721e-06 | 2.721e-06 | 4.409e-06 |
| ss_wcs/1.200V/27C | 0 | 0.8261 | -0.5531 | -0.5531 | -0.5531 |
| ss_wcs/1.200V/27C | 1 | 0.8764 | 1.076e-06 | -0.5757 | -0.5757 |
| ss_wcs/1.200V/27C | 2 | 0.9236 | 2.248e-06 | 2.687e-06 | -0.595 |
| ss_wcs/1.200V/27C | 3 | 0.9702 | 3.424e-06 | 3.424e-06 | 3.747e-06 |
| ss_wcs/1.320V/-40C | 0 | 0.9025 | -0.6089 | -0.6089 | -0.6089 |
| ss_wcs/1.320V/-40C | 1 | 0.9541 | 9.912e-07 | -0.6323 | -0.6323 |
| ss_wcs/1.320V/-40C | 2 | 1.005 | 3.22e-06 | 2.296e-06 | -0.6532 |
| ss_wcs/1.320V/-40C | 3 | 1.055 | 4.266e-06 | 4.266e-06 | 3.313e-06 |
| ss_wcs/1.320V/125C | 0 | 0.8106 | -0.6165 | -0.6165 | -0.6165 |
| ss_wcs/1.320V/125C | 1 | 0.8564 | 2.199e-06 | -0.6476 | -0.6476 |
| ss_wcs/1.320V/125C | 2 | 0.9034 | 1.933e-06 | 4.292e-06 | -0.6787 |
| ss_wcs/1.320V/125C | 3 | 0.9527 | 3.427e-06 | 3.427e-06 | 5.6e-06 |
| ss_wcs/1.320V/27C | 0 | 0.863 | -0.6291 | -0.6291 | -0.6291 |
| ss_wcs/1.320V/27C | 1 | 0.913 | 1.62e-06 | -0.6585 | -0.6585 |
| ss_wcs/1.320V/27C | 2 | 0.963 | 3.043e-06 | 3.187e-06 | -0.6865 |
| ss_wcs/1.320V/27C | 3 | 1.015 | 4.303e-06 | 4.303e-06 | 4.335e-06 |
| tt_typ/1.080V/-40C | 0 | 0.8248 | -0.4132 | -0.4132 | -0.4132 |
| tt_typ/1.080V/-40C | 1 | 0.8787 | -1.823e-07 | -0.4239 | -0.4239 |
| tt_typ/1.080V/-40C | 2 | 0.92 | 1.393e-06 | 1.054e-06 | -0.4312 |
| tt_typ/1.080V/-40C | 3 | 0.9571 | 2.253e-06 | 2.253e-06 | 1.923e-06 |
| tt_typ/1.080V/125C | 0 | 0.7321 | -0.485 | -0.485 | -0.485 |
| tt_typ/1.080V/125C | 1 | 0.7763 | -3.987e-06 | -0.5077 | -0.5077 |
| tt_typ/1.080V/125C | 2 | 0.8186 | -2.809e-06 | -1.731e-06 | -0.5283 |
| tt_typ/1.080V/125C | 3 | 0.8603 | -1.397e-06 | -1.397e-06 | -4.585e-07 |
| tt_typ/1.080V/27C | 0 | 0.7823 | -0.4668 | -0.4668 | -0.4668 |
| tt_typ/1.080V/27C | 1 | 0.8342 | -4.43e-07 | -0.4851 | -0.4851 |
| tt_typ/1.080V/27C | 2 | 0.8784 | 1.313e-06 | 1.245e-06 | -0.4991 |
| tt_typ/1.080V/27C | 3 | 0.9196 | 2.487e-06 | 2.487e-06 | 2.379e-06 |
| tt_typ/1.200V/-40C | 0 | 0.8632 | -0.5232 | -0.5232 | -0.5232 |
| tt_typ/1.200V/-40C | 1 | 0.9145 | -2.875e-08 | -0.5419 | -0.5419 |
| tt_typ/1.200V/-40C | 2 | 0.9601 | 2.39e-06 | 1.424e-06 | -0.5571 |
| tt_typ/1.200V/-40C | 3 | 1.004 | 3.372e-06 | 3.372e-06 | 2.448e-06 |
| tt_typ/1.200V/125C | 0 | 0.7709 | -0.5519 | -0.5519 | -0.5519 |
| tt_typ/1.200V/125C | 1 | 0.815 | -3.286e-06 | -0.5793 | -0.5793 |
| tt_typ/1.200V/125C | 2 | 0.8591 | -2.171e-06 | -1.121e-06 | -0.606 |
| tt_typ/1.200V/125C | 3 | 0.9043 | -7.47e-07 | -7.47e-07 | 1.191e-07 |
| tt_typ/1.200V/27C | 0 | 0.8228 | -0.5553 | -0.5553 | -0.5553 |
| tt_typ/1.200V/27C | 1 | 0.8721 | -5.121e-07 | -0.5807 | -0.5807 |
| tt_typ/1.200V/27C | 2 | 0.9187 | 2.2e-06 | 1.276e-06 | -0.6033 |
| tt_typ/1.200V/27C | 3 | 0.9651 | 3.457e-06 | 3.457e-06 | 2.494e-06 |
| tt_typ/1.320V/-40C | 0 | 0.9005 | -0.6068 | -0.6068 | -0.6068 |
| tt_typ/1.320V/-40C | 1 | 0.9505 | 8.68e-07 | -0.6323 | -0.6323 |
| tt_typ/1.320V/-40C | 2 | 0.9995 | 3.258e-06 | 2.311e-06 | -0.6559 |
| tt_typ/1.320V/-40C | 3 | 1.049 | 4.348e-06 | 4.348e-06 | 3.46e-06 |
| tt_typ/1.320V/125C | 0 | 0.8084 | -0.6066 | -0.6066 | -0.6066 |
| tt_typ/1.320V/125C | 1 | 0.8529 | -2.885e-06 | -0.6372 | -0.6372 |
| tt_typ/1.320V/125C | 2 | 0.8986 | -1.573e-06 | -9.203e-07 | -0.668 |
| tt_typ/1.320V/125C | 3 | 0.9465 | -1.898e-07 | -1.898e-07 | 2.573e-07 |
| tt_typ/1.320V/27C | 0 | 0.8614 | -0.6225 | -0.6225 | -0.6225 |
| tt_typ/1.320V/27C | 1 | 0.9098 | -2.121e-07 | -0.6525 | -0.6525 |
| tt_typ/1.320V/27C | 2 | 0.9584 | 2.989e-06 | 1.517e-06 | -0.6816 |
| tt_typ/1.320V/27C | 3 | 1.009 | 4.272e-06 | 4.272e-06 | 2.792e-06 |

An enabled slice has vbp = vbn (difference near 0); a disabled one is pulled low through the 1 kohm series resistor. vbp is unloaded.

## Corners and what is simulated

- Process pairing (MOS / HBT / CAP / RES sections ganged): tt/typ, ff/bcs, ss/wcs, and fs and sf both with the typical HBT/CAP/RES (no HBT skew exists for them), x supply 1.08/1.2/1.32 V x -40/27/125 C = 45 corners per cell. Mismatch/Monte Carlo is not run.
- MOS is PSP103 and the PDK `rsil`/`rppd` are the real `r3_cmc` models, loaded via `osdi_preload` as in `sim/smoke/`. No behavioural resistor is used in these benches (the six HBT-bench decks still use the stand-in).
- Inputs are ideal sources: a 0.4 V-swing 5 GHz clock (an assumption, not a spec value) and 300 mV vdd-referenced CML levels. Loads are lumped (predriver input, 20 fF). Resistor current-density limits are not checked.

## Erratum (2026-12-01, issue #325, PR #329)

The `design/tx/netlists/mux2to1_cml.spice` sha256 under "Pins and inputs"
above, `612cb14e2bb4526e87ed79c5799034d8993f7c936f58c00f38fc622c92a22adc`,
is the **pre-`bad094e`** revision of that netlist. Commit `bad094e`
(2026-11-23, *fix(tx): return predriver and mux loads through a series
resistor below the rail*; PR #270, merge `deee856`, 2026-11-30) changed the
mux output load, and the change is substantive, not a comment edit: `XRLp` and
`XRLn` (`w=8u l=114.3u`) returned straight to `vdd`; they now return through a
shared series resistor `XRSm` (`w=8u l=9.143u`) to a new node `vlm` below the
rail. The only other changed line is the `** sch_path:` header comment.

    -XRLp vdd outp vss rsil w=8u l=114.3u m=1 b=0
    -XRLn vdd outn vss rsil w=8u l=114.3u m=1 b=0
    +XRSm vdd vlm vss rsil w=8u l=9.143u m=1 b=0
    +XRLp vlm outp vss rsil w=8u l=114.3u m=1 b=0
    +XRLn vlm outn vss rsil w=8u l=114.3u m=1 b=0

Cited -> committed (`main` at `6c9a956`):

- `design/tx/netlists/mux2to1_cml.spice`: `612cb14e2bb4526e87ed79c5799034d8993f7c936f58c00f38fc622c92a22adc` -> `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f`

`bad094e` is the last commit to touch the netlist. The only record at the
committed hash is `records/20261123-211956-ee22e3c-vce/` (committed in
`bad094e` itself). The citation above is left as recorded.

This record's mux figures were taken against the old load (the sizing bench
`tx_mos_mux2to1_cml.sp` inlines its own copy of the cell, byte-identical to
the netlist at the cited hash). Per figure:

- **Output swing** (the `out max` / `out min` / `cm` / `rise` / `fall` /
  `Idd` / `sq_a` table above; 36/45 corners pass, 7 fail, 2 error): **not
  superseded.** `records/20261123-211956-ee22e3c-vce/` is a per-device Vce
  record and reports no output swing, so these remain the only recorded mux
  swing figures, and they describe the pre-`bad094e` load (a direct return to
  `vdd`), not the committed one. No record at the committed netlist reports
  mux output swing. Re-running the sizing bench is a decision for the DR-015
  owner (#308), not taken here.
- **Collector node and per-HBT stress** (`vc_max_mux_outn` / `vc_max_mux_outp`
  1.3247 V **VIOLATION** at `ss_wcs/1.320V/-40C`; the four `vbe_rev_max_mux_*`
  and four `vce_max_mux_*` values; "nodes beyond the R3 limits: 2"):
  **superseded by `records/20261123-211956-ee22e3c-vce/`.** At the committed
  netlist the mux collector nodes peak at 1.3185 V (`outn`) and 1.3184 V
  (`outp`), both at `ss_wcs/1.320V/-40C` and both under the 1.32 V limit; Vce
  max is 0.8834 / 0.9489 / 0.9491 / 0.8837 V and reverse Vbe max is
  -0.4440 / -0.1440 / -0.1443 / -0.4443 V for `qa1` / `qa2` / `qb1` / `qb2`;
  43/45 corners pass, 0 fail, 2 error (the same two `ss_wcs/1.080V` rise-time
  errors). The superseding run is not a netlist-only A/B: its bench deck is
  `e358b401aeb438ea9e4913d7faebb001db145887919cc170f9f13ea1ffb8f639` against
  this record's `d2fb5ffc8337849ed1fb2d95228b30c09ac5878006eb8035aa1e36d9ffe37ba0`
  (changed in the same commit: its inlined mux gained the same `XRSm`, its
  inlined predriver a series `XRS`). The clock swing is the bench's assumed
  0.4 V in both runs.

Nothing was re-simulated and no number in this record changes. The original
text above is unchanged.

## Erratum (2026-12-27, issue #336, PR #491, commit 5689840b)

The `design/tx/netlists/mux2to1_cml.spice` sha256 `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f` and the `sim/tx/tx_mos_mux2to1_cml.sp` sha256 `e358b401aeb438ea9e4913d7faebb001db145887919cc170f9f13ea1ffb8f639` in the preceding erratum identify the **later 8 µm series-return circuit**. Both second-inverter NMOS devices of `mux2to1_cml` were `w=8u` in the original and later November circuits. Commit `5689840b` (2026-12-27, *fix(tx): adopt the 6 µm second-inverter NMOS in the mux cell*; issue #336, the operator ruling of 2026-12-03 on DR-015) narrows `XMN2a` and `XMN2b` to 6 µm. The change is substantive, not a comment edit; no other device changes. The only other changed lines are header comments (a new `** klt-netlist-inputs:` line and the `** sch_path:` / `** sym_path:` paths).

    -XMN2a sqa mida vss vss sg13_lv_nmos w=8u l=0.13u ng=2 m=1
    +XMN2a sqa mida vss vss sg13_lv_nmos w=6u l=0.13u ng=2 m=1
    -XMN2b sqb midb vss vss sg13_lv_nmos w=8u l=0.13u ng=2 m=1
    +XMN2b sqb midb vss vss sg13_lv_nmos w=6u l=0.13u ng=2 m=1

Cited -> committed (`5689840b`):

- `design/tx/netlists/mux2to1_cml.spice`: `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f` -> `3086fc3d18fdcf8fa09bb2b35304fe4a7d45d29120b23113d71149c630eddd5e`
- `sim/tx/tx_mos_mux2to1_cml.sp`: `e358b401aeb438ea9e4913d7faebb001db145887919cc170f9f13ea1ffb8f639` -> `7e93ec589aafe11a67d77cf2d41a6556f2f5bb1e1d688bd24edcb789aa01b9de`

This record's `mux2to1_cml` figures (output swing, rise and fall, `Idd`, `sq_a`, the collector and per-HBT stress cards) come from the 8 µm deck `d2fb5ffc8337849ed1fb2d95228b30c09ac5878006eb8035aa1e36d9ffe37ba0`. Its mux load resistors `XRLp` and `XRLn` return directly to `vdd`. The 1.3247 V collector violation at `ss_wcs/1.320V/-40C` belongs to that circuit. The later 8 µm deck (`e358b401…`) added the shared 8 Ω `XRSm` between `vdd` and the mux load return `vlm`, and the predriver gained its series `XRS`. The 8 µm control and 6 µm cell in the subsequent width comparison both use those series resistors.

The 6 µm cell's switching, output swing and R3 stress at 0.400 Vpp per clock input are recorded in `records/20261227-162959-0ad7e272-mux-w6-pvt/` (`w6`): all 20 settled cycles reached ±33 mV at all 45 corners. Over 6–10 ns the collector, reverse-Vbe and Vce maxima stayed within 1.32 V, 1.0 V and 1.4 V, respectively. Its `w6.sp` mux subcircuit and load are byte-identical to the committed netlist: `python3 -I sim/tx/mux_cold.py <dir> control` at `5689840b` emits that deck. That record is the run of the adopted cell at the new bytes. The `tx_lvl_cml2cmos` and `ffe_en` figures are unaffected; those cells did not change.

Nothing in this record was re-simulated and no number in it changes. The original text is left as recorded.

## Erratum (2026-12-31, issue #520)

Issue #520 widens the first squarer inverter of `mux2to1_cml` (`XMP1a`/`XMP1b` 8 to 12 µm, `XMN1a`/`XMN1b` 4 to 6 µm), so the following pinned inputs changed. The change is substantive.

- `design/tx/netlists/mux2to1_cml.spice`: `3086fc3d18fdcf8fa09bb2b35304fe4a7d45d29120b23113d71149c630eddd5e` -> `b3642d0421fc2cd406e0d3da4fb4b4382678f87d8e8e5e651afb8fa7eee55da6`
- `sim/tx/tx_mos_mux2to1_cml.sp`: `7e93ec589aafe11a67d77cf2d41a6556f2f5bb1e1d688bd24edcb789aa01b9de` -> `ec581e106ec32770940848d15cb248b4ad1c8b77b21033e5e5ed3601615a6a00`

The figures in this record describe the cell and files as they were at its cited hashes. Nothing here was re-simulated and the original text is unchanged. Evidence for the current cell at 0.400 Vpp is in `sim/tx/records/20261231-074500-30b4148a-mux-inv1/`.

## Erratum (2027-01-01, issue #338, PR #524)

- `sim/tx/tx_mos_mux2to1_cml.request.json`
  - Cited SHA-256 at `470a7178`
    `db5f3400639d5d17a914887a4ab5b23504e6680b17f1a185efe63f07e39adcf8`
  - SHA-256 at `8e788157`
    `25d63c41c0f9f7deb09b31c8384ee47b801d1cd65322a16969b5b8782a7c2e45`

The archived klt report lists `limits: null` for all four `vce_max_mux_*`
measurements. The mux Vce values above were informational.

With PR #524, klt enforces a 1.4 V maximum Vce on each mux HBT over
6–10 ns. The archived results and statuses still describe the cited inputs.
The [range study](../20270101-054000-470a7178-mux-r3-range/record.md)
reports the new runs.
