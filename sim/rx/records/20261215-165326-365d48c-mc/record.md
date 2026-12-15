# RX R3 collector-ceiling margins under per-resistor mismatch

Simulated, never measured. Two `klt sim` Monte Carlo campaigns re-run the `latch_regen` and `ctle_tran` benches with every resistor of `ctle`, `latch_cml` and `clk_buf_quad` the drawn PDK `rsil`/`rppd` device (`r3_cmc` OSDI) under the `cornerRES.lib` `res_<idx>_mismatch` section ganged to the HBT / CAP / DIO index. Each instance draws its own local mismatch (`smm_rsh` 1.2 % for `rsil`, 1.5 % for `rppd`; `smm_w` = `smm_l` = 0.01 um; Pelgrom-scaled by 1/sqrt(L*W)), independent per device. The models also carry the sheet corner and the temperature coefficient the ideal `res` lines of the 27-corner study had none of. HBT, CAP and DIO sections stay plain: HBT mismatch is **not** in this campaign. [Design decision](../../../../spec/decisions/DR-018-rx-collector-ceiling-at-plus-10pct-supply.md)

## Verdict

- **Latch: R3 is not met at its binding corner on the implemented resistors.** At hbt_bcs/1.320 V/125 C `latch_xl_qs1_vc_max` (the `qn` node) has mean 1.31841 V, sigma 0.96 mV, max 1.32030 V over 100 samples; **3 of 100 samples exceed 1.320 V** (`qs1` and `qh1` share the `qn` node), and mean + 3 sigma is **1.32128 V** (1.28 mV over the ceiling). The ideal-resistor study recorded 1.31076 V here (9.24 mV margin). The per-resistor mismatch contributes a sigma of under 1 mV; most of the loss is systematic: the physical models move the mean by +7.65 mV.
- **Latch at the other 1.320 V corners that simulated**: mean + 3 sigma stays under 1.320 V (hbt_typ/125 C 1.31792 V, hbt_wcs/125 C 1.31222 V; 27 C corners at most 1.29072 V).
- **Clock buffer: bounded only at 27 C and 125 C.** At 1.320 V / -40 C, ngspice aborted in 279 of 300 samples (`timestep_too_small` at start-up, with `singular_matrix` at an `r3_cmc` `dt` node), including 79 of 100 at hbt_wcs. The stage 1 and 2 margins at their ideal-study binding corners (hbt_wcs/-40 C and hbt_bcs/-40 C, respectively) are **still unbounded**. Across corners with converged samples, the largest mean + 3 sigma is 1.30873 V (stage 2, hbt_wcs/1.320V/-40C, 21 samples).
- **Latch regeneration missed the 100 ps decision-level limit in 6 samples.** 2 at hbt_bcs/1.200V/-40C (up to 498.661 ps), and 4 at hbt_wcs/1.080V/125C (up to 100.880 ps). [Sample timings](#regeneration)
- **Driven CTLE at +10 % supply: R3 holds on the resistor axis.** 898 of 900 samples keep every collector at or under 1.320 V; the worst is 1.31673 V (hbt_wcs/1.320V/-40C/mc57), and the largest mean + 3 sigma is 1.31685 V at hbt_wcs/1.320V/-40C (`ctle_hi_c7_xdh7_spa2_vc_max`, 3.15 mV margin). The ideal-resistor study recorded 1.31451 V (5.49 mV margin). The rail-returned 60 ohm loads are left as they are on this evidence; HBT mismatch is not covered, and the margin is 3 mV.
- **Vce and reverse Vbe**: no sample approaches either limit (tables below).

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

Both runs: 100 samples per corner, seed 20261215, `vary: mismatch`, `seed_scope: point`, quantiles [1.0, 5.0, 50.0, 95.0, 99.0]; `r3_cmc.osdi` runner-resolved from the fleet image; the staged model libraries include `resistors_mod_mismatch.lib` (sha256 `f0aa7d90...`). Bench commit `365d48c` (generator `sim/rx/tools/gen_requests.py`); decks and requests `sim/rx/latch_regen_mc.sp` / `ctle_tran_mc.sp`.

`klt`'s `family_mismatch` report classifies the `rsil`/`rppd` X-calls as `other` (`active: null`): it has no curated entry for the sg13g2 resistor subcircuits. That the resistor mismatch was sampled is shown by the data: every stress row has a non-zero per-corner `stddev` (for example 0.96 mV on `latch_xl_qs1_vc_max` at hbt_bcs/1.320 V/125 C) while the HBT and CAP sections are plain. The two-sample debug probe on this host (1 corner, `--backend local`) moved `latch_xl_qs1_vc_max` by 6.5 mV between samples under the same sections. [Upstream `family_mismatch` issue](https://github.com/2AMLogic/klayout-tools/issues/9479)

## Latch and clock buffer: `latch_regen_mc`, 27 corners x 100 samples

Status `error`: 2700 units, 2412 pass, 9 fail, 279 errored. Mean, sigma, mean + 3 sigma and max are over the valid samples of each corner; a device family's row is its worst device. n/err counts device-rows over the family's devices.

| Corner | Latch mean (V) | sigma (mV) | mean+3sigma (V) | max (V) | over 1.32 V | Latch n/err | Clock 1 mean+3sigma / max (V) | Clock 2 mean+3sigma / max (V) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| hbt_typ/1.080V/-40C | 1.07581 | 0.28 | 1.07665 | 1.07733 | 0 | 600/0 | 1.07797 (400/0) / 1.07794 | 1.07084 (400/0) / 1.07081 |
| hbt_typ/1.080V/27C | 1.04864 | 3.10 | 1.05795 | 1.05646 | 0 | 600/0 | 1.07350 (400/0) / 1.07347 | 1.06954 (400/0) / 1.06937 |
| hbt_typ/1.080V/125C | 0.99728 | 2.60 | 1.00509 | 1.00529 | 0 | 600/0 | 1.06680 (400/0) / 1.06667 | 1.06680 (400/0) / 1.06676 |
| hbt_typ/1.200V/-40C | 1.19142 | 0.97 | 1.19434 | 1.19454 | 0 | 600/0 | 1.19163 (400/0) / 1.19145 | 1.18905 (400/0) / 1.18901 |
| hbt_typ/1.200V/27C | 1.14518 | 4.94 | 1.15998 | 1.15681 | 0 | 600/0 | 1.18599 (400/0) / 1.18538 | 1.18732 (400/0) / 1.18715 |
| hbt_typ/1.200V/125C | 1.17044 | 2.41 | 1.17767 | 1.17602 | 0 | 600/0 | 1.17887 (400/0) / 1.17878 | 1.18540 (400/0) / 1.18522 |
| hbt_typ/1.320V/-40C | n/s | n/s | n/s | n/s | n/s | 0/600 | not simulated (0/400) / n/s | not simulated (0/400) / n/s |
| hbt_typ/1.320V/27C | 1.27266 | 3.14 | 1.28207 | 1.28005 | 0 | 600/0 | 1.29578 (400/0) / 1.29499 | 1.30694 (400/0) / 1.30668 |
| hbt_typ/1.320V/125C | 1.31463 | 1.09 | 1.31792 | 1.31676 | 0 | 600/0 | 1.28647 (400/0) / 1.28599 | 1.30530 (400/0) / 1.30518 |
| hbt_bcs/1.080V/-40C | 1.07777 | 0.70 | 1.07987 | 1.07932 | 0 | 600/0 | 1.07725 (400/0) / 1.07726 | 1.07059 (400/0) / 1.07046 |
| hbt_bcs/1.080V/27C | 1.05567 | 3.17 | 1.06518 | 1.06096 | 0 | 600/0 | 1.07269 (400/0) / 1.07269 | 1.06871 (400/0) / 1.06860 |
| hbt_bcs/1.080V/125C | 1.00922 | 2.50 | 1.01672 | 1.01579 | 0 | 600/0 | 1.06562 (400/0) / 1.06542 | 1.06547 (400/0) / 1.06541 |
| hbt_bcs/1.200V/-40C | 1.19641 | 1.48 | 1.20087 | 1.19988 | 0 | 600/0 | 1.18949 (400/0) / 1.18925 | 1.18836 (400/0) / 1.18824 |
| hbt_bcs/1.200V/27C | 1.14956 | 5.17 | 1.16507 | 1.16054 | 0 | 600/0 | 1.18385 (400/0) / 1.18362 | 1.18628 (400/0) / 1.18619 |
| hbt_bcs/1.200V/125C | 1.18007 | 1.86 | 1.18564 | 1.18419 | 0 | 600/0 | 1.17765 (400/0) / 1.17754 | 1.18396 (400/0) / 1.18399 |
| hbt_bcs/1.320V/-40C | n/s | n/s | n/s | n/s | n/s | 0/600 | not simulated (0/400) / n/s | not simulated (0/400) / n/s |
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

`not simulated (n/err)`: every sample of that corner aborted in ngspice before producing a measurement (`timestep_too_small`; `singular_matrix` naming an `r3_cmc` `dt` node, for example `xclk.xrlq1b.dt`), independent of the sample, so it is a property of the physical-resistor deck at that corner, not of a draw. The 1.080 V and 1.200 V rows all simulated and sit under 1.20 V.

### Latch input common mode

The latch bench takes its data common mode from a quiescent code-7 CTLE in the same deck, so the CTLE's physical resistors move it too. At 125 C the `rsil` temperature coefficient (3100 ppm/C) lowers it against the ideal-resistor study.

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

Floor level (0.10 V): every valid sample of every corner crosses within 100 ps (largest 36.66 ps, `latch_t_regen_up_lo`). Decision level (0.25 V, `on_unreached: null`): at corners whose ideal-resistor peak |q| sits at the level, mismatch decides the sample. hbt_bcs/1.200 V/-40 C (ideal peak |q| 0.2549 V) reaches it on the rise in 44 and on the fall in 39 of 100 samples; hbt_wcs/1.080 V/125 C (ideal 0.241 V) in 13 and 28. The request's aggregate lists those as `errored` samples of the decision-level cards; they are unreached crossings, the disclosed swing limit of DR-018, now sampled.

The following simulated crossings exceeded the 100 ps decision-level limit.

| Sample | Card | Time (ps) | Margin (ps) |
|---|---|---:|---:|
| hbt_bcs/1.200V/-40C/mc81 | `latch_t_regen_up` | 498.661 | -398.661 |
| hbt_bcs/1.200V/-40C/mc93 | `latch_t_regen_up` | 498.630 | -398.630 |
| hbt_wcs/1.080V/125C/mc8 | `latch_t_regen_dn` | 100.489 | -0.489 |
| hbt_wcs/1.080V/125C/mc52 | `latch_t_regen_dn` | 100.880 | -0.880 |
| hbt_wcs/1.080V/125C/mc56 | `latch_t_regen_up` | 100.105 | -0.105 |
| hbt_wcs/1.080V/125C/mc86 | `latch_t_regen_dn` | 100.347 | -0.347 |

## Driven CTLE at +10 % supply: `ctle_tran_mc`, the 1.320 V row x 100 samples

Status `error`: 900 units, 898 pass, 0 fail, 2 errored (two `timestep_too_small` aborts at 125 C: hbt_typ/125C/mc12, hbt_bcs/125C/mc72). Where the 3-sigma window is available, the binding copy is `hi_c7` (800 mVppd, code 7), as in the ideal-resistor study.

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

Worst Vce over all devices and valid samples: 1.31163 V (`ctle_hi_c7_xdh7_qfa_vce_max`); limit 1.4 V.

Worst Reverse Vbe (signed) over all devices and valid samples: -0.43285 V (`ctle_hi_c4_xdh4_sna2_vbe_rev_max`); limit 1.0 V.

## Limits of this record

- HBT, capacitor and diode mismatch are not varied; a resistor-only bound, one axis of the PVT-full definition. Extracted resistor parasitics and the leaf's `vss` strap impedance are not in the deck.
- Incomplete convergence at the -40 C binding corners (above) means the clock-buffer stage margins stay unbounded and the latch margin at hbt_bcs/-40 C is unbounded.
- 100 samples per corner: a 3 sigma window estimated from 100 draws, not a tail probability. The three over-limit latch samples are a 3 % count at one corner, not a predicted defect rate.
- The latch bench keeps every limit of the ideal-resistor study: one latch, ideal clock, CTLE common mode, 20 fF per clock output, unloaded latch outputs. R3 is unchanged and not relaxed.
- The driven CTLE holds by 3 mV at 3 sigma on the resistor axis alone; with HBT mismatch unbuilt, this is not a closure of R3 for the stage.

## Reproduction

```sh
source scripts/env.sh && sim/rx/run_sizing.sh mc
```

Archives: `reports.tar.gz` holds both raw `klt` reports (every sample's measurements) and the latch run's `batch-complete.json` (its 47 fleet jobs); `r3-mc-summary.json` is the per-corner statistics rendered above. The latch run's first client was killed at its tool timeout after launching 37 of 47 shards; `klt sim --resume` collected those and launched the other 10, so the report is one resume (`--resume` is refused a changed fingerprint, the request and decks are the committed ones). `exit-codes.txt` keeps all three client exits; both final reports are `status: error` because units errored, which `run_sizing.sh mc` records as found (it runs the two requests in sequence, so the directory lock that refused the first latch submit here cannot arise).
