# TX core PMOS repair, 2026-12-11

Generated from [the TX schematic](../../../../../design/tx/netlists/tx_top.spice) at `2a928b2` with klt 0.9.0 and KLayout Python 0.30.14. Each PMOS part has 0.30 µm of pSD around its active, 0.31 µm of LV NWell enclosure and 0.18 µm gate end caps. The routing and body-tie checks read the composed cells back from GDS.

Each FFE slice has a local VDD well tie. The TX level shifter places its tie above XMNb to keep every PMOS within 20 µm. Each mux half has its own VDD-tied well.

## Foundry DRC

The IHP v0.3.0 main table is clear on all 6 leaves. Each report includes the GDS and rule-deck hashes. The maximal-table columns below compare against the [previous TX record](../2026-12-11-t043242-c1456fd/record.md).

| Cell | Maximal rule | Before | After |
|---|---|---:|---:|
| [ffe_en](ffe_en/foundry-drc.report.json) | `Act.c` | 9 | 6 |
|  | `Gat.c` | 9 | 6 |
|  | `NW.d` | 8 | 0 |
|  | `NW.e` | 9 | 0 |
|  | `Rsil.e` | 48 | 48 |
| [mux2to1_cml](mux2to1_cml/foundry-drc.report.json) | `Act.c` | 28 | 16 |
|  | `Gat.c` | 28 | 16 |
|  | `NW.d` | 4 | 0 |
|  | `Rppd.b` | 8 | 8 |
|  | `Rsil.e` | 22 | 22 |
|  | `Sal.c` | 4 | 4 |
|  | `Sal.e` | 4 | 4 |
|  | `pSD.n` | 8 | 8 |
| [tx_lvl_cml2cmos](tx_lvl_cml2cmos/foundry-drc.report.json) | `Act.c` | 13 | 8 |
|  | `Gat.c` | 13 | 8 |
|  | `NW.d` | 16 | 0 |
|  | `NW.e` | 13 | 0 |
|  | `Rppd.b` | 4 | 4 |
|  | `Sal.c` | 2 | 2 |
|  | `Sal.e` | 2 | 2 |
|  | `pSD.n` | 4 | 4 |

The remaining `Act.c` and `Gat.c` markers are on NMOS gates. The resistor markers, including `pSD.n` on the rppd body, were present in the baseline with the same counts.

## Foundry LVS

KLayout 0.30.12 ran the IHP v0.3.0 runset in flat mode with simplification enabled on layout and reference. The table links to the extracted SPICE for each complete leaf.

| Cell | Reference PMOS | Extracted PMOS | Whole-leaf LVS |
|---|---:|---:|---|
| [ffe_en](ffe_en/foundry-extracted.cir) | 3 | 3 | mismatch |
| [mux2to1_cml](mux2to1_cml/foundry-extracted.cir) | 4 | 4 | mismatch |
| [tx_lvl_cml2cmos](tx_lvl_cml2cmos/foundry-extracted.cir) | 3 | 3 | match |

Each extracted device has the schematic gate, bulk and pair of diffusion nets. The writer orders the interchangeable source and drain as shown. All channel lengths are 0.13 µm.

| Cell | Schematic instance | Extracted instance | Schematic D G S B | Extracted D G S B | Width (µm) |
|---|---|---|---|---|---:|
| ffe_en | `XMPi0` | `M$7` | enb0 en0 vdd vdd | vdd en0 enb0 vdd | 1 |
| ffe_en | `XMPi1` | `M$8` | enb1 en1 vdd vdd | vdd en1 enb1 vdd | 1 |
| ffe_en | `XMPi2` | `M$9` | enb2 en2 vdd vdd | vdd en2 enb2 vdd | 1 |
| mux2to1_cml | `XMP1a` | `M$23` | mida nca vdd vdd | vdd nca mida vdd | 8 |
| mux2to1_cml | `XMP2a` | `M$25` | sqa mida vdd vdd | vdd mida sqa vdd | 16 |
| mux2to1_cml | `XMP1b` | `M$17` | midb ncb vdd vdd | vdd ncb midb vdd | 8 |
| mux2to1_cml | `XMP2b` | `M$19` | sqb midb vdd vdd | vdd midb sqb vdd | 16 |
| tx_lvl_cml2cmos | `XMP1` | `M$10` | d1 d1 vdd vdd | vdd d1 d1 vdd | 8 |
| tx_lvl_cml2cmos | `XMP2` | `M$12` | o1 d1 vdd vdd | vdd d1 o1 vdd | 8 |
| tx_lvl_cml2cmos | `XMP3` | `M$9` | out o1 vdd vdd | vdd o1 out vdd | 4 |

