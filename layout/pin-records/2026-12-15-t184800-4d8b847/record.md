# klt_install pin re-verification 0.9.0 -> 0.10.0 (2026-12-15, base 4d8b847)

Part of #425. This record holds the layout-side re-verification that
`layout/toolchain.json`'s `klt_install` bump from `klayout-tools==0.9.0` to
`klayout-tools==0.10.0` (tag `v0.10.0`, commit `9152898a2cde`) relies on, the
same re-verification #80 did for 0.9.0. The fleet-side half (the batch client
and runner versions, the smoke grid) is
`sim/smoke/records/20261215-183200-4d8b847-klt-pin/` and
`sim/smoke/records/20261215-183751-4d8b847/`.

Nothing here edits or supersedes an earlier record. Every committed GDS named
below stays the evidence it was; the dated reports here are the refreshed
reading under the new pin. KLayout is 0.30.14 throughout
(`klayout_version_mismatch: true` against the klt build's tested version:
0.30.12 on the 0.9.0 pin, 0.30.13 on the 0.10.0 pin).

## 1. Curated DRC on the committed pad cells under both pins

Input: the committed `pad_esd.gds` (sha256
`bfecfd34d07f50d92a382ac28bc0b0a9a7f0e19d599af08ac934a66296c2cc71`) and
`rx_term_pad.gds` (sha256
`1de4b89f7d26eae6be5eaa2c1c397af6d1dc27168f4c4f4243f1aac63c5973ef`) from
`layout/analog/pads/records/2026-12-11-t024451-9d0c761/`, generated at klt
0.9.0. Command, from the repo root, once per pin:

```
klt drc --deck sg13g2 --top <cell> layout/analog/pads/records/2026-12-11-t024451-9d0c761/<cell>.gds --format json
```

Reports: `drc-0.9.0/<cell>.drc.json` (throwaway `uvx --from
klayout-tools==0.9.0`) and `drc-0.10.0/<cell>.drc.json` (the repo-local
`.venv/bin/klt` after the bump).

| | 0.9.0 deck | 0.10.0 deck |
|---|---|---|
| `provenance.klt_git_commit` | `5dbbad05ff42` | `9152898a2cde` |
| deck `content_hash` | `sha256:1c95db40596afc5412e216009bcf0b775d1d74895b32738447eccbc76336dd15` | `sha256:9ba87a3f12dbc2349064c47b6805ba9166b0cec1d09e807789f754f81222e3d1` |
| `pad_esd` status / markers | `clean` / 0 | `violations` / 8 |
| `pad_esd` rules checked / skipped | 54 / 8 | 60 / 8 |
| `rx_term_pad` status / markers | `clean` / 0 | `violations` / 16 |
| `rx_term_pad` rules checked / skipped | 32 / 30 | 36 / 32 |

The 0.10.0 deck hash differs from both the 0.9.0 deck and the 0.9.2 deck the
#369 erratum read (`sha256:cf6dfead...`), so 0.10.0 is a third deck
revision, not the 0.9.2 deck relabelled.

**Marker delta.** Every marker under the 0.10.0 deck is `cont.ongrid.1`
(8 on `pad_esd`, 16 on `rx_term_pad`); no other rule fires on either cell
under either deck. The counts, the rule and the attribution match the #369
erratum's 0.9.2 reading exactly: all 24 sit in the `klt gen res_array`
resistor-cell cores generated at 0.9.0 (`pad_esd_Rsp__core`, `pad_esd_Rsn__core`,
`rx_term_pad_Rsp__core`, `rx_term_pad_Rsn__core`, `rx_term_pad_Rtp__core`,
`rx_term_pad_Rtn__core`), 4 per resistor, at the same origins the erratum
tabulates (e.g. `Rsp` at x 5121 and 5281 nm, y 3920 and 4080 nm on `pad_esd`).
`cont.ongrid.1` is absent from the 0.9.0 deck (not in `rules_checked`,
`rules_skipped`, `unchecked_rules` or `unmodeled_rules`), so the two committed
pad records' `clean` stays true for the deck they name.

