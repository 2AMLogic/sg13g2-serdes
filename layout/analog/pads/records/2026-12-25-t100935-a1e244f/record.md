# Pad cells regenerated at klt 0.10.0, 2026-12-25 (issue #456)

`layout/analog/pads/regen.sh` at `a1e244f`, run with the pinned
`klayout-tools==0.10.0`, generated both pad cells from unchanged schematic
cards and an unchanged generator.

| Stream | SHA-256 |
| --- | --- |
| `pad_esd.gds` | `ec8a716c39ae47dbe332537791080951f437201293e212f6ef149f28a5f544cc` |
| `rx_term_pad.gds` | `833968a36f642cee5340b7fb0779d0fdd10ed35899621a632fc592ee3f59aef0` |

**Why.** The `pad_esd` stream of
[2026-12-11-t114105-f595801](../2026-12-11-t114105-f595801/record.md) holds
resistor cells generated at klt 0.9.0 and carries 8 `cont.ongrid.1` markers
under the pinned deck. Under the same deck (`sg13g2`,
`sha256:9ba87a3f…`, KLayout 0.30.14) both cells here read `clean`, 0 markers:
[pad_esd](drc-pad_esd.json), [rx_term_pad](drc-rx_term_pad.json).

**Geometry delta** against `2026-12-11-t114105-f595801`, per-layer XOR of the
flattened cells: `pad_esd` differs on `Cont` (6/0) only, 4 polygons, where
the far-end contacts of `Rsp` and `Rsn` move 1 nm onto the 5 nm grid.
`rx_term_pad` is identical. No device size changed.

**Resistor values.** `layout/analog/rx/check_resistors.py --scope pad` on
`rx_term_pad.gds` (foundry extractor and pinned `r3_cmc` model, `res_typ`,
27 °C) gives 50.004902 Ω on Rtp/Rtn and 4.000935 Ω on Rsp/Rsn, within ±0.10 %:
[four devices](resistors.csv). The curated extraction of `pad_esd` finds the
two `rsil` bodies at 8.000 × 4.571 µm with substrate `vss`
([report](extract-pad_esd.json)).

The extraction reports come from `layout/analog/pads/verify.sh`. Simulated and
extracted values only; nothing here is a measurement, and the spec is PROPOSED.
