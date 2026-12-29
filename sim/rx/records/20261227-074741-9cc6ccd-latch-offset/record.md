# RX latch input offset under mismatch (#457)

**Simulated sizing evidence.** Qualified for R8.

## Method

The quiescent code-7 CTLE with ideal resistors sets the data common mode, as in latch_regen.sp. The 5 GHz clock buffer and CTLE use nominal HBTs (mm_ok=0). Mismatch applies to the six latch HBTs and five rsil resistors. The PDK models HBT mismatch by a per-instance area factor agauss(1, 0.1, 1), independent of Nx.
The two bisections per die vary the differential input in [-60, 60] mV at 0.2 mV resolution. The requested transient stop times are `0.495n` for the rising threshold and `0.495n` for the falling threshold. Every probe uses the same die. Qualification requires matched conditioning in both write orders and the production decision predicate, q > 0 at the 495 ps end-of-hold readout.
PDK v0.3.0, ngspice 47. Submitted latch SHA-256 `1d0996da4c387373e1c9137ed3e46752df900dc9a7eb03498f0e7b38ccadc30c`, population deck SHA-256 `d6fa8fd0f55f7951b8a9710f2500e9732262c44126df3adb74862f08b6f5b0e2`. The submitted requests, decks and latch are archived in `inputs/`. Seeds, sections, hashes, job metadata and failed-unit diagnostics are in `offset-summary.json`.

## Population

Both prior states have equal weight. The 95% mean interval uses a Student-t interval on die midpoints. The pooled variance combines the sample variance between die midpoints and the mean within-die variance. Its sigma interval uses a delete-one-die jackknife standard error and a t critical value (lower bound zero). Directional intervals are in the summary.

| Corner | Valid / requested dies | Up mean / sigma (mV) | Down mean / sigma (mV) | Pooled mean [95% CI] (mV) | Pooled sigma [95% CI] (mV) | Mean hysteresis (mV) |
|---|---:|---:|---:|---:|---:|---:|
| hbt_typ/1.200V/27C | 32 / 32 | 0.6445 / 5.786 | 0.3076 / 5.808 | 0.4761 [-1.614, 2.567] | 5.799 [4.681, 6.917] | 0.3369 |
| hbt_wcs/1.200V/-40C | 32 / 32 | -1.205 / 5.276 | -1.556 / 5.265 | -1.381 [-3.281, 0.5201] | 5.274 [3.849, 6.698] | 0.3516 |
| hbt_bcs/1.080V/27C | 32 / 32 | -1.146 / 6.512 | -1.49 / 6.497 | -1.318 [-3.664, 1.027] | 6.506 [4.803, 8.21] | 0.3442 |
| hbt_wcs/1.080V/-40C | 32 / 32 | -1.567 / 5.868 | -1.93 / 5.887 | -1.749 [-3.868, 0.371] | 5.881 [4.528, 7.233] | 0.3625 |

## Controls

- Negative (plain sections) **HOLDS**. 6 valid draws. Up/down ranges 0 / 0 mV at 0.2 mV resolution.
- Known answer (+5 mV input) **HOLDS**. 8 pairs matched by PVT, index and seeds. Mean shift -5.002 mV, maximum error 0.07812 mV (limit 0.4 mV). Maximum q common-mode difference 0 mV (limit 0.05 mV).
- Per-device independence **HOLDS**. Four grounded-substrate HBTs at one bias, 24 valid draws. Each pair requires |correlation| < 0.6 and current-ratio CV > 0.02. Maximum |correlation| 0.2799, minimum ratio CV 0.1213.
- Reversed writes (nominal) **HOLDS**. 6 seed-matched pairs, maximum absolute threshold change 0 mV (limit 0.2 mV). Maximum absolute midpoint change 0 mV.
- Reversed writes (mismatch) **HOLDS**. 8 seed-matched pairs, maximum absolute threshold change 0 mV (limit 0.2 mV). Maximum absolute midpoint change 0 mV.

## Run diagnostics

- latch_offset: pass, 128 valid units.
- latch_offset_nom: pass, 6 valid units.
- latch_offset_ka: pass, 8 valid units.
- hbt_mismatch_indep: pass, 24 valid units.
- latch_offset_rev: pass, 8 valid units.
- latch_offset_nom_rev: pass, 6 valid units.

## R8 input

Use the simulated corner's pooled mean and sigma. For other R8 corners use the simulated corner with the largest pooled sigma.

Default hbt_bcs/1.080V/27C, mean -1.318 mV, sigma 6.506 mV. Sampler noise remains an assumption.

## Erratum (2026-12-27, issue #485): how this run was composed

No value above changes; the population and the controls are complete (180 of 180 units) and every
unit ran on the batch fleet with ngspice 47. The record was not produced by one `sim/rx/run_sizing.sh
offset` invocation, and `exit-codes.txt` shows why. The wrapper reserved the directory, staged
`inputs/`, submitted `latch_offset` with `--wait-for-capacity 900` and wrote nothing else: its budget
ended with 4 of 10 shards launched (51 of 128 units, kept as `latch_offset.interim-resume1.report.json`),
and the wrapper was stopped before it could render an incomplete population. Its exit line was then
written from the report's status by hand. The remaining steps used the wrapper's own primitives on the
same archived `inputs/`: `latch_offset resume-pass1` is `klt sim --resume` on the same outdir (51
checkpointed units reused, 77 run, 128 of 128 pass). The five controls were submitted concurrently with
the wrapper's flags and a scratch outdir each. Their first concurrent attempt was refused by klt before
any submission (`outdir_locked`: one default outdir; the five `exit=1` lines that follow the population's
are that refusal, and the `outdir_locked` text in those stderr files was overwritten by the later
successful submits). With a scratch outdir each, `latch_offset_ka`, `latch_offset_rev` and
`hbt_mismatch_indep` completed at once; `latch_offset_nom` and `latch_offset_nom_rev` met
`batch_no_capacity` twice at a 900 s budget (the fleet's 224 vCPU were in use; the refusal is kept in
`latch_offset_nom_rev.stderr.txt`, the one for `latch_offset_nom` was overwritten the same way) and
completed on a later submit with an 1800 s budget. The fleet jobs those refused submits left queued
(`klt-sim-67a6fa2d724b`, `klt-sim-1221081e2989`, `klt-sim-58693c0ef508`) were cancelled so they could not
spend the shared budget. The renderer then ran once, on the completed set, and qualified the record.

The quiescent code-7 CTLE common mode at the typical point is 0.9367 V here against 0.9400 V in the
withdrawn first record (pre-#475 CTLE); the pooled sigmas are 5.27-6.51 mV against 5.29-5.87 mV there.
