# RX core regeneration after the PR #387 merge, 2026-12-11

Regenerated on the merge of `main` (including #387) into the PMOS-repair branch for #382. This record covers the stream the committed signoff evidence binds to: `rx_core.gds` with SHA-256 `d152e86fa04b3414fa398c0572f389ea3f03e7fb28086765b2c13417c8aff5af`. It supersedes the [2a928b2 record](../2026-12-11-t062500-2a928b2/record.md), whose PMOS repair and D/G/S/B narrative carry over as shown below.

## Curated and foundry DRC

Both tables come from the saved per-leaf reports in this directory (`drc.report.json`, `foundry-drc.report.json`).

| Cell | Curated DRC | Foundry main table | `sg13g2_maximal` |
|---|---|---|---|
| [clk_buf_quad](clk_buf_quad/foundry-drc.report.json) | clean | empty | empty |
| [ctle](ctle/foundry-drc.report.json) | clean | empty | empty |
| [latch_cml](latch_cml/foundry-drc.report.json) | clean | empty | empty |
| [lvl_cml2cmos](lvl_cml2cmos/foundry-drc.report.json) | clean | empty | `Act.c` 5, `Gat.c` 7 |

The `Act.c` and `Gat.c` markers on `lvl_cml2cmos` are the same counts the 2a928b2 record reports, and sit on NMOS gates.

## Foundry LVS and PMOS terminals for `lvl_cml2cmos`

The earlier extraction was bound to the superseded stream (`5da79663…`). The extraction was re-run on the shipped leaf stream: KLayout 0.30.12, IHP v0.3.0 `sg13g2.lvs`, flat mode, simplification on, reference from `layout/analog/top/lvs/gen_reference.py`, the replay recipe in the [assembly record](../../../top/records/2026-12-11-t062542-2a928b2/record.md#replay). The runset reports `Congratulations! Netlists match.` The extracted SPICE is [lvl_cml2cmos/foundry-extracted.cir](lvl_cml2cmos/foundry-extracted.cir).

| Input | SHA-256 |
|---|---|
| `lvl_cml2cmos.gds` | `2fc01b2ac971901fd05c9fc0b8722e2650da7cb707e4107032fdf0ec8d605b82` |
| projected leaf reference SPICE | `281454fed58392a80aad4a8f083f351dcf548351fb7da53f6b2b2341b297c666` |
| `foundry-extracted.cir` | `d9063952b240b68ce1d7e9cbece78d086e3a535184c03eaa329de10838574cd7` |

| Schematic instance | Extracted instance | Schematic D G S B | Extracted D G S B | Width (µm) |
|---|---|---|---|---:|
| `XMp1` | `M$7` | x x vdd vdd | vdd x x vdd | 4 |
| `XMp2` | `M$8` | y x vdd vdd | vdd x y vdd | 4 |
| `XMpi1` | `M$6` | z y vdd vdd | vdd y z vdd | 2 |
| `XMpi2` | `M$9` | op z vdd vdd | vdd z op vdd | 4 |

All channel lengths are 0.13 µm. The extractor lists the interchangeable source and drain in the opposite order from the schematic, as in the earlier record.

## Equivalence with the 2a928b2 leaf

The 2a928b2 and 69fc7eb `lvl_cml2cmos` streams differ in SHA-256 only. [xor_layers.rb](xor_layers.rb) flattens the `lvl_cml2cmos` cell of both streams and XORs every layer present in either one:

```sh
klayout -b -rd old=layout/analog/rx/records/2026-12-11-t062500-2a928b2/lvl_cml2cmos.gds \
  -rd new=layout/analog/rx/records/2026-12-11-t071715-69fc7eb/lvl_cml2cmos.gds \
  -rd cell=lvl_cml2cmos -r layout/analog/rx/records/2026-12-11-t071715-69fc7eb/xor_layers.rb
```

It reports `layers_compared=14 total_xor_polygons=0`, with equal bounding boxes `(450,-6550;37400,18400)`. The new extracted SPICE also equals the old one line for line apart from the timestamp header. The nine part cells were not XORed separately here.
