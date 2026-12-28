# Routed analog top with the re-sized CTLE, 2026-12-27 (#475)

`layout/analog/top/regen.sh` at `4715a07` assembled `serdes_analog_top.gds`
(SHA-256 `17d8fba41d4d20a8a942ba014b0c5973374cf37509509d92c2cf47649e4c60f9`)
from these committed leaf records ([hashes and connectivity](summary.json)):

- TX [`2026-12-21-t030804-7e16089`](../../../tx/records/2026-12-21-t030804-7e16089/record.md)
- RX [`2026-12-27-t013419-4715a07`](../../../rx/records/2026-12-27-t013419-4715a07/record.md)
- pads [`2026-12-25-t100935-a1e244f`](../../../pads/records/2026-12-25-t100935-a1e244f/record.md)

It supersedes `2026-12-25-t101217-edb8d3a`, which stays unchanged.

## Checks on this GDS

- `klt drc --deck sg13g2` (0.10.0): `clean`, 0 violations ([report](drc.json)).
  Coverage lists are identical to the superseded top's report. The IHP foundry
  DRC deck was not run on the top.
- Strict foundry LVS at klt 0.10.9: `match`, 259/259 devices, 177/177 nets,
  37/37 pins ([report](../../../../../manifests/evidence/item4.analog.json),
  [request](../../lvs/top.request.json)).
- `check_resistors.py --scope assembled-pad`: the four RX pad resistors read
  within 0.03 % ([readback](rx-pad-resistors.csv)).
- ERC supply run: `clean`
  ([record](../../erc-records/2026-12-27-t013607-4715a07/record.md)).

The negative controls of earlier records were not repeated on this GDS.
Geometry and connectivity results only; nothing here is a measurement, and the
spec is PROPOSED (#2).

## Erratum (2026-12-27, PR #486)

The live LVS request and manifest now bind the [revised routed top](../2026-12-27-t021727-0f02c15/record.md). The GDS hash and results above describe the prior 26 µm CTLE assembly.
