# RX collector peaks before and after 2 ns

These local ngspice simulations replay draws from the [December resistor-mismatch campaign](../20261215-165326-365d48c-mc/record.md) on its archived circuit at 1.320 V. Each transient measures the original whole-run collector maximum and two additional maxima, from 0 to 2 ns and from 2 ns to the end of the stimulus. All readings are collector-to-ground voltages. The whole-run R3 ceiling is 1.320 V.

## Binding latch corner, hbt_bcs at 125 °C

We replayed the same 100 draws with the 14 latch and clock collector cards at each maximum timestep. At 0.1 ps, all 1,400 whole-run readings matched the fleet report at its printed precision. The table gives the mean, sample standard deviation and mean + 3 sigma for `qn`, the latch node with the largest such estimate. The last two columns give the maximum over **all** latch collectors and the number of draws with any latch collector over 1.320 V.

| Maximum step (ps) | Time interval | Completed draws | Mean (V) | Sample sigma (mV) | Mean + 3 sigma (V) | Peak (V) | Draws over R3 |
|---:|---|---:|---:|---:|---:|---:|---:|
| 0.1 | whole run | 100 | 1.318415 | 0.957 | 1.32128 | 1.32030 | 3 |
| 0.1 | 0–2 ns | 100 | 1.318415 | 0.957 | 1.32128 | 1.32030 | 3 |
| 0.1 | 2–3 ns | 100 | 1.316864 | 1.052 | 1.32002 | 1.31886 | 0 |
| 0.08 | whole run | 100 | 1.318267 | 0.928 | 1.32105 | 1.32008 | 1 |
| 0.08 | 0–2 ns | 100 | 1.318267 | 0.928 | 1.32105 | 1.32008 | 1 |
| 0.08 | 2–3 ns | 100 | 1.316738 | 1.016 | 1.31979 | 1.31866 | 0 |

At 0.1 ps, draws 44, 48 and 96 cross the ceiling during start-up. The largest excursion, 1.32030 V on mc48, occurs at 130.56 ps. Its 2–3 ns peak is 1.31882 V. No draw crosses the ceiling during 2–3 ns, although the operating mean + 3 sigma is 1.32002 V. At 0.08 ps that estimate is 1.31979 V over 100 completed draws. The [mc48 probe](../20261225-152400-mc48-numerics/record.md) aborted at 0.05 ps. These timestep-dependent estimates do not establish a converged margin.

## Highest draws at the two other corners requested in review

Each row uses draw 57, the highest archived `qn` reading at hbt_typ/125 °C or the highest driven `onh7` reading at hbt_wcs/−40 °C. The latch ends at 3 ns and the CTLE ends at 7.1 ns. The baseline CTLE used `tran 2p 7.1n` with its implicit 2 ps maximum step. All settings use the campaign’s solver tolerances.

| Circuit and corner | Maximum step (ps) | Whole-run peak (V) | Peak time (ns) | 0–2 ns peak (V) | Operating peak (V) |
|---|---:|---:|---:|---:|---:|
| Latch typ, 125 °C | 0.1 | 1.31676 | 0.13636 | 1.31676 | 1.31440 |
| Latch typ, 125 °C | 0.08 | 1.31692 | 0.13597 | 1.31692 | 1.31465 |
| Latch typ, 125 °C | 0.07 | 1.31702 | 0.13577 | 1.31702 | 1.31480 |
| Latch typ, 125 °C | 0.05 | aborted | — | — | — |
| CTLE wcs, −40 °C | 2 | 1.31673 | 6.10300 | 1.07619 | 1.31673 |
| CTLE wcs, −40 °C | 1 | 1.31674 | 6.10350 | 1.07619 | 1.31674 |
| CTLE wcs, −40 °C | 0.5 | 1.31682 | 6.10325 | 1.07619 | 1.31682 |
| CTLE wcs, −40 °C | 0.25 | 1.31684 | 6.10313 | 1.07619 | 1.31684 |

The hot-typical latch peak rises by 0.26 mV from 0.1 to 0.07 ps. At 0.05 ps the transient aborts at the initial point. The CTLE peak rises by 0.11 mV from 2 to 0.25 ps and occurs during the driven interval. The archived population margins of 2.08 mV and 3.15 mV apply at their respective campaign settings. One draw at each corner cannot bound the discretisation error in either population estimate.

## Scope and reproduction

The [result archive](results.tar.gz) contains each standalone deck, raw ngspice log, measured values and peak times (`peaks.json`), and per-card statistics (`summary.csv`). Each population statistic uses the converged readings for one card and one time interval. Aborted draws carry no voltage readings. There is no tail-probability estimate. The full PVT campaign has no grade restricted to the operating interval, and the cold latch and clock coverage remains open.

The [archived decks and requests](../20261215-165326-365d48c-mc/inputs.tar.gz) are from `365d48c`. The seeds come from each raw report’s `corners[].monte_carlo`. All 17 staged model sources matched the recorded hashes. The local ngspice 47 executable has SHA-256 `ac0358a190b4e7349223b0d49eb2e090a5a832275146ff7fa679e878e9ad39eb`. Its locally compiled `r3_cmc.osdi` has SHA-256 `cafa1a035fbe21e65c0c99304f1d6ef0ebb03ac97cbec190e797013e75086e4d`. The fleet used ngspice 47 with a different executable and OSDI build. Both single-draw baseline peaks also match the archive to its reported precision.

From the repository root, use a checkout provisioned by `scripts/setup-env.sh`. The following commands write to a fresh directory. The first two commands invoking the probe replay the full binding corner. Each subsequent case reruns only the selected draw.

```bash
source scripts/env.sh
runs=$(mktemp -d)
tar xzf sim/rx/records/20261215-165326-365d48c-mc/reports.tar.gz -C "$runs"
probe=sim/rx/records/20261229-232900-r3-timestep/probe.py
python3 -I "$probe" "$runs" "$runs/latch-bcs-base" latch-bcs --jobs 8
python3 -I "$probe" "$runs" "$runs/latch-bcs-pop-0.08" latch-bcs --step-ps 0.08 --jobs 8
python3 -I "$probe" "$runs" "$runs/latch-typ-0.1" latch-typ --draw 57
for step in 0.08 0.07 0.05; do
  python3 -I "$probe" "$runs" "$runs/latch-typ-$step" latch-typ --draw 57 --step-ps "$step"
done
python3 -I "$probe" "$runs" "$runs/ctle-wcs-2" ctle-wcs --draw 57
for step in 1 0.5 0.25; do
  python3 -I "$probe" "$runs" "$runs/ctle-wcs-$step" ctle-wcs --draw 57 --step-ps "$step"
done
```
