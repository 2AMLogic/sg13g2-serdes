# TX pad seam resistor geometry, 2026-12-11

`layout/analog/pads/regen.sh` at `f595801` generated `pad_esd.gds` with
SHA-256 `1389576a8fda5eeba6de4628cb6c7127d3cb434e15133e6c2514f174196c8590`.
Each leg uses one stripe with the width and length declared on its
schematic card. [TX pad schematic](../../../../../design/tx/netlists/pad_esd.spice) · [Geometry requests](pad_esd/compose.request.json)

The SG13G2 extractor found both `rsil` bodies on the same signal-net pairs
and with the same dimensions as the baseline. Width and length below are in
µm. Both devices extracted with their substrate on `vss`.

| Schematic card | Layout block | Signal nets | Baseline W × L | Regenerated W × L |
| --- | --- | --- | --- | --- |
| XRs0 | Rsp | cp → padp | 8.000 × 4.571 | 8.000 × 4.571 |
| XRs1 | Rsn | cn → padn | 8.000 × 4.571 | 8.000 × 4.571 |

`layout/analog/pads/verify.sh` ran the `sg13g2` deck with parasitics under
klt 0.9.0. The table uses `nets.a`, `nets.b`, `params.w_um` and `params.l_um`
from the two reports. [Baseline extraction](../2026-12-11-t040844-b2863e7/extract-pad_esd.json) · [Regenerated extraction](extract-pad_esd.json) · [Analog top record](../../../top/records/2026-12-11-t114122-f595801/record.md)
