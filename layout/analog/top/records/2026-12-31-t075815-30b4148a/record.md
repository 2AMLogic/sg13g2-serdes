# Routed analog top with the wider mux first inverters

`layout/analog/top/regen.sh` assembled the [TX core record](../../../tx/records/2026-12-31-t072901-30b4148a/record.md) (issue #520) with the RX and pad records identified in [summary.json](summary.json). The only source change against `2026-12-27-t193109-5689840b` is `mux2to1_cml`: `XMP1*` 8 to 12 µm and `XMN1*` 4 to 6 µm, which makes that cell 2 µm taller. The routed GDS SHA-256 is `aa4bd63eb438412fa3abcdbc3e6a9a5ec934a1afb0b03c3b91eb19d0c68d737a`.

The curated DRC report is [drc.json](drc.json). Strict foundry-runset LVS at klt 0.10.9 returned `match` ([LVS record](../../lvs/record.md)). The [ERC supply report](../../erc-records/2026-12-31-t080051-30b4148/record.md) covers this GDS. The foundry DRC deck, 5 GHz parasitics and any switching claim are outside these checks.
