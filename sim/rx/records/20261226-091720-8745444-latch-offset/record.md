# RX latch input offset under mismatch (#457)

**Simulated sizing evidence.** Qualified for R8.

## Method

The quiescent code-7 CTLE with ideal resistors sets the data common mode, as in latch_regen.sp. The 5 GHz clock buffer and CTLE use nominal HBTs (mm_ok=0). Mismatch applies to the six latch HBTs and five rsil resistors. The PDK models HBT mismatch by a per-instance area factor agauss(1, 0.1, 1), independent of Nx.
The two bisections per die use differential input Vd in [-60, 60] mV at 0.2 mV resolution. A −0.3 V or +0.3 V input writes the prior state. The sign of q at the end of hold determines the decision. Every probe uses the same die.
PDK v0.3.0, ngspice 47. Submitted latch SHA-256 `1d0996da4c387373e1c9137ed3e46752df900dc9a7eb03498f0e7b38ccadc30c`, population deck SHA-256 `32660f4cebd5bd4d0fe64ace7ba2c7131b71df7f7385db5add46d82c2ece9bd8`. The submitted requests, decks and latch are archived in `inputs/`. Seeds, sections, hashes, job metadata and failed-unit diagnostics are in `offset-summary.json`.

## Population

Both prior states have equal weight. The 95% mean interval uses a Student-t interval on die midpoints. The pooled variance combines the sample variance between die midpoints and the mean within-die variance. Its sigma interval uses a delete-one-die jackknife standard error and a t critical value (lower bound zero). Directional intervals are in the summary.

| Corner | Valid / requested dies | Up mean / sigma (mV) | Down mean / sigma (mV) | Pooled mean [95% CI] (mV) | Pooled sigma [95% CI] (mV) | Mean hysteresis (mV) |
|---|---:|---:|---:|---:|---:|---:|
| hbt_typ/1.200V/27C | 32 / 32 | 3.845 / 5.861 | 3.468 / 5.864 | 3.657 [1.542, 5.771] | 5.866 [4.745, 6.986] | 0.3772 |
| hbt_wcs/1.200V/-40C | 32 / 32 | 1.608 / 5.292 | 1.267 / 5.277 | 1.437 [-0.4682, 3.343] | 5.287 [3.988, 6.586] | 0.3406 |
| hbt_bcs/1.080V/27C | 32 / 32 | 1.542 / 5.792 | 1.234 / 5.776 | 1.388 [-0.698, 3.474] | 5.786 [4.169, 7.403] | 0.3076 |
| hbt_wcs/1.080V/-40C | 32 / 32 | 0.2124 / 5.497 | -0.02563 / 5.489 | 0.09338 [-1.887, 2.074] | 5.494 [4.212, 6.775] | 0.238 |

## Controls

- Negative (plain sections) **HOLDS**. 6 valid draws. Up/down ranges 0 / 0 mV at 0.2 mV resolution.
- Known answer (+5 mV input) **HOLDS**. 8 pairs matched by PVT, index and seeds. Mean shift -5.01 mV, maximum error 0.07813 mV (limit 0.4 mV). Maximum q common-mode difference 0 mV (limit 0.05 mV).
- Per-device independence **HOLDS**. Four grounded-substrate HBTs at one bias, 24 valid draws. Each pair requires |correlation| < 0.6 and current-ratio CV > 0.02. Maximum |correlation| 0.2799, minimum ratio CV 0.1213.

## Run diagnostics

- latch_offset: pass, 128 valid units.
- latch_offset_nom: pass, 6 valid units.
- latch_offset_ka: pass, 8 valid units.
- hbt_mismatch_indep: pass, 24 valid units.

## R8 input

Use the simulated corner's pooled mean and sigma. For other R8 corners use the simulated corner with the largest pooled sigma.

Default hbt_typ/1.200V/27C, mean 3.657 mV, sigma 5.866 mV. Sampler noise remains an assumption.

## Erratum (2026-12-26, issue #457, PR #473)

The R8 fit from this run is withdrawn. The archived deck initialized the negative state at DC
and wrote the positive state later in the transient. Reversing only the write polarities
moved the nominal midpoint from +3.105 to −3.105 mV. This exceeds the 0.2 mV search
resolution. The +3.657 mV typical mean and the derived 279.7 mVppd worst R8 sensitivity
are historical results of that stimulus. A replacement R8 fit requires a fresh fleet run.

- `sim/rx/latch_offset.sp` changed from `32660f4cebd5bd4d0fe64ace7ba2c7131b71df7f7385db5add46d82c2ece9bd8` to `2b8a4c8486b81c37fc6a36c2cb0cbb526a10c4ceab272367a46c76ec66fa4c78` in PR #473.
- `sim/rx/latch_offset_ka.sp` changed from `54ec966789c93a1973f486c2187279bd961d4e6b0e356a4ea72d4d64464a64c3` to `0d51187a249ab4c648131331a40cac849bddd15aa1de0df6677ad0093638ed69` in PR #473.

The replacement decks use self-heating and matched 495 ps readouts. The archived inputs and reports above describe the original run.

Single-draw diagnostics at 1.200 V and 27 °C with klt 0.10.0 and ngspice 47
(one simulator thread) gave the following midpoints. Full-population statistics require the fleet run.

| Input | Negative write first (mV) | Positive write first (mV) |
|---|---:|---:|
| Nominal | 0.000 | 0.000 |
| Mismatch draw 0, seed 1096481666 | 10.664 | 10.664 |
