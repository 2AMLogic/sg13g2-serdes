# Routed analog partition PMOS census, 2026-12-11

The IHP foundry runset extracts **30 `sg13_lv_pmos`** on the routed stream. Its simplified TX/RX SPICE reference also has 30. The previous layout had zero with the same settings. The whole-partition verdict is still **mismatch** and remains tracked in #128. [Current LVS report](../../../../../manifests/evidence/item4.analog.json) · [Baseline report at ac72849](https://github.com/2AMLogic/sg13g2-serdes/blob/ac7284951c75fe751816f7ba81675ed0a730ec3a/manifests/evidence/item4.analog.json)

| Schematic leaf | PMOS per leaf | Instances | Routed total |
|---|---:|---:|---:|
| TX `ffe_en` | 3 | 1 | 3 |
| TX `mux2to1_cml` | 4 | 2 | 8 |
| TX `tx_lvl_cml2cmos` | 3 | 1 | 3 |
| RX `lvl_cml2cmos` | 4 | 4 | 16 |

The generator at `2a928b2` assembled the regenerated cores and the pad streams on build base `ac72849`. The saved GDS SHA-256 is `6dd448026ecce8b73b69bb54be0e1c5c0d8b8d09e4d37f9a494c6d13fbe77019`. The top summary identifies all four input streams by path and SHA-256. [Assembly summary](summary.json)

The connectivity check reopened the stream and found 34 distinct components on 34 TX nets, 35 on 35 RX nets, and 37 on 37 assembly nets. Per-device D/G/S/B comparisons, the foundry-extracted leaf SPICE and the main and maximal DRC tables are in the [TX record](../../../tx/records/2026-12-11-t062500-2a928b2/record.md) and [RX record](../../../rx/records/2026-12-11-t062500-2a928b2/record.md).

## Replay

From the repository root with the pinned klt environment and IHP-Open-PDK v0.3.0, check the saved top, then run the existing top LVS request. The report records KLayout 0.30.12, the runset hash and the GDS and schematic input hashes. The runset's default simplification combines parallel fingers on layout and reference. The final command exits 3 for the observed whole-partition mismatch.

```sh
.venv/bin/python -I layout/analog/top/gen_analog_top.py --check \
  layout/analog/top/records/2026-12-11-t062542-2a928b2/serdes_analog_top.gds
(cd layout/analog/top/lvs && \
  ../../../../.venv/bin/klt lvs top.request.json --format json)
```

For a leaf, take its complete subcircuit from the same runset reference generated from the committed schematics. Substitute the corresponding partition and cell in the example. The extracted SPICE gives the physical D/G/S/B order including source/drain swaps.

```sh
cell=ffe_en
side=tx
gds="layout/analog/$side/records/2026-12-11-t062500-2a928b2/$cell.gds"
scratch=$(mktemp -d)
python3 -I layout/analog/top/lvs/gen_reference.py |
  awk -v cell="$cell" '$1 == ".subckt" {on=($2 == cell)} on {print} $1 == ".ends" {on=0}' \
  > "$scratch/ref.cir"
klayout -b -r "$PDK_ROOT/ihp-sg13g2/libs.tech/klayout/tech/lvs/sg13g2.lvs" \
  -rd input="$gds" -rd topcell="$cell" -rd schematic="$scratch/ref.cir" \
  -rd run_mode=flat -rd no_simplify=false -rd top_lvl_pins=false \
  -rd report="$scratch/leaf.lvsdb" -rd target_netlist="$scratch/extracted.cir"
```

## Erratum, 2026-12-11

The "Current LVS report" link above resolves to `manifests/evidence/item4.analog.json` at the head of the branch, which now describes the [t071750-69fc7eb](../2026-12-11-t071750-69fc7eb/record.md) stream (`6db85ac8…`), not the `6dd44802…` stream this record describes. This record's own figures (30 PMOS in layout and reference, 34/35/37 connectivity components) stand for its own stream. The record bound to the committed evidence is [t071750-69fc7eb](../2026-12-11-t071750-69fc7eb/record.md), added by the PR #391 review fix.
