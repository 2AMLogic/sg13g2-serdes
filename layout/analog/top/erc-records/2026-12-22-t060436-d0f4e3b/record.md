# Analog partition ERC supply record, 2026-12-22 (source commit d0f4e3b)

Append-only. Do not edit; a new run goes in a new dated directory
(`scripts/erc-regen.sh analog`). T1 item 11, Analog column (`11.analog`, cited
with the analog top LVS comparison it builds on). Structural check only: no
number here is a measurement, and the spec is PROPOSED (#2).

**Why this record exists.** Item 11 graded `unmet` / `no_evidence` on the
analog partition while the digital half has been `met` since #198: the supply
half had never been run on the routed assembly. This record supplies it: a
committed supply spec (`layout/erc/analog.erc.json`, copied verbatim into this
directory as `erc.spec.json`, the document `klt signoff` re-reads), the report
of the run against the layout the analog LVS comparison grades, and the
citation wiring in `manifests/sg13g2-serdes.json` (`11.analog`, #29).

| Item | Value |
|---|---|
| Layout | `layout/analog/top/records/2026-12-11-t120604-6820176/serdes_analog_top.gds`, sha256 `fa16e0fb…`: the GDS `layout/analog/top/lvs/top.request.json` names, the same layout `4.analog` grades, so both halves of the item read one layout hash |
| Spec | `erc.spec.json`, verbatim copy of `layout/erc/analog.erc.json` (sha256 `3e05d222…`), `klt erc --validate-spec` `valid` |
| Run | `scripts/erc-regen.sh analog` (`klt erc <gds> erc.spec.json --top serdes_analog_top --deck sg13g2 --findings-only --omit-antenna-tables`), `klayout-tools==0.10.0` (`9152898a2cde`, tag `v0.10.0`), KLayout 0.30.14 |
| `erc_status` | `clean`: 0 `erc_findings` |
| Supplies | `vdd` 1 island (declared 1), `vss` 1 island (declared 1); no `erc.unconnected_net`, no `erc.supply_short` |
| Ties | both declared ties checked, none skipped: 50 checks (44 `erc.floating_gate`, one per gate net, and `erc.net_connectivity` for `vdd` and `vss`, `erc.missing_tie` for `nwell_vdd` and `psub_vss`, `erc.supply_short`, `erc.supply_short.substrate`); 0 skipped, 0 inapplicable, `missing_tie_checked: true` |
| Antenna | deliberately not graded: `--findings-only` (item 11 grades the supply rules) |

`klt erc` exited 4, the tool's coverage-disclosure code with `erc_status:
clean`, as on every digital record here.

## The drawn supply ports

`serdes_analog_top` has two supply ports, `vdd` and `vss`, labelled on
`Metal5.text` at the west edge of the assembly (x −6.0 and −9.0 µm). `vdd` is
the 1.2 V CML rail, shared by the TX and RX partitions (`shared_supplies` in
the assembly `summary.json`); the analog top LVS report pairs `vdd`→`VDD` and
`vss`→`VSS` in `net_correspondence`. The partition draws **no 3.3 V IO rail**:
DR-003 allows 3.3 V only for the PDK's pad/ESD cells, the pads here are plain
bond pads, and the ESD diodes are three-terminal foundry cells that run between
these two rails (`XDh0 vdd padp vss diodevdd_2kv`, `design/tx/netlists/pad_esd.spice`).
A declared IO net would have nothing to resolve to, so the spec declares
`vdd` and `vss` only and this record covers the two supplies drawn.

## Labels: why the child cells' label layers are declared

The supply names are drawn on five label purposes: the top's two ports on
`Metal5.text`, and the partitions', cells' and tie straps' own `vdd`/`vss`
labels on `Metal1.label` (24 texts), `Metal2.label` (7), `Metal3.label` (14)
and `Metal5.label` (4). The spec declares a `label_layer` on Metal1, Metal2,
Metal3 and Metal5, so every label on four of them must land on the same island
as the top's port: the one-island verdict is measured over the top ports and
45 child-cell supply labels, including each generated tie strap, whose
`Metal1.label` carries its rail's name. A role declares one label layer, so `Metal5.label` (the two
partitions' own Metal5 supply pins) is not declared: its role is taken by
`Metal5.text`, where the top's ports are. Control (c) below shows what the
child labels buy. No `same_net_as` is declared: the assembly and every child
cell name both rails `vdd` and `vss`.

## Ties: two drawing conventions, one declaration

- `nwell_vdd`: the PDK's own well-tie form, `Cont` on `Activ` with no `pSD`
  over it, inside drawn `NWell` (31/0), reaching `vdd` on Metal1. The foundry
  runset recognises a tap the same way (`tap_derivations.lvs`, `nactiv = activ
  - pSD`). The stream mixes two conventions and the generic form grades both:
  the generated cells draw a dedicated strap marked with `nSD` (7/0)
  (`layout_common.draw_tie_strap`), and the unmodified foundry ESD diode cells
  (`diodevdd_2kv`, `diodevss_2kv`: 8 tubs) tie their tub to `vdd` with plain
  n+ `Activ` and no `nSD`. The run checks 18 merged wells and reports no
  finding. An `nSD`-only tap (`tap_requires: ["7/0"]`, a scratch run on the
  unmodified GDS, not committed evidence) reports those 8 tubs as
  `erc.missing_tie`, "no 'nwell_vdd' tap contact drawn inside it", although
  each carries its own n+ well contacts, all reaching `vdd` (606 and 242).
  That form is over-narrow for this stream and is not the committed spec.
- `psub_vss`: the p-type bulk has no drawn well layer in this stream (the
  PDK's `Substrate` 40/0 and `PWell` 46/0 are absent), so the substrate is
  derived as the top-cell extent minus the merged `NWell` (`well_complement_of`)
  and named in `erc_coverage.checked_by_well_assertion`. The tap is `Cont` on
  `Activ` under `pSD`, outside every well, reaching `vss` on Metal1. The
  region splits into five: the die, and the p-region each of the four
  `diodevss_2kv` tub rings encloses, whose p+ anode is tied to `vss`.

## Spec coverage disclosure (claimant-quoted per item 11)

- `erc_coverage.layers_in_stream_without_declaration` = `["51/0", "63/0",
  "67/1", "126/1"]`, with `provenance.deck` = `sg13g2` (content hash
  `sha256:9ba87a3f…`), so the list is narrowed to the deck's conducting layers
  plus every text-bearing layer. None of the four is a conductor and none
  carries a supply name except `67/1`: `51/0` carries the `npn13G2_base`
  marker and `63/0` the PDK `TEXT` layer carries the device texts the HBT and
  ESD diode cells are drawn with (`npn13G2`, `E`, `B`, `C`, `PAD`, `VDD`,
  `VSS`, `sub!`, `diodevdd_2kv`), device recognition and pin names in
  uppercase, not net labels on any role; `67/1` is `Metal5.label`, covered
  above; `126/1` is `TopMetal1.label` (`ckp`, `ckn`). No routing level is
  undeclared: the stackup spans GatPoly and Metal1 through TopMetal2 with
  every via between them.
- `erc.supply_short` and `erc.supply_short.substrate` are both `checked` and
  clean. `provenance.substrate_bodies` lists the shared substrate (`vsubs`)
  and the 18 wells.
- `provenance.devices`: `--deck sg13g2` carved the resistor bodies the deck
  recognises on GatPoly (`rsil`, `rppd`), so a resistor spanning two nets is
  not a wire. The seven MiM caps (`cap_cmim`) match no declared role (`on:
  null`); their dielectric is not `TopVia1` (no cut over any cap marker), so
  the model keeps each cap's Metal5 and TopMetal1 plates apart. One of them
  decouples the bias node `vbn` from `vss` and reads as two conductors.
- `nets[].roles` is not declared: every metal level is shared with signal
  routing (`TopMetal2` carries the two mux load-cap plates), so no supply owns
  a role outright and `power_delivery.supply_unlabelled_islands` is `{}` (not
  measured), as on the digital partition.

## Freshness and negative controls

- Freshness: `scripts/check-erc-fresh.sh analog` re-hashes the GDS, the
  canonical spec, the archived copy and the deck through `klt erc --check`
  (exit 0 on this record; `--rerun` exit 0, `status: match`). CI runs the
  PDK-free form as axis 14 of `scripts/check-ci.sh fresh`, which fails when a
  newer analog ERC report exists, when the report does not name the GDS the
  analog LVS request names, when either spec copy drifts, or when `11.analog`
  does not cite the newest report with its input hash;
  `scripts/test-analog-erc-fresh.sh` is its control. A new routed assembly
  re-runs this record through `scripts/erc-regen.sh analog`.
- Negative controls (run 2026-12-22 on scratch flattened copies of the routed
  GDS, with the committed spec at the same pin; none is committed evidence).
  In every case both ties stayed in `erc_coverage.checked` with an empty
  `skipped`, so the tie check ran rather than being skipped:
  - Removing the tap contacts serving one well: the 8 `Cont` of the dedicated
    `TIE_VDD__tx_lvl_cml2cmos_tie_vdd` strap. `erc.missing_tie` names
    `nwell_vdd` at that well (x 1269.79–1299.99 µm, y 88.99–96.06 µm), "no
    'nwell_vdd' tap contact drawn inside it", exit 3, with both supplies still
    one island. Removing all 19 contacts in that well gives the same finding
    plus three `erc.floating_gate` on the pfet gates the other contacts served.
  - Removing every p+ contact outside the wells (3 567): `erc.missing_tie`
    names `psub_vss` once per substrate region, the die and the four enclosed
    `diodevss_2kv` anode regions, exit 3, with `nwell_vdd` still checked and
    clean.
  - Severing the supply: every conductor layer deleted from one full-height
    band (x 1000–1040 µm, 79 polygons), which cuts the TX `pad_esd` cell off
    the rails. `erc.unconnected_net` fires on `vdd` and on `vss`, each at 2
    labelled islands, exit 3. The same severed GDS under a spec that declares
    only the top's `Metal5.text` labels resolves 1 island per supply: the
    orphaned side carries no label the tool reads, the blind spot the tiers
    doc names for a single-label analog block. There the tie check reports the
    cut instead (5 `nwell_vdd` and 2 `psub_vss`, "not connected to declared
    net"). The committed spec's child label layers are what make the supply
    check itself fire.
