# RX termination pad, 2026-12-11

`layout/analog/pads/regen.sh` at `d3594ce` generated `rx_term_pad.gds`
with SHA-256 `617b9b8fafbc98f95382467b1c0bbcbd9cbf3069e5f00ab57a72a88372fa5d39`. The generator read
`design/rx/netlists/rx_term_pad.spice` and selected one straight rsil stripe
per schematic resistor. The drawn-metal check found seven nets on seven
components. The klt 0.9.0 curated DRC reported zero markers on the RX pad.
[Design rule and reference cards](../../../rx/resistor-sizing.md#rx-pad-terminations-and-series-resistors) · [DRC report](drc-rx_term_pad.json)

## Nominal resistance

The IHP v0.3.0 foundry extractor (KLayout 0.30.12, flat, simplification
disabled) found four rsil devices with `b=0 m=1`. Matching by both signal
nets gave 5.975 × 1 µm on each pad-to-VCM path and 3.295 × 8 µm on each
pad-to-input path (L × W). All four share the leaf-local substrate
`\$1`. [Extracted SPICE](foundry-extracted.cir)

ngspice 47 with the pinned `r3_cmc` model at `res_typ`, 27 °C and 1 mV
measured 50.004902 Ω on Rtp/Rtn and 4.000935 Ω on Rsp/Rsn. The prior
stream measured 58.020588 Ω and 5.114651 Ω under the same conditions.
The largest new error is +0.023379%, within the ±0.10% nominal tolerance.
[Four device measurements](resistors.csv) · [Assembled VSS check](../../../top/records/2026-12-11-t100727-d3594ce/record.md)

From the repository root with the pinned PDK and OSDI installed, replay the
measurements with

```sh
source scripts/env.sh
python3 -I layout/analog/rx/check_resistors.py --scope pad \
  layout/analog/pads/records/2026-12-11-t100723-d3594ce/rx_term_pad.gds
```

**Erratum (2026-12-11, PR #408).** The assembly with localised pin labels
supersedes the t100727 assembly cited above. Its flat extraction resolves all
four RX resistor substrates to `vss`. The nominal readback gives 50.004902 Ω
for each termination and 4.000935 Ω for each series resistor.
[Assembly record](../../../top/records/2026-12-11-t103428-d3594ce/record.md) · [Four-device readback](../../../top/records/2026-12-11-t103428-d3594ce/rx-pad-resistors.csv)
