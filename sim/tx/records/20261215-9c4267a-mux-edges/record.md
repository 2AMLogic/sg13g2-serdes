# Paired TX mux switching simulation, 2026-12-15 (#249)

At `tt_typ`, 1.200 V, −40 °C, the ±30 mV fall takes 11.3485 ps on the
production baseline and 11.3565 ps with the load-return bypass. The earlier
fleet comparison selected each threshold independently after 6 ns and paired
crossings from different clock cycles in 13 baseline and 14 corrected corners.
This local replay supersedes those timing figures.

Both runs use the original 5 GHz, 0.4 Vpp-per-input clock, A held high and B
held low, the production predriver load and the same 45 PVT corners. The decks
match the archived fleet deck hashes. Their sole circuit difference is the
58 × 58 µm capacitor between `vlm` and `vss`. Both runs use the same revised
measurement request. Collector maxima, average mux output common mode, average
total supply current and differential extrema retain their 6–10 ns window.

For timing, ngspice searches for both rising crossings within 6.0–6.2 ns and
both falling crossings within 6.1–6.3 ns. Each window spans one clock period
and starts on the opposite output phase. The comparator requires the trigger
to precede the target by less than one 100 ps unit interval. All 43 switching
corners satisfy this check on both edges of both decks. At `ss_wcs`, 1.080 V,
−40 °C and 27 °C, both decks miss the thresholds and report an error (#336).

Across 45 paired corners the largest absolute change in differential
peak-to-peak swing is 0.272 mV (`ss_wcs`, 1.320 V, 125 °C). Across the 86
paired durations the largest absolute change is 0.0228 ps (`ss_wcs`, 1.080 V,
125 °C, falling). There are zero regressions under the existing status,
5% swing-loss and 5 ps edge-growth checks. These are schematic simulations.
[Per-corner comparison](corrected/compare-vs-baseline.md) ·
[Baseline report](baseline/tx_mos_mux2to1_cml.report.json) ·
[Corrected report](corrected/tx_mos_mux2to1_cml.report.json)

## Replay

From the repository root after `scripts/setup-env.sh`, run the archived inputs
with the original local klt 0.9.0 and ngspice 47. Each klt command exits 4
because of the two #336 errors. The comparator exits 0 for this pair.

```sh
source scripts/env.sh
record=sim/tx/records/20261215-9c4267a-mux-edges
scratch=$(mktemp -d)
for cell in baseline corrected; do
    mkdir "$scratch/$cell"
    cp "$record/$cell/"*.sp "$record/$cell/"*.request.json "$scratch/$cell/"
    rc=0
    uvx --from klayout-tools==0.9.0 klt sim --backend local-parallel --max-workers 4 \
        --report-out "$scratch/$cell/tx_mos_mux2to1_cml.report.json" \
        "$scratch/$cell/tx_mos_mux2to1_cml.request.json" || rc=$?
    test "$rc" -eq 4 || exit 1
done
python3 -I sim/tx/compare_mux_bench.py "$scratch/baseline" "$scratch/corrected"
```
