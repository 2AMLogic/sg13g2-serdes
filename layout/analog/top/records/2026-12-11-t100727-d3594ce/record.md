# Assembled RX pad resistor readback, 2026-12-11

`layout/analog/top/regen.sh` at `d3594ce` produced
`serdes_analog_top.gds` with SHA-256 `fe996ef81703bc4eb1bfdb3f94abe7fd2055991247c812d28302e9e82227870e`.
Its recorded RX pad input is `2026-12-11-t100723-d3594ce/rx_term_pad.gds`,
SHA-256 `617b9b8fafbc98f95382467b1c0bbcbd9cbf3069e5f00ab57a72a88372fa5d39`. This matches the regenerated pad byte
for byte. The saved top has one metal component per net across all 37
external nets. [Assembly sources and connectivity](summary.json) · [Pad record](../../../pads/records/2026-12-11-t100723-d3594ce/record.md)

## Flat foundry extraction

These are the four resistor cards touching the external RX pad nets in the
IHP v0.3.0 flat, unsimplified extraction of the whole assembly. Both ends
identify the schematic device. Each third terminal resolves to `vss`.

```spice
R$390 padp|rx_padp rx_vcm|vcm vss rsil w=1u l=5.975u ps=0u b=0 m=1
R$391 padn|rx_padn rx_vcm|vcm vss rsil w=1u l=5.975u ps=0u b=0 m=1
R$400 padp|rx_padp inp vss rsil w=8u l=3.295u ps=0u b=0 m=1
R$401 padn|rx_padn inn vss rsil w=8u l=3.295u ps=0u b=0 m=1
```

The per-device comparison checks model, L, W, bends and multiplicity.
ngspice 47 used the extracted dimensions with `r3_cmc`, `res_typ`, 27 °C
and 1 mV. All four meet ±0.10%. [Measured V/I and errors](rx-pad-resistors.csv)

```sh
source scripts/env.sh
python3 -I layout/analog/rx/check_resistors.py --scope assembled-pad \
  layout/analog/top/records/2026-12-11-t100727-d3594ce/serdes_analog_top.gds
```

The layout attestation passed 3/3 checks. The top's curated DRC reports 13
markers and the full foundry LVS comparison reports `mismatch` (#128).
[DRC report](drc.json) · [LVS request](../../lvs/top.request.json)
