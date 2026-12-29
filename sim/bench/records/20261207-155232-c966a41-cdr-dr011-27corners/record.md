# CDR loop benches on the RTL's second-order loop, R11 / R12 / R13 / R15, all 27 corners, 2026-12-07 (issue #134)

Append-only. Do not edit; a correction is a dated `Erratum` paragraph at the end.
**Every figure here is simulated (behavioural bang-bang loop, DR-002 chain) or extrapolated
(dual-Dirac wall fit). Nothing is measured.** Spec limits are unchanged; this record grades
the proposed rows against the loop the RTL now implements.

## What was run

The DR-011 second-order loop (operator ruling 2026-12-06 on #134) as the RTL implements it:
`rtl/serdes_cdr_filter.v` at `e582a86` (KP 8, KI 1 with 6 integral fractional bits, the
integral path updated every 16 accepted words, FMAX 1023), stepped through
`rtl/tests/serdes_ref.CdrFilter`, the reference model `rtl/tests/test_cdr.py` checks bit-exact
against the RTL (10/10, including the group-boundary rule). The benches read KP / KI / FMAX /
FRAC / DECIM from the RTL (`sim/bench/loop_inputs.py`); no what-if flag was given.

| Item | Value |
|---|---|
| Commands | `.venv/bin/python3 -I sim/bench/link_bench.py r11\|r12\|r13\|r15 --corners full --strict` (exit 0 each; outputs `r11.txt` ... `r15.txt`, stderr beside them, empty) |
| Loop model | `sim/bench/cdrmodel.py` on `serdes_ref.CdrFilter`; delay 7 digital (DR-007, cited) + 1 analog word (UNFITTED ASSUMPTION, DR-007); PD decision noise 0.02 UI (UNFITTED) |
| Link model | CH-A at 10 Gb/s, pad swing 500 mVppd, CTLE code 7, PRBS-31 as independent symbols over +-24 cursors; fit record `sim/rx/records/20261123-102613-14d2158/ctle_ac.report.json` (27 HBT corners: typ/bcs/wcs x 1.08/1.20/1.32 V x -40/27/125 C) |
| UNFITTED ASSUMPTIONS | sampler noise 2.0 mV rms, sampler offset 5.0 mV, RJ 0.02 UI, DJ 0.0625 UIpp, PD decision noise, analog loop delay, CTLE roll-off above 5 GHz, TX FFE off: no transistor-level record exists for any of them |
| Environment | numpy 2.3.4, scipy 1.16.2 (`layout/toolchain.json` pins, repo-local `.venv`), Python 3.12; one local process per bench, about 20 s for all four; deterministic (seeded) |
| Record id | `20261207-155232-c966a41`: run at `c966a41`, the synthesis record of the RTL at `e582a86` |

## Results

| Row | Result (27 corners unless stated) | Label | Verdict |
|---|---|---|---|
| R11 lock/hold | lock from a 0.4 UI offset after **105 / 266 / 161 words** at 0 / +300 / -300 ppm (limit 20 000); hold rms 0.028 UI, peak 0.069 UI; 0 slips | simulated (behavioural bang-bang); corner-independent, the loop model has no per-corner input | met |
| R13 offset | **0 slips over 1e6 UI** at +-300 ppm, peak \|e\| 0.066 UI; analog delay 0 / 2 words: 0 slips; +-500 ppm (stretch, reported not graded): 0 slips | simulated (behavioural bang-bang) | MET |
| R15 eye | worst 1e-12 width **+0.205 UI** (min `hbt_bcs/1.080V/-40C` +0.205, max `hbt_wcs/1.080V/27C` +0.239); 0 extrapolation failures; without CDR jitter +0.350 .. +0.386 UI; recovered-clock error rms 0.0281 UI | extrapolated (dual-Dirac Q-scale wall fit, BER 1e-9..1e-4) over simulated (behavioural, fitted to the ctle_ac record) | met (width > 0 in 27/27) |
| R12 jitter tolerance | **27 / 27 corners meet the mask** at 0.1 / 0.3 / 1 / 3 / 10 / 30 / 100 MHz (tolerance 30 / 5.00 / 1.50 / 0.50 / 0.15-0.23 / 0.23 / 0.23 UIpp against mask 15 / 5 / 1.5 / 0.5 / 0.15 / 0.15 / 0.15; 30 = grid ceiling, "at least"); slip-free bound 30 / 6.66 / 1.50 / 0.70 / 0.70 / 0.70 / 0.70 UIpp | tolerance simulated (behavioural bang-bang); the grading eye per corner extrapolated as R15 | met |

## Reading

- Against DR-011's candidate table (`spec/decisions/DR-011-cdr-loop-architecture.md`, model
  what-ifs through `ArchFilter`): candidate 2 (this loop) gave +0.205 UI, mask met 27/27, 0
  slips at +-300 and +-500 ppm, lock 104 / 264 / 155 words. The bit-exact RTL model gives
  +0.205 UI, 27/27, 0 slips, 105 / 266 / 161. The former RTL (candidate 0: KP 16, KI 1,
  integer) failed 27/27, was below the mask 27/27 and did not lock; as a model what-if today
  (`--kp 16 --ki 1 --frac 0 --decim 1`, run 2026-12-07 beside this record, output not kept)
  it still does: R15 extrapolation fails in 27/27 corners (recovered-clock rms 0.094 UI), R12
  is below the mask in 27/27, and R11 locks in 16 414 words at 0 ppm but not within the
  limit at +-300 ppm.
- The RTL is not the DR-011 sweep model, and the difference is graded here: `ArchFilter` adds
  a group's integral step to the phase on the closing word itself; the RTL pipelines the vote
  sum and the integrator adder, so the step reaches the phase accumulator four clocks after
  the closing word (`rtl/tests/test_cdr.py`, `group_boundary_frequency_arrives_four_clocks_late`).
  On these four rows that moves lock time by a few words and nothing else.
- Weakest margin, as in DR-011: R12 slew at 0.3 MHz (slip-free bound 6.66 UIpp for a 5.00 mask,
  1.33x on the bench's coarse amplitude grid) and the unfitted analog delay, which the loop
  change does not buy (DR-011 E3: the eye closes at 5 words of analog delay).

## Not covered

Fit validation on held-out corners (DR-002 step 3) is not done: there is no transistor-level
link-level result to validate against. The latch record carries q swing only, no sampler
offset or noise statistics. PI nonlinearity, supply and clock jitter, and PD metastability
are not modelled. The cocotb +-300 ppm runs (`rtl/tests/test_cdr.py`, `test_top.py`) check the
filter's arithmetic and tracking at the filter input and through PD + filter; they are not
link evidence and are not part of this record's grading.