**Rule-set delta.** Rules newly checked at 0.10.0 on `pad_esd`:
`cont.ongrid.1`, `metal1.enclosing.cont.1`, `metal2.enclosing.via1.1`,
`metal3.enclosing.via2.1`, `metal4.enclosing.via3.1`, `metal5.enclosing.via4.1`.
On `rx_term_pad` the same minus the metal4/metal5 enclosures, which have no
layers in that stream and are newly listed under `rules_skipped`.
`coverage.deck_scope` gains `Offgrid` and the four upper-landing containment
scopes. `coverage.unchecked_rules` gains four declared-but-unchecked pSD rules
(`pSD.c`, `pSD.c1`, `pSD.d`, `pSD.d1`): the 0.10.0 deck names them instead of
omitting them silently. `unmodeled_rules` (`LU.*`, `Pad.*`, 14 rules) and
`layers_in_stream_without_rules` are unchanged. `Cnt.g2` is still not
mentioned by either deck.

Consequence for the committed evidence: `pad_esd` and `rx_term_pad` at
`2026-12-11-t024451-9d0c761` read `clean` only under the 0.9.0 deck they were
checked with; under the pinned deck they carry the 8 and 16 `cont.ongrid.1`
markers of generated 0.9.0 resistor cells. Nothing in CI re-grades a committed
`drc.json` under the current deck (the analog-top and per-cell reports are
hash-bound to their GDS, not re-run), so this changes no gate; it changes what
a fresh `klt drc` on those GDS says, which `layout/README.md` now records.

### 1b. The routed analog top under the 0.10.0 deck

