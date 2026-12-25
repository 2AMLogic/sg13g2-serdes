# Routed analog top with no curated DRC marker, 2026-12-25 (issue #456)

`layout/analog/top/regen.sh` at `edb8d3a` assembled `serdes_analog_top.gds`
(SHA-256 `c4ad16503f7a950eb09d9025c5dd44aceaf4d5c77bab908c90acf54cd7a6c5c6`)
from these committed leaf records ([hashes and connectivity](summary.json)):

- TX [`2026-12-21-t030804-7e16089`](../../../tx/records/2026-12-21-t030804-7e16089/record.md)
- RX [`2026-12-15-t193038-99310ff`](../../../rx/records/2026-12-15-t193038-99310ff/record.md)
- pads [`2026-12-25-t100935-a1e244f`](../../../pads/records/2026-12-25-t100935-a1e244f/record.md)

It supersedes `2026-12-11-t120604-6820176`, which stays unchanged.

## DRC

`klt drc --deck sg13g2` (klayout-tools 0.10.0, deck `sha256:9ba87a3f…`,
KLayout 0.30.14): `clean`, 0 violations, 68 rules checked, none skipped, no
waiver. [Report](drc.json). `clean` holds within the deck's scope only: the
report lists the unmodeled `LU.*`/`Pad.*` rules and the unchecked `NW.b1` and
`pSD.c`/`c1`/`d`/`d1` rules. The IHP foundry DRC deck was not run on the top.

## What drew the old markers

The superseded top read 21 markers under this deck.

| Count | Rule | Cause | Change |
|---|---|---|---|
| 4 | `metal2.space.1` | an assembler landing 0.15 µm from the same net's `lvl_cml2cmos` metal | the assembler rejects a landing that breaks width or space in its net's merged metal |
| 1 | `metal3.space.1` | the same, 0.12 µm from `tx_lvl_cml2cmos` metal | the same |
| 8 | `topmetal1.width.1` | a 1.26 µm TopMetal1 landing pad stepping off the 1.64 µm `mux2to1_cml` capacitor plates | TopMetal1 pads are 1.64 µm (the rule's minimum width) and pass the same check |
| 8 | `cont.ongrid.1` | resistor cells generated at klt 0.9.0 in `pad_esd` | new pads record |

No leaf generator, device size or schematic changed. A TopMetal1 landing may
now overhang a capacitor's top plate. The added capacitance on `ckp`/`ckn` has
not been extracted.

## Negative controls

Scratch copies of this GDS, same deck, not committed:

- adding the old Metal2 landing box brings back 1 `metal2.space.1`;
- adding the old Metal3 landing box brings back 1 `metal3.space.1`;
- replacing one TopMetal1 pad with the old 1.26 µm box brings back 2
  `topmetal1.width.1`.

Disabling the assembler's merged-metal check in a scratch copy of the generator
gives 4 `metal2.space.1` and 1 `metal3.space.1`; restoring the 1.26 µm pad (with
the check bypassed on TopMetal1) gives 8 `topmetal1.width.1`. The old
`pad_esd` stream reads 8 `cont.ongrid.1`.

## Other checks on this GDS

- A second run of the generator gives an empty per-layer XOR against it
  (43 layers).
- `check_resistors.py --scope assembled-pad`: the four RX pad resistors are
  within ±0.10 % with substrate `vss` ([readback](rx-pad-resistors.csv)).
- Strict foundry LVS at klt 0.10.9: `match`, 259/259 devices, 177/177 nets,
  37/37 pins ([report](../../../../../manifests/evidence/item4.analog.json),
  [request](../../lvs/top.request.json)).
- ERC supply run: `clean`
  ([record](../../erc-records/2026-12-25-t101329-edb8d3a/record.md)).

Geometry and connectivity results only; nothing here is a measurement, and the
spec is PROPOSED (#2).
