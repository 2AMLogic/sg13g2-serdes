# TX core record, 2026-12-31 (built on 30b4148a, directory `t072901`)

Append-only. Re-run with `layout/analog/tx/scripts/tx-core-regen.sh` into a new
dated directory, then `scripts/analog-lvs-regen.sh tx` and
`scripts/analog-foundry-drc.sh tx`. Supersedes
`2026-12-27-t192607-5689840b` as the newest TX record. Generated from
[the TX netlist](../../../../../design/tx/netlists/tx_top.spice) (sha256
`edd0a923a1170ef7725812d4746bdf1d70f8790568fd9d35bdd4daa99b9a7c50`), as
changed for issue #520 on top of `30b4148a`.

## Change (issue #520)

`XMP1a` / `XMP1b` of `mux2to1_cml` go from 8 to 12 um and `XMN1a` / `XMN1b`
from 4 to 6 um (two fingers each). [Extracted netlist](mux2to1_cml/extracted.cir)
reads them back as 2 x 6 um and 2 x 3 um
([report](mux2to1_cml/extract.report.json)). The generator and klt pin (0.10.0)
are unchanged. `mux2to1_cml` grows 2.0 um in height (bbox y1 18.44 to 20.44 um);
the other five cells are XOR-identical to the superseded record.

## Checks

- Curated DRC: clean on all six cells.
- LVS: `tx_lvl_cml2cmos` and `ffe_en` match; the four HBT cells are
  informational only (no `npn13G2` extraction at this pin).
- Foundry deck: main table clear on all six; `sg13g2_maximal` markers remain
  (`mux2to1_cml`: the same per-rule counts as the superseded record). Not
  claimed clean under the maximal deck.

No parasitic or 5 GHz claim. Switching evidence is the schematic record
`sim/tx/records/20261231-074500-30b4148a-mux-inv1/`.