The same command on the committed `serdes_analog_top.gds` of
`layout/analog/top/records/2026-12-11-t120604-6820176` (sha256
`fa16e0fb87797f743fd50c58593a928d2b84f07edcf1795b96f94cf55d43445d`, the
manifest's `3.analog` source) gives 21 markers under the 0.10.0 deck
(`top-committed-0.9.0-deck-0.10.0/`) against the committed report's 13 under
0.9.0: the same 8 `topmetal1.width.1` (`mux2to1_cml` capacitor cores), 4
`metal2.space.1` (`lvl_cml2cmos`) and 1 `metal3.space.1` (`tx_lvl_cml2cmos`),
plus 8 `cont.ongrid.1` from the embedded `pad_esd_Rsp__core` and
`pad_esd_Rsn__core` (section 1). Rules checked 62 -> 68 (the same six new
rules as on `pad_esd`), none skipped under either deck. Item 3 (analog) reads
`violations` under both decks; the pinned report and the manifest pin are
unchanged.

## 2. The layout generators at the candidate pin

Each generator was run twice from the same checkout (`4d8b847`, scratch output
directories, nothing written under `*/records/`): once with klt 0.9.0 from a
throwaway `uv` environment and once with the repo-local 0.10.0 that
`scripts/setup-env.sh` installs from the bumped pin. `gen_tx_core.py` and
`gen_rx_cells.py` compose every cell through `klt gen-compose`, so this is also
the representative `gen-compose` run. Geometry was compared with
`gds_xor.py` (per-layer `Region` XOR of the flattened top cell; the GDS bytes
themselves are not comparable because they carry a write timestamp);
`geometry-xor.txt` is its full output.

| Generator | Cells | Exit 0.9.0 / 0.10.0 | `gen-compose` accepted |
|---|---|---|---|
| `analog/pads/gen_pad_cells.py` | `pad_esd`, `rx_term_pad` | 0 / 0 | 2 of 2 at each pin |
| `analog/tx/gen_tx_core.py` | `bias`, `driver_ffe`, `ffe_en`, `mux2to1_cml`, `predriver`, `tx_lvl_cml2cmos` | 0 / 0 | 6 of 6 at each pin |
| `analog/rx/gen_rx_cells.py` | `clk_buf_quad`, `ctle`, `latch_cml`, `lvl_cml2cmos` | 0 / 0 | 4 of 4 at each pin |

No `gen-compose` request was rejected at 0.10.0, so the via-crowding rejection
of upstream PR #5399 (first released in v0.9.2, in the pin) did not fire on any
current route plan. Every `compose.response.json` differs between the pins
(the 0.10.0 composer reports its own build).

**Geometry delta, 0.9.0 generation vs 0.10.0 generation.**

- Identical at both pins: `driver_ffe`, `predriver`, `clk_buf_quad`,
  `latch_cml` (HBT-only cells), and `rx_term_pad`.
- `pad_esd`: layer 6/0 (`Cont`) only, 4 XOR polygons, 0 area change. The
  far-end `Cont` of `Rsp` and `Rsn` moves 1 nm (x 5121 -> 5120 nm): the
  0.10.0 `res_array` draws it on the 5 nm grid, which is the #369 fix.
  Every `Cont` vertex of every generated resistor is a multiple of 5 nm at
  0.10.0 (`Rsp`/`Rsn` far end 5120 nm on `pad_esd`, 3845 nm on
  `rx_term_pad`; `Rtp`/`Rtn` 6525 nm).
- `ffe_en`, `mux2to1_cml`, `tx_lvl_cml2cmos`, `lvl_cml2cmos` (the CMOS
  cells): every nfet, resistor and tie-strap part is identical; the pfet
  `mos_array` parts differ only on 31/0 (`NWell`), one extra rectangle of
  0.2736 um^2 per part (x -0.31..1.40, y 2.07..2.23 um). Upstream PR #7535
  (SG13G2 PFET source/drain implants, in the pin) makes the generator's own
  well taller, and the `gen_part` backport's bbox union preserves it. The
  backport stays geometrically idempotent on Activ, Gatpoly, Cont and pSD
  (those layers are identical per part). The taller well changes the part
  bbox, so the composed cells shift their placement: the XOR on Activ,
  Gatpoly, Cont, Metal1 and Via1 is pure translation (0 area change), and
  `gen-compose` re-routes the shifted legs (Metal2 +0.312 / +0.504 / +0.208
  um^2, Metal3 +0.096 / +0.440 / +0.236 um^2 on the three TX cells; Metal2
  +0.04, Metal3 +0.123 um^2 on `lvl_cml2cmos`).
- `bias`, `ctle` (HBT cells with no pfet): every device part identical; the
  difference is `gen-compose` routing only. On `bias` one TopMetal1 landing
  with its TopVia1/TopVia2 stack moves +0.42 um in x and one Metal3 shape
  loses a notch (Metal3 +0.0589, TopMetal2 -0.0882 um^2); on `ctle` the same
  pattern (Metal2 +0.12, TopMetal2 -0.1764 um^2).

**Curated DRC on the generated cells.** `tx-gen/` and `rx-gen/` hold three
readings per cell: the 0.9.0 generation under the 0.9.0 deck, the 0.10.0
generation under the 0.10.0 deck, and the committed 0.9.0 record GDS under the
0.10.0 deck. `pads-gen/` holds the 0.10.0 generation of both pad cells under
the 0.10.0 deck.

| Cell | 0.9.0 gen, 0.9.0 deck | 0.10.0 gen, 0.10.0 deck | committed record, 0.10.0 deck |
|---|---|---|---|
| `pad_esd` (pads) | clean | clean (60 rules) | 8 `cont.ongrid.1` (section 1) |
| `rx_term_pad` (pads) | clean | clean (36 rules) | 16 `cont.ongrid.1` (section 1) |
| `bias` | clean | clean | clean |
| `driver_ffe` | clean | clean | clean |
| `ffe_en` | clean | clean | clean |
| `mux2to1_cml` | clean | **2 `metal2.space.1`** | clean |
| `predriver` | clean | clean | clean |
| `tx_lvl_cml2cmos` | clean | clean | clean |
| `clk_buf_quad` | clean | clean | clean |
| `ctle` | clean | clean | clean |
| `latch_cml` | clean | clean | clean |
| `lvl_cml2cmos` | clean | clean | clean |

The one regression is `mux2to1_cml`: generated at 0.10.0, `gen-compose` leaves
a Metal2 notch at x 21.321..21.520 um, y -22.900..-22.710 um and its mirror at
y 9.100..9.290 um (both halves of the mux), which `metal2.space.1` flags. The
0.9.0 generation of the same plan is clean under both decks, and the committed
record (`layout/analog/tx/records/2026-12-11-t062500-2a928b2`) is clean under
the 0.10.0 deck. The 0.10.0 GDS with that report is kept at
`tx-gen/gen-0.10.0-deck-0.10.0/mux2to1_cml.gds` so the two markers can be
re-read. The committed TX record therefore stays the evidence, and a TX
regen at the pin needs a `mux2to1_cml` plan fix first (#427); until then `scripts/analog-lvs-regen.sh` would publish a record whose
`mux2to1_cml` fails the `fresh` axis 7-8 DRC binding.

## 3. Attestations and local gates at the pin

`scripts/check-ci.sh --regen` re-attested items 1, 9 and 10 at 0.10.0 and
regenerated `manifests/sg13g2-serdes.signoff.json`; `scripts/check-ci.sh all`
passes (177 JSON files, 13 `fresh` axes, every harness self-test, items 1, 9
and 10 replay). Evidence delta, grading unchanged at 11 of 22 T1 items met with
identical per-item statuses: the three envelopes now record
`klt_version 0.10.0`, `klt_git_commit 9152898a2cde` and
`klt_reinstall_spec klayout-tools==0.10.0`; the 0.10.0 attester emits a
`description` per inventory; item 9 gains one `dependency_binding` check per
testbench and a `tool_version` pin (66 -> 99 checks, all passing), and its
manifest `content_hash` pin moves with it.
`verification/testbench-inventory.json` stamps `klt: 0.10.0`.

The digital ERC report was re-run because `scripts/check-erc-fresh.sh` (a
local gate, not in CI) compares the committed report's deck hash and
`klt_version` with the pin: `layout/digital/erc-records/2026-12-15-t190534-4d8b847/`
replaces `2026-12-07-5ff7b9d` as `11.digital`'s citation. Same GDS
(`sha256:b7073cf1...`), same spec (`sha256:d3698abc...`), `clean`, 0 findings,
1 VDD and 1 VSS island; 15 996 checks against 15 994, the two new ones being
`erc.supply_short` and `erc.supply_short.substrate`, which 0.9.0 listed as
`inapplicable` (`substrate_continuity_not_modelled`). Item 11 digital stays
`met`.

Local gates at the pin: `check-erc-fresh.sh`, `check-synth-fresh.sh`,
`check-pnr-fresh.sh` and `check-lvs-fresh.sh` pass.
`check-analog-lvs-fresh.sh` reports the three routed CMOS cells
(`rx/lvl_cml2cmos`, `tx/tx_lvl_cml2cmos`, `tx/ffe_en`) as `inputs drifted`:
their `lvs.report.json` was produced at 0.9.0, and `analog-lvs-regen.sh`
refuses to rewrite evidence inside an existing record, so clearing it needs a
new generator record -- which the `mux2to1_cml` regression above blocks for TX.
CI's `fresh` axes 7-8 (hash-bound to each record's own GDS) are unaffected.

## 4. What the bump does not change

- `klt_signoff_install` is untouched: both pins read `klayout-tools==0.10.0`
  now, but they stay separate entries with separate histories (#128).
- The committed layout records (pads, TX, RX, analog top, digital) and their
  DRC/LVS/ERC/extraction reports: none was regenerated or re-graded in place.
- `layout/analog/layout_common.py`'s `gen_part` backport and its comments
  still say "the pinned 0.9.0"; the backport is now redundant at the pin and
  verified idempotent above, and is left as is.
