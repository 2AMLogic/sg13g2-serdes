# Routed analog top with the 6 µm mux second-inverter NMOS

`layout/analog/top/regen.sh` at `5689840b` assembled the [TX core record](../../../tx/records/2026-12-27-t192607-5689840b/record.md) with the RX and pad records identified in [summary.json](summary.json). The routed GDS SHA-256 is `2db045afaa3d354b1f6ffacc837cf3a3fdcf5389f0abf685aefe40da81a0217a`.

Against `2026-12-27-t021727-0f02c15` the only change is `mux2to1_cml`: `XMN2a` and `XMN2b` are 6 µm (issue #336), which makes that cell 1.0 µm shorter, so the two mux instances are 95.14 µm high instead of 96.14. Every other placement, the top bbox (x -9.25 .. 1305.19, y 0 .. 493.84 µm) and the connectivity counts (`summary.json`: 37 nets, 156 pins, 37 components on the top; 34 and 35 on the TX and RX partitions) are unchanged.

The curated SG13G2 DRC deck returned [zero violations](drc.json); its coverage lists equal the superseded record's. Strict foundry-runset LVS at klt 0.10.9 matched 259 devices, 177 nets and 37 pins against the reference regenerated from the TX and RX netlists ([LVS record](../../lvs/record.md)). The [ERC supply report](../../erc-records/2026-12-27-t193303-5689840/record.md) covers this GDS. The foundry DRC deck, extracted parasitics at 5 GHz and any switching claim are outside these checks.