| Cell | Input GDS SHA-256 | Projected leaf SPICE SHA-256 |
|---|---|---|
| ffe_en | `5dd16b01e48dd09eacab3a2b13e36cc7ea29ffcaf3a42e00f3b98db1731f4525` | `fd1dec8b1f7fe5489b7d2ab778a5d7e1baa1b07ff570c5b0a981bf853de5bdd6` |
| mux2to1_cml | `3856166efe81734168949abb930fae173c88444849249f7c91c63afeec7af95d` | `f581c7ff02ab92b82467d4aca4832ee61eb2a4f61d3058278343fc5bbfa212bc` |
| tx_lvl_cml2cmos | `bc7ca38de9775575ab14c9788bcd34a451cf604546d1cfcba8613e0c04ad192b` | `87d1e3b20f9f744c15ed09f17d0f254f3d6ea8ecf1a83fb45182b70af423cafe` |

The [assembly record](../../../top/records/2026-12-11-t062542-2a928b2/record.md) includes the runset replay and the hierarchy-weighted census.

## Erratum (2026-12-27, issue #336, PR #491, commit 5689840b)

The `design/tx/netlists/mux2to1_cml.spice` sha256 `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f` cited in this record are the **8 µm** revisions: both second-inverter NMOS devices of `mux2to1_cml` were `w=8u`. Commit `5689840b` (2026-12-27, *fix(tx): adopt the 6 µm second-inverter NMOS in the mux cell*; issue #336, the operator ruling of 2026-12-03 on DR-015) narrows `XMN2a` and `XMN2b` to 6 µm. The change is substantive, not a comment edit; no other device changes. The only other changed lines are header comments (a new `** klt-netlist-inputs:` line and the `** sch_path:` / `** sym_path:` paths).

    -XMN2a sqa mida vss vss sg13_lv_nmos w=8u l=0.13u ng=2 m=1
    +XMN2a sqa mida vss vss sg13_lv_nmos w=6u l=0.13u ng=2 m=1
    -XMN2b sqb midb vss vss sg13_lv_nmos w=8u l=0.13u ng=2 m=1
    +XMN2b sqb midb vss vss sg13_lv_nmos w=6u l=0.13u ng=2 m=1

Cited -> committed (`5689840b`):

- `design/tx/netlists/mux2to1_cml.spice`: `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f` -> `3086fc3d18fdcf8fa09bb2b35304fe4a7d45d29120b23113d71149c630eddd5e`

The citation is the `reference_sha256` this record's `mux2to1_cml/lvs.report.json` records for `design/tx/netlists/mux2to1_cml.spice`, the standalone reference subcircuit that report compares against. The GDS in this record remain the 8 µm layouts and the report keeps its recorded reference hash; it describes the 8 µm cell. The newest TX record, `layout/analog/tx/records/2026-12-27-t192607-5689840b/`, is generated from the 6 µm netlist (`3086fc3d18fdcf8fa09bb2b35304fe4a7d45d29120b23113d71149c630eddd5e`), reads `XMN2a` and `XMN2b` back at 6 µm and carries the per-cell DRC and LVS evidence for the adopted cell.

Nothing in this record was re-simulated and no number in it changes. The original text is left as recorded.

## Erratum (2026-12-31, issue #520)

Issue #520 widens the first squarer inverter of `mux2to1_cml` (`XMP1a`/`XMP1b` 8 to 12 µm, `XMN1a`/`XMN1b` 4 to 6 µm), so the following pinned inputs changed. The change is substantive.

- `design/tx/netlists/mux2to1_cml.spice`: `3086fc3d18fdcf8fa09bb2b35304fe4a7d45d29120b23113d71149c630eddd5e` -> `b3642d0421fc2cd406e0d3da4fb4b4382678f87d8e8e5e651afb8fa7eee55da6`

The figures in this record describe the cell and files as they were at its cited hashes. Nothing here was re-simulated and the original text is unchanged. Evidence for the current cell at 0.400 Vpp is in `sim/tx/records/20261231-074500-30b4148a-mux-inv1/`.
