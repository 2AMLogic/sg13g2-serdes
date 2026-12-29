# Behavioural link benches on the revised CTLE (0f02c15): R8 / R11 / R12 / R13 / R15, all 27 corners, 2026-12-27 (issue #485)

Append-only. Do not edit; a correction is a dated `Erratum` paragraph at the end.
**Every figure here is simulated (behavioural link, DR-002 chain) or extrapolated (dual-Dirac wall or
amplitude fit). Nothing is measured.** Spec limits are unchanged. This record re-grades the proposed rows
against the CTLE of PR #486 (issue #475) and sets each graded row beside its previous value from
`20261207-155232-c966a41-cdr-dr011-27corners` (the pre-#475 CTLE, fit record `20261123-102613-14d2158`).
A miss is reported, never relaxed.

## What was run

| Item | Value |
|---|---|
| Commands | `.venv/bin/python3 -I sim/bench/link_bench.py r8\|r11\|r12\|r13\|r15 --corners full --strict` (exit codes in `exit-codes.txt`; outputs `r8.txt` ... `r15.txt`, stderr beside them, empty) |
| Loop model | unchanged from the previous record: `sim/bench/cdrmodel.py` on `serdes_ref.CdrFilter`; KP 8, KI 1 with 6 integral fractional bits, FMAX 1023, DECIM 16 read from the RTL; delay 7 digital (DR-007, cited) + 1 analog word (UNFITTED ASSUMPTION, DR-007); PD decision noise 0.02 UI (UNFITTED); no what-if flag |
| Link model | CH-A at 10 Gb/s, pad swing 500 mVppd, CTLE code 7, PRBS-31 as independent symbols over +-24 cursors |
| CTLE fit record | `sim/rx/records/20261227-021607-0f02c15-ctle/ctle_ac.report.json`: 27 HBT corners (typ/bcs/wcs x 1.08/1.20/1.32 V x -40/27/125 C) on `design/rx/netlists/ctle.spice` sha256 `9fea193a9c02793f8bc135c8915b6f1ce672e6378a8690a847739d15165b977a` (300 ohm `Rt1a`, 8 um `XCca`); the newest by name, selected by `linkcore.latest_rx_record()` and bound to the committed netlist by `linkcore.ctle_fits` |
| CTLE model | **three-point**: \|H\| piecewise-linear in log10(f) through the gain at 0.1 / 2.5 / 5 GHz per code and corner, -20 dB/dec above 5 GHz (UNFITTED). Kept; its error against the dense response is in `ctle-fit-error.txt` (below) |
| Sampler offset | R8 only: **fitted**. `link_bench.py r8` drew each corner's offset from N(pooled mean, pooled sigma) of the qualified latch-offset record `sim/rx/records/20261227-074741-9cc6ccd-latch-offset` (4 PVT points x 32 mismatch draws of the revised deck, both trip points; all five controls hold, the reversed-order threshold change is 0 mV over 6 + 8 pairs). Its pooled sigma is 5.27-6.51 mV and its pooled means -1.75 .. +0.48 mV; the default corner is `hbt_bcs/1.080V/27C` (6.506 mV). Sampler noise stays UNFITTED. |
| UNFITTED ASSUMPTIONS | sampler noise 2.0 mV rms at the latch input, RJ 0.02 UI, DJ 0.0625 UIpp, PD decision noise, analog loop delay, CTLE roll-off above 5 GHz, TX FFE off: no transistor-level record exists for any of them |
| Environment | numpy 2.3.4, scipy 1.16.2 (`layout/toolchain.json` pins, repo-local `.venv`), Python 3.12.3; one local process per bench; under a minute for the four CTLE-only rows; deterministic (seeded) |
| Record id | `20261227-081925-e86a202`: the benches ran at `e86a202`. Since `c966a41` the bench code changed only where these rows' inputs do not: the R14 insertion loss is taken from the channel model through a `sqrt` parameter (`ccf3679`, numerically the same), the `PrbsChk` reference gained a sticky flag (`18654b5`; not `CdrFilter`), the R8 latch-offset plumbing of #457, and the refusal of a `ctle_ac` record measured on another CTLE (`0cc209d`). R11 and R13 reproduce the previous record's figures exactly. |

## Results

| Row | This record, revised CTLE (27 corners unless stated) | Previous, pre-#475 CTLE (`c966a41`) | Label | Verdict |
|---|---|---|---|---|
| R11 lock/hold | lock from a 0.4 UI offset after **105 / 266 / 161 words** at 0 / +300 / -300 ppm (limit 20 000); hold rms 0.028 UI, peak 0.069 UI; 0 slips | 105 / 266 / 161 words; rms 0.028, peak 0.069; 0 slips | simulated (behavioural bang-bang); corner-independent | met (unchanged) |
| R13 offset | **0 slips over 1e6 UI** at +-300 ppm, peak \|e\| 0.066 UI; analog delay 0 / 2 words: 0 slips; +-500 ppm (stretch, not graded): 0 slips | the same | simulated (behavioural bang-bang) | MET (unchanged) |
| R15 eye | worst 1e-12 width **+0.137 UI** (min `hbt_wcs/1.080V/-40C` +0.137, max `hbt_bcs/1.320V/125C` +0.184); 0 extrapolation failures; without CDR jitter +0.266 .. +0.330 UI; recovered-clock error rms 0.0281 UI | worst **+0.205 UI** (min `hbt_bcs/1.080V/-40C` +0.205, max `hbt_wcs/1.080V/27C` +0.239); without CDR jitter +0.350 .. +0.386 UI | extrapolated (dual-Dirac Q-scale wall fit, BER 1e-9..1e-4) over simulated (behavioural, fitted to the ctle_ac record) | met (width > 0 in 27/27); the worst width fell by 0.068 UI, a third |
| R12 jitter tolerance | **26 / 27 corners meet the mask**. `hbt_wcs/1.080V/-40C` is **BELOW MASK** at 10 MHz: tolerance 0.11 UIpp against the 0.15 mask (30 and 100 MHz sit on the 0.15 floor). The other 26 corners: 30 / 5.00 / 1.50 / 0.50 / 0.15-0.23 / 0.15-0.23 / 0.15-0.23 UIpp at 0.1 / 0.3 / 1 / 3 / 10 / 30 / 100 MHz. Slip-free bound 30 / 6.66 / 1.50 / 0.70 / 0.70 / 0.70 / 0.70 UIpp | 27 / 27 corners met the mask: 30 / 5.00 / 1.50 / 0.50 / 0.15-0.23 / 0.23 / 0.23 UIpp | tolerance simulated (behavioural bang-bang); the grading eye per corner extrapolated as R15 | **NOT MET at 1 corner** (reported, not relaxed; `r12 --strict` exits 3) |
| R8 sensitivity | **worst sensitivity 363.2 mVppd** at BER 1e-12 (`hbt_wcs/1.080V/-40C`; 193.6-363.2 mVppd over the 27 corners x 16 offset draws; 0 extrapolation failures), sampler offset fitted as above. With the UNFITTED 5 mV offset on this CTLE the same bench reads 342.2 mVppd worst, 182.1-342.2 (`r8-unfitted-assumption.txt`, run beside this record) | not graded in that record: no qualified offset population. The withdrawn first fit of #457 gave 279.7 mVppd on the pre-#475 CTLE | extrapolated (dual-Dirac Q-scale amplitude fit, BER 1e-9..1e-4) over simulated (behavioural, fitted to the ctle_ac record) | **NOT MET** (target 50 mVppd; reported, not relaxed; the first R8 grading on a qualified offset population) |

## Reading

- **The revised CTLE narrows the behavioural eye by about a third and costs one R12 corner.** Code 7 at
  the nominal corner reads -15.67 / -2.51 / -1.10 dB at 0.1 / 2.5 / 5 GHz (peaking 14.57 dB; 13.69-14.78
  over the corners) against -8.83 / +1.36 / +1.24 dB before (10.07 dB; 9.12-10.61): 4.5 dB more peaking
  on a response 7 dB lower. At the worst corner the main cursor at the sampler falls from 0.171 to 0.106
  per volt of pad amplitude (-4.2 dB). With the sampler noise fixed at the UNFITTED 2 mV rms at the latch
  input, roughly a third of the 0.117 UI lost there (0.383 -> 0.266 UI without CDR jitter) is that smaller
  signal and the rest is the pulse shape (0.411 -> 0.329 UI with the noise taken to zero). The R12 miss
  follows: at 10 MHz the mask amplitude of 0.15 UIpp moves the recovered clock by more than half of that
  corner's 0.266 UI eye. R11 and R13 take no per-corner input and do not move.
- The miss is one corner, at the low supply and cold temperature, where the latch is also weakest
  (`hbt_wcs/1.080V/-40C` is `not_reached` at the 0.25 V level in `sim/rx/records/20261227-021607-0f02c15-ctle`).
  Whether the CTLE code, the loop gains or the latch sizing should move is a design decision for #22 and
  DR-011; nothing here changes a limit.
- **R8 is graded on a qualified offset population for the first time, and misses by a factor of seven.** The fitted offset is close to the assumption it replaces (pooled sigma 5.27-6.51 mV against the 5 mV UNFITTED value; means within +-1.8 mV with every 95 % interval covering zero), so fitting it moves the worst sensitivity from 342.2 to 363.2 mVppd. The gap is the link's, not the offset's: at the 50 mVppd target the main cursor at the latch is 2.6 mV at the worst corner (0.106 per volt of pad amplitude x 25 mV), under half of that corner's 5.9 mV pooled offset sigma before any ISI. The withdrawn first population of #457 read 279.7 mVppd on the pre-#475 CTLE, whose main cursor was 0.171.

## How the CTLE was modelled, and the fit error (`ctle-fit-error.txt`)

The three-point fit is kept, so `linkcore.py` is unchanged and the attested cold starts of item 9 keep
their hashes. `sim/bench/ctle_fit_error.py` compares it with the dense AC report of the same record
(`f4_ctle_ac_dense.report.json`, 23 frequencies 0.01-15 GHz, 27 corners; the same CTLE include hash, and
its three fit points agree with `ctle_ac` within 0.0001 dB):

- model minus dense \|H\|, 16 frequencies to 5 GHz x 27 corners x 8 codes: **max 2.79 dB** (code 5,
  0.5 GHz, `hbt_bcs/1.320V/-40C`), RMS 0.99 dB; within 0.5 dB at 69 % of the points.
- Between 0.1 and 2.5 GHz the straight line in log10(f) reads **high by up to 2.79 dB**: the dense
  response stays flat to about 0.1 GHz and then turns into the boosted band, while the model rises from
  0.1 GHz. Code 7, mean over the corners: +1.9 dB at 0.2 GHz, +2.4 at 0.3, +2.2 at 0.5, +1.6 at 0.7 and
  +0.8 at 1 GHz.
- From 2.5 to 5 GHz the two agree within **0.24 dB**. Above 5 GHz neither is fitted (both -20 dB/dec,
  UNFITTED).
- Effect on the eye: with the dense response to 5 GHz in the model's place, the R15 eye without CDR
  jitter is **0 to 0.026 UI narrower** (largest at `hbt_wcs/1.320V/125C`, +0.308 -> +0.282 UI; at the
  worst corner +0.266 -> +0.244 UI). The three-point model is therefore slightly optimistic, and the R12
  miss stands under either. Every row above uses the three-point model.

## R9 on the revised CTLE (`r9-comparison.md`)

`sim/rx/tools/compare_r9.py` sets the pre-#475 records (`20261211-053744-d08c0c7-r9-extracted-pad`,
`20261213-064209-2404b48-r9-sdd11`) beside the revised reports of
`sim/rx/records/20261227-021607-0f02c15-ctle`: the two decks are byte-identical and only the CTLE include
differs (sha256 `38acd492...` -> `9fea193a...`). `pad_ac`: \|Zdiff\| at 5 GHz 95.876-96.823 ohm ->
**93.906-94.742 ohm** over the 27 corners (0.1 GHz: 99.824-99.925 -> 99.925-99.989 ohm, within 0.11 ohm of
the previous value at every corner).
`r9_sdd11`: **81 of 81** cases inside -10 dB to 5 GHz before and after; the worst case -18.424 ->
-18.089 dB (`hbt_wcs/1.080V/125C`, resistors x 0.9). Simulated: ideal resistors, no bondpad or package.

## Not covered

Fit validation on held-out corners (DR-002 step 3) is not done: there is no transistor-level link-level
result to validate against. The latch record carries q swing and regeneration times; sampler noise has
no record. PI nonlinearity, supply and clock jitter, and PD metastability are not modelled. The CTLE fit
is schematic (80 fF placeholder load, ideal resistors); post-layout AC is a separate follow-up. The cocotb
+-300 ppm runs (`rtl/tests/test_cdr.py`, `test_top.py`) are not link evidence and are not part of this
record's grading.
