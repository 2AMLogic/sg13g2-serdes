# mux2to1_cml collector-peak numerical bound record 20261201-005047-addc0c5-mux-vc-bound

**Sizing evidence, not a spec result and not a measurement.** **Simulated, not measured.** This record bounds the numerical uncertainty of the worst mux collector peak in `records/20261123-211956-ee22e3c-vce/` (issue #272): the same deck, models and assumed clock at that record's worst corner, re-run with tighter solver tolerances, finer time steps and later measurement windows. No `spec/` row is graded and nothing in `spec/` or `design/` changes.

## Pins and inputs
- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0 (sim/pdk.json), tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`
- klt: `5dbbad05ff42265c92a6f3d2f20d1bbcd2957d49`
- bounds record `records/20261123-211956-ee22e3c-vce/` (read from its `tx_mos_mux2to1_cml.report.json`, corner `ss_wcs/1.320V/-40C`); its staged `environment.netlist_sha256` `e358b401aeb438ea9e4913d7faebb001db145887919cc170f9f13ea1ffb8f639`
- deck `tx_mos_mux2to1_cml.sp` sha256 `e358b401aeb438ea9e4913d7faebb001db145887919cc170f9f13ea1ffb8f639` (the default mux bench, not regenerated for this record)
- `tx_mosvc_mux2to1_cml_base.request.json` sha256 `3842da525a04a688e20f88e457e9c77cd5b1136f6be4adb627492e032751b2d0`
- `tx_mosvc_mux2to1_cml_tmax2p.request.json` sha256 `85946ca2a280e3a4a24a146180cd443c46a30cb616084a27cb967e43cbf7caae`
- `tx_mosvc_mux2to1_cml_rt.request.json` sha256 `0edbe7f4e40bf7fb6218d4ebcf232668d99bb59cd5d55272bed982867e720583`
- `tx_mosvc_mux2to1_cml_tmax0p5.request.json` sha256 `d075fd788680db452f5172fe4a06794dd41485fc71139df41aa46bcb5e369743`
- `tx_mosvc_mux2to1_cml_tmax0p1.request.json` sha256 `01fe3158b2850bf7caac32ba5a591df272c1ca452621b5c29367a05b55caf37f`
- ideal 5 GHz clock at the assumed 0.4 V per side (0.8 V differential), an assumption, not a spec value (#98); data A held 1 / B held 0. Clock swing unchanged here by design.

- engine: this record's units ran on backend `batch` with `ngspice-47 : Circuit level simulation program`, binary sha256 `39ca1adb826660324c3626f72bd946ec40704f0f3fc8e243c623f76e24b3eee2`; the bounded record ran on backend `batch` with `ngspice-47 : Circuit level simulation program`, binary sha256 `39ca1adb826660324c3626f72bd946ec40704f0f3fc8e243c623f76e24b3eee2`

## Run
- tx_mosvc_mux2to1_cml_base exit=0; tx_mosvc_mux2to1_cml_tmax2p exit=0; tx_mosvc_mux2to1_cml_rt exit=0; tx_mosvc_mux2to1_cml_tmax0p5 exit=0; tx_mosvc_mux2to1_cml_tmax0p1 exit=0
- tx_mosvc_mux2to1_cml_base: status **pass** (1/1 units pass, 0 fail, 0 error), `.tran 2p 1e-08`, backend job `klt-sim-e51420049821`
- tx_mosvc_mux2to1_cml_tmax2p: status **pass** (1/1 units pass, 0 fail, 0 error), `.tran 2p 1e-08 0 2p`, backend job `klt-sim-ab7684e4c88b`
- tx_mosvc_mux2to1_cml_rt: status **pass** (3/3 units pass, 0 fail, 0 error), `.tran 2p 1e-08`, backend job `klt-sim-940108d359bc`
- tx_mosvc_mux2to1_cml_tmax0p5: status **pass** (3/3 units pass, 0 fail, 0 error), `.tran 2p 1e-08 0 0.5p`, backend job `klt-sim-d2fe1f874175`
- tx_mosvc_mux2to1_cml_tmax0p1: status **pass** (3/3 units pass, 0 fail, 0 error), `.tran 2p 1e-08 0 0.1p`, backend job `klt-sim-4ed307fcfc32`
- bounded record's job `klt-sim-0bbef09e6561` (runner 0.9.0); this record's runner 0.9.0

## What is bounded

`20261123-211956-ee22e3c-vce` records `vc_max_mux_outp` = **1318.44 mV** and `vc_max_mux_outn` = **1318.48 mV** at `ss_wcs/1.320V/-40C` over 6-10 ns (`.tran 2p 1e-08`, ngspice defaults), against R3's 1.32 V ceiling: a margin of **1.52 mV** (1.5 mV as filed). The question is whether a transient peak read from one ngspice run is repeatable to well under that margin. The units below change one thing at a time around that point: the two-token `.tran` card against the four-token form (`tmax2p`), the maximum internal step (`tmax0p5`, `tmax0p1`), and the tolerance ladder (`reltol` / `abstol` / `vntol`, rung 0 being the ngspice default set written out explicitly).

## Settings and peaks, R3 window 6-10 ns (mV)

| request | unit | `.tran` | solver options | outp | outn | margin to 1.32 V | status |
|---|---|---|---|---|---|---|---|
| (bounded record) | fleet run | `2p 1e-08` | defaults | 1318.44 | 1318.48 | 1.52 | pass |
| base | single | `2p 1e-08` | defaults (no `.options` card) | 1318.44 | 1318.48 | 1.52 | pass |
| tmax2p | single | `2p 1e-08 0 2p` | defaults (no `.options` card) | 1318.44 | 1318.48 | 1.52 | pass |
| rt | rung 0 | `2p 1e-08` | reltol=0.001 abstol=1e-12 vntol=1e-06 | 1318.44 | 1318.48 | 1.52 | pass |
| rt | rung 1 | `2p 1e-08` | reltol=0.0001 abstol=1e-13 vntol=1e-07 | 1318.44 | 1318.48 | 1.52 | pass |
| rt | rung 2 | `2p 1e-08` | reltol=1e-05 abstol=1e-14 vntol=1e-08 | 1318.44 | 1318.47 | 1.53 | pass |
| tmax0p5 | rung 0 | `2p 1e-08 0 0.5p` | reltol=0.001 abstol=1e-12 vntol=1e-06 | 1318.51 | 1318.54 | 1.46 | pass |
| tmax0p5 | rung 1 | `2p 1e-08 0 0.5p` | reltol=0.0001 abstol=1e-13 vntol=1e-07 | 1318.51 | 1318.54 | 1.46 | pass |
| tmax0p5 | rung 2 | `2p 1e-08 0 0.5p` | reltol=1e-05 abstol=1e-14 vntol=1e-08 | 1318.51 | 1318.54 | 1.46 | pass |
| tmax0p1 | rung 0 | `2p 1e-08 0 0.1p` | reltol=0.001 abstol=1e-12 vntol=1e-06 | 1318.50 | 1318.53 | 1.47 | pass |
| tmax0p1 | rung 1 | `2p 1e-08 0 0.1p` | reltol=0.0001 abstol=1e-13 vntol=1e-07 | 1318.46 | 1318.49 | 1.51 | pass |
| tmax0p1 | rung 2 | `2p 1e-08 0 0.1p` | reltol=1e-05 abstol=1e-14 vntol=1e-08 | 1318.46 | 1318.49 | 1.51 | pass |

## Spread over the settings (R3 window 6-10 ns)

- `vc_max_mux_outp`: 1318.44 to 1318.51 mV, spread **0.07 mV**
- `vc_max_mux_outn`: 1318.47 to 1318.54 mV, spread **0.07 mV**
- **Spread of `vc_max_mux_out*` across the settings: 0.07 mV**, 0.046 of the 1.52 mV margin.
- Highest peak in any setting: 1318.54 mV (`vc_max_mux_outn`, `tmax0p5` rung 0), 1.46 mV under the ceiling.
- Reproduction: the `base` unit of this record differs from the bounded record's corner by at most **0.00 mV**.
- Tolerance alone (`rt`, rungs 0-2): spread 0.01 mV.
- Step alone at the default tolerance (`base`, `tmax2p`, `tmax0p5`, `tmax0p1` rung 0): spread 0.07 mV.

### Conclusion

- **repeatable well under the margin. The spread (0.07 mV) is no more than 1/3 of the 1.52 mV margin and every setting stays under 1.32 V: the 1.5 mV margin is real to within this bound. Per issue #272 that closes the issue with this record; the clock-swing exposure stays with #98's re-record at the ratified swing.**

## Per-window maxima (mV)

The same two collector nodes over consecutive 2 ns windows and the whole run. `p2` + `p3` is the R3 window above; `s1`, `s2` and `p1` come before it; `all` includes the bench's `.ic` start-up. Each value is the largest stored timepoint of its window (`.meas max` does not interpolate), as ngspice printed it.

| request | unit | s1 (0-2 ns) outp | s1 (0-2 ns) outn | s2 (2-4 ns) outp | s2 (2-4 ns) outn | p1 (4-6 ns) outp | p1 (4-6 ns) outn | p2 (6-8 ns) outp | p2 (6-8 ns) outn | p3 (8-10 ns) outp | p3 (8-10 ns) outn | all (0-10 ns) outp | all (0-10 ns) outn |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | single | 1321.58 | 1320.30 | 1318.81 | 1318.90 | 1318.74 | 1318.78 | 1318.43 | 1318.48 | 1318.44 | 1318.47 | 1321.58 | 1320.30 |
| tmax2p | single | 1321.58 | 1320.30 | 1318.81 | 1318.90 | 1318.74 | 1318.78 | 1318.43 | 1318.48 | 1318.44 | 1318.47 | 1321.58 | 1320.30 |
| rt | rung 0 | 1321.58 | 1320.30 | 1318.81 | 1318.90 | 1318.74 | 1318.78 | 1318.43 | 1318.48 | 1318.44 | 1318.47 | 1321.58 | 1320.30 |
| rt | rung 1 | 1321.58 | 1320.30 | 1318.81 | 1318.90 | 1318.74 | 1318.78 | 1318.43 | 1318.48 | 1318.44 | 1318.47 | 1321.58 | 1320.30 |
| rt | rung 2 | 1321.58 | 1320.28 | 1318.82 | 1318.89 | 1318.74 | 1318.80 | 1318.42 | 1318.47 | 1318.44 | 1318.47 | 1321.58 | 1320.28 |
| tmax0p5 | rung 0 | 1321.56 | 1320.29 | 1318.83 | 1318.98 | 1318.77 | 1318.83 | 1318.49 | 1318.54 | 1318.51 | 1318.53 | 1321.56 | 1320.29 |
| tmax0p5 | rung 1 | 1321.56 | 1320.29 | 1318.83 | 1318.98 | 1318.77 | 1318.83 | 1318.49 | 1318.54 | 1318.51 | 1318.53 | 1321.56 | 1320.29 |
| tmax0p5 | rung 2 | 1321.56 | 1320.29 | 1318.83 | 1318.98 | 1318.77 | 1318.83 | 1318.49 | 1318.54 | 1318.51 | 1318.53 | 1321.56 | 1320.29 |
| tmax0p1 | rung 0 | 1321.50 | 1320.25 | 1318.82 | 1318.97 | 1318.75 | 1318.81 | 1318.48 | 1318.53 | 1318.50 | 1318.52 | 1321.50 | 1320.25 |
| tmax0p1 | rung 1 | 1321.50 | 1320.24 | 1318.78 | 1318.93 | 1318.72 | 1318.77 | 1318.44 | 1318.49 | 1318.46 | 1318.48 | 1321.50 | 1320.24 |
| tmax0p1 | rung 2 | 1321.50 | 1320.24 | 1318.78 | 1318.93 | 1318.72 | 1318.77 | 1318.44 | 1318.49 | 1318.46 | 1318.48 | 1321.50 | 1320.24 |

- Settled: over every setting, the 6-8 ns and 8-10 ns maxima differ by at most **0.02 mV**, while the 4-6 ns maximum still sits up to 0.33 mV above the 8-10 ns one. The bounded record's 6 ns settle point therefore leaves the peak within 0.02 mV of its settled value, and its 6-10 ns value exceeds the later window (`p3`, from 8 ns) by at most 0.01 mV in any setting.

## Outside the R3 window: the `.ic` start-up

- Over the whole 10 ns run the highest stored value is 1321.58 mV (`vc_max_mux_outp`, `base` single, window `s1`), **1.58 mV above the 1.32 V ceiling**. It is the bench's start-up from its `.ic` values (vbn forced to 0.9 V, the squarer mid-nodes to 0.55 V), before the 6 ns settle point, and it is not the steady-state peak the bounded record grades; its dependence on those `.ic` values is not characterised here. Kept and reported, not dropped. Whether R3 reads as a steady-state ceiling or also covers a simulated power-on is the spec owner's question (#249), not graded here.

## Caveats

- Simulated, not measured. One corner (`ss_wcs/1.320V/-40C`), the worst of the bounded grid; the other 44 points are not re-run and keep the bounded record's values.
- The bound is numerical only: timestep and tolerance around one deck. Models, corner pairing, the 0.4 V per-side clock assumption (#98) and the ideal data inputs are those of the bounded record and are not varied here.
- `.meas max` returns the largest stored timepoint of its window, so a printed peak can sit below the true peak by the sampling error of the step; the `tmax` rungs bound that error directly, the tolerance rungs the local truncation error that sets the step.
- Values are ngspice's own print (5 decimals in V = 0.01 mV) with no rounding added; a difference of 0.01 mV is one print unit.
- Every unit ran on the batch fleet so the bound is read against the bounded record on the same engine build; a local run of the same request is not evidence here.

## Erratum (2026-12-01, issue #321, PR #330)

The Pins line, the Conclusion and the Caveats above route the residual
clock-swing exposure to **#98** ("the clock-swing exposure stays with #98's
re-record at the ratified swing"; the 0.4 V per-side clock is "an assumption,
not a spec value (#98)"). **#98 closed `COMPLETED` on 2026-11-30** (PR #99,
merge `f6b425a`), which landed `spec/decisions/DR-015-mux-clock-swing.md` at
`Status: proposed`: 0.4 V per side (0.8 Vpp differential) is an unratified
**lower bound**, equal to the swing this record ran, and its ratification sits
with #2 / #44. No #98 re-record at a ratified swing exists or is scheduled, so
that pointer dangles. The successor owner of the residual R3 collector-ceiling
exposure on `mux2to1_cml` is **#249** (open; its violation table lists the TX
mux `outp`/`outn` nodes); the `ckswing` sweep re-record is #308. "An
assumption, not a spec value" remains accurate: nothing has been ratified.
Only these traceability pointers are affected: the numbers, tables and the
numerical conclusion above are unchanged, nothing was re-simulated, and the
original text is unchanged. The generator (`sim/tx/make_record_vcbound.py`)
and `sim/tx/README.md` cite DR-015 and #249 from this PR on, so re-running
the generator on this directory no longer reproduces this file byte for byte;
that is expected for archived evidence.

## Erratum (2026-12-15, issue #249)

The deck `tx_mos_mux2to1_cml.sp` cited under "Pins and inputs", sha256
`e358b401aeb438ea9e4913d7faebb001db145887919cc170f9f13ea1ffb8f639`, is the
**pre-correction** default mux bench. Commit `effce40` (2026-12-15, *fix(tx):
bypass the mux load return so both collectors stay under R3*) added one line
to the inlined cell, `XCvlm vlm vss cap_cmim w=58u l=58u m=1`, and the deck's
sha256 at `main` is now
`d0833abcec29090c376790aa38cb21068b238d7959bfeae0f97b99036944b4f5`.

This record's bound stands for the deck it ran: a 0.07 mV spread over the
settings around the 1.31848 V peak of the pre-correction cell. It says nothing
about the committed cell. On the committed deck the same bench's worst
collector is 1.3100 V at the same corner
(`records/20261215-172210-ec3ecec-mos/`), 10 mV under the ceiling, and the
residual R3 exposure this record left to #249 was at lower clock drives, where
`records/20261215-172703-9138a97-mux-r3-fix/` verifies the correction. The
`tx_mosvc_*` requests were not regenerated for this erratum. Nothing was
re-simulated and no number in this record changes. The original text above is
unchanged.

## Erratum (2026-12-27, issue #336, PR #491, commit 5689840b)

The `sim/tx/tx_mos_mux2to1_cml.sp` sha256 `e358b401aeb438ea9e4913d7faebb001db145887919cc170f9f13ea1ffb8f639` cited in this record are the **8 µm** revisions: both second-inverter NMOS devices of `mux2to1_cml` were `w=8u`. Commit `5689840b` (2026-12-27, *fix(tx): adopt the 6 µm second-inverter NMOS in the mux cell*; issue #336, the operator ruling of 2026-12-03 on DR-015) narrows `XMN2a` and `XMN2b` to 6 µm. The change is substantive, not a comment edit; no other device changes. The only other changed lines are header comments (a new `** klt-netlist-inputs:` line and the `** sch_path:` / `** sym_path:` paths).

    -XMN2a sqa mida vss vss sg13_lv_nmos w=8u l=0.13u ng=2 m=1
    +XMN2a sqa mida vss vss sg13_lv_nmos w=6u l=0.13u ng=2 m=1
    -XMN2b sqb midb vss vss sg13_lv_nmos w=8u l=0.13u ng=2 m=1
    +XMN2b sqb midb vss vss sg13_lv_nmos w=6u l=0.13u ng=2 m=1

Cited -> committed (`5689840b`):

- `sim/tx/tx_mos_mux2to1_cml.sp`: `e358b401aeb438ea9e4913d7faebb001db145887919cc170f9f13ea1ffb8f639` -> `7e93ec589aafe11a67d77cf2d41a6556f2f5bb1e1d688bd24edcb789aa01b9de`

This record bounds the numerical uncertainty of the 8 µm cell's collector peak on the deck at the cited hash. For replay, [vcbound/](../../vcbound/) now holds that exact deck and the five requests listed under Pins and inputs. Each file retains its recorded SHA-256. The bound was not repeated on the 6 µm deck `7e93ec589aafe11a67d77cf2d41a6556f2f5bb1e1d688bd24edcb789aa01b9de`; the 6 µm cell's collector peaks are the single runs of `records/20261227-162959-0ad7e272-mux-w6-pvt/`.

Nothing in this record was re-simulated and no number in it changes. The original text is left as recorded.
