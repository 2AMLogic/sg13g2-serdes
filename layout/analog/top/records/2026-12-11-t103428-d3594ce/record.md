# Assembled RX pad resistor readback on the label-localised top, 2026-12-11

`layout/analog/top/regen.sh` at `d3594ce`, with #405's label localisation merged
from `main`, produced `serdes_analog_top.gds` with SHA-256
`d063fb3ba23513d54f92b043b90e83e6c4e42988819f2473ba53f7e33928545f`. It supersedes
`2026-12-11-t100727-d3594ce`, which predates that merge (its nested pin names
sit on the connected text layer; its record is unchanged). The RX pad input is
the unchanged `2026-12-11-t100723-d3594ce/rx_term_pad.gds`. [Assembly sources and connectivity](summary.json)

## Flat foundry extraction

The flat, unsimplified IHP v0.3.0 extraction now names only the 37 external
nets, so the core-side ends of the two series resistors are anonymous. The
readback binds each to `inp` or `inn` by the polarity of the external pad net
at its other end; it no longer proves those two core-side net names, and the
width check (8 µm series, 1 µm termination) separates the device pairs.

```spice
R$390 rx_padp rx_vcm vss rsil w=1u l=5.975u ps=0u b=0 m=1
R$391 rx_padn rx_vcm vss rsil w=1u l=5.975u ps=0u b=0 m=1
R$400 rx_padp <anonymous> vss rsil w=8u l=3.295u ps=0u b=0 m=1
R$401 rx_padn <anonymous> vss rsil w=8u l=3.295u ps=0u b=0 m=1
```

Under ngspice 47, `r3_cmc`, `res_typ`, 27 °C and 1 mV all four meet ±0.10%,
with the same values as the superseded record. [Measured V/I and errors](rx-pad-resistors.csv)

```sh
source scripts/env.sh
python3 -I layout/analog/rx/check_resistors.py --scope assembled-pad \
  layout/analog/top/records/2026-12-11-t103428-d3594ce/serdes_analog_top.gds
```

The layout attestation passed 3/3 checks. The curated DRC reports the same 13
markers (8 `topmetal1.width.1`, 4 `metal2.space.1`, 1 `metal3.space.1`) and the
full foundry LVS comparison reports `mismatch` (#128); the request SHA-256 is
`a28f660969ac57da1002d2ae8cb1121ecec73588c8ee1ff637ab4a36ff38b791`.
[DRC report](drc.json) · [LVS request](../../lvs/top.request.json)
