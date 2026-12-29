# Routed analog partition LVS, 2026-12-11

## Assembly port names (#405)

Strict SG13G2 LVS pairs all 37 schematic terminals by name on the dated
2026-12-11-t100504-fc4b089 stream with the four diagnostic RX pad resistor cards.
Exchanging only the `rx_c0` and `rx_d0` labels gives two port-name errors.
The production schematic comparison still grades analog item 4 unmet.
The record contains both diagnostic reports, hashes and replay commands.
[Assembly port comparison](../records/2026-12-11-t100504-fc4b089/record.md)

## Earlier routed comparisons

The SG13G2 foundry runset reports **mismatch** on the routed assembly from
#127. Analog item 4 grades **unmet** (`check_failed`). The layout contains
209 devices after the runset's default simplification, the TX/RX schematic
contains 251, and seven devices compare equal.
[Routed GDS record](../records/2026-12-11-t043017-847bf4a/record.md) ·
[Full LVS report](../../../../manifests/evidence/item4.analog.json)

| Device census after simplification | Layout | Reference |
| --- | ---: | ---: |
| npn13G2 | 81 | 81 |
| sg13_lv_nmos | 31 | 43 |
| sg13_lv_pmos | 0 | 30 |
| rsil | 77 | 31 |
| Ideal two-terminal resistor | 0 | 46 |
| rppd | 5 | 5 |
| cap_cmim | 7 | 7 |
| diodevdd_2kv / diodevss_2kv | 4 / 4 | 4 / 4 |

**HBT recognition.** The `device_census` entries are `npn13G2` in the layout
and `NPN13G2` in the reference. Neither spelling appears in
`coverage.declared_not_recognized`. That field lists 35 other classes
declared by the runset, including `npn13G2l` and `npn13G2v`. The report
also records 300 net errors and 172 pin errors. The extracted net paired
with VDD carries several signal labels, including `tx_ckd_cmos` and `rx_d0`.
The HBT census establishes recognition only. The earlier single-device probe
documents the curated deck's HBT gap and the foundry Q-card dialect.
[Recognition probe](../../hbt-recognition/records/2026-11-20-9f98e1e/record.md)

**Physical discrepancies.** In the routed GDS, the TX `XMPi0__ffe_en_XMPi0`
cell has 1.09 µm² of active inside NWell with zero pSD overlap. Adding pSD
to that cell alone in a scratch copy changed the unsimplified foundry PMOS
census from zero to one. On RX, the runset reads 85, 100 and 225 Ω from the
clock-buffer reference for Rti1, RLi1a and RLi2a. The routed tail on `ti1`
and load on `b180` both extract as 2 × 0.42 µm `rsil`. Re-run the comparison
on a new assembly after correcting the leaves. The present report also
retains all other device and connectivity findings.
[PMOS implant #382](https://github.com/2AMLogic/sg13g2-serdes/issues/382) ·
[RX resistor sizing #383](https://github.com/2AMLogic/sg13g2-serdes/issues/383)

## Reference and replay

`gen_reference.py` reads both item-1 top SPICE files. The assembly shares
`vdd` and `vss` and prefixes the other ports by partition. The Q cards
preserve C/B/E/S and `Nx` and supply the standard emitter dimensions
(`we=0.07u le=0.90u`). The generic resistor cards carry their schematic
resistances. The RX schematic identifies `Cpad_p` and `Cpad_n` as pad
parasitic placeholders, so their source lines appear as comments. The PDK
defines the TX bondpad as an empty one-pin electrical subcircuit.
[TX schematic netlist](../../../../design/tx/netlists/tx_top.spice) ·
[RX schematic netlist](../../../../design/rx/netlists/rx_top.spice) ·
[RX pad model](../../../../design/rx/rx_term_pad.sch)

Run the following from the repository root after provisioning the pinned klt
0.9.0 and IHP-Open-PDK v0.3.0. The standalone KLayout application was
0.30.12. The request selects `klayout-runset` with its default port and
device checks. The deck hash matches the entry in
`klt signoff --describe-grader` for PDK commit `5cccb161f749`.

```sh
root=$(pwd)
klt="$root/.venv/bin/klt"
cd layout/analog/top/lvs
python3 -I gen_reference.py | cmp - serdes_analog_top.cir
"$klt" lvs top.request.json --format json > "$root/.cache/analog-lvs-replay.json"
# LVS exits 3 for the observed mismatch. Freshness checks all three input hashes.
"$klt" lvs --check "$root/manifests/evidence/item4.analog.json"
cd "$root"
"$klt" signoff --manifest manifests/sg13g2-serdes.json --tiers-doc manifests/design-evidence-tiers.md
```

**Removed-device control.** From `layout/analog/top/lvs`, with `klt` on PATH,
the following changes only the scratch reference. Both comparisons report
`mismatch` (exit 3). Removing the single TX bias HBT changes its reference
census from 81 to 80 while the layout stays at 81. A clean-to-failing
transition still needs a passing baseline.

```sh
scratch=$(mktemp -d)
sed '/^QQref /d' serdes_analog_top.cir > "$scratch/removed.cir"
jq --arg ref "$scratch/removed.cir" '.reference.netlist = $ref' top.request.json |
  klt lvs - --format json > "$scratch/removed.json"
jq '{status, layout: .device_census.layout.npn13G2,
     reference: .device_census.reference.NPN13G2}' "$scratch/removed.json"
```

**Erratum, 2026-12-11 (PR #385).** A rerun after the PMOS and resistor fixes
also needs to resolve the merged supply, signal and clock nets. The extracted
net paired with VDD has 25 labels, and four extracted net names contain both
`clkp` and `clkn`. A clean physical comparison would still leave a grading
obstacle at klt 0.9.0. Its item 4 grader rejects the 35 unused runset classes
in `declared_not_recognized` and treats `npn13G2` and `NPN13G2` as different
device classes.
To claim `met`, rerun on the corrected assembly and verify signoff with a
toolchain pin that includes the upstream recognition fix. The byte digest in
`top.request.sha256` identifies the request used for this comparison. Record
a new digest alongside the report when rerunning with a changed request.
[Connectivity follow-up #388](https://github.com/2AMLogic/sg13g2-serdes/issues/388) ·
[Grader fix #7050](https://github.com/2AMLogic/klayout-tools/pull/7050) ·
[Correcting PR #385](https://github.com/2AMLogic/sg13g2-serdes/pull/385)

**Erratum, 2026-12-11 (PR #387).** Repeating the foundry comparison on the
[assembled top with sized RX resistors](../records/2026-12-11-t055719-ead173a/record.md)
gives `mismatch` (exit 3). The extracted layout now contains 65 `rsil` and
17 `rppd` devices after simplification. Seven of 209 layout devices match
the 251-device reference. The runset reports 300 unmatched nets and 172
unmatched pins, and analog item 4 remains unmet. The request, its SHA-256
and the [current report](../../../../manifests/evidence/item4.analog.json)
identify the new GDS. The 77 `rsil` and five `rppd` in the table above
belong to the [preceding comparison](https://github.com/2AMLogic/sg13g2-serdes/blob/ac7284951c75fe751816f7ba81675ed0a730ec3a/manifests/evidence/item4.analog.json).

**Erratum, 2026-12-11 (PR #391).** PR #391 regenerated the routed top with
the PMOS implant, well and tie repair and re-ran LVS, which changed
`layout/analog/top/lvs/top.request.json` (its `layout.file` now names the
new routed GDS) and therefore `layout/analog/top/lvs/top.request.sha256`.
The digest cited above, `top.request.sha256` as of this record
(`d2d3a81252aeade8d6d27a0fc6d2feadd829dcc01415f3dab34101fff2c0b35d`),
no longer matches the file in the tree. The file now holds
`29d6dc17e4b6c1f0ce93aa4a7d7b927abfaab81cb6835a90f24619c7e29c7d66`,
measured at the head of PR #391. The 209-device, zero-PMOS figures above
describe the request as committed at `ac72849`, and
`manifests/evidence/item4.analog.json` at that revision is the matching
report; the relative "Full LVS report" link on line 8 now resolves to the
later report and should be read at `ac72849`:
<https://github.com/2AMLogic/sg13g2-serdes/blob/ac7284951c75fe751816f7ba81675ed0a730ec3a/manifests/evidence/item4.analog.json>.
The re-run on the repaired assembly is the
[PMOS repair record](../records/2026-12-11-t062542-2a928b2/record.md).

**Erratum, 2026-12-11 (PR #391, merge with PR #387).** Merging the RX resistor
sizing from PR #387 into the PMOS implant, well and tie repair of PR #391
superseded the request digest in the PR #391 erratum above. The RX cells and
the routed top were regenerated from the merged generators, and
`layout/analog/top/lvs/top.request.json` now names the
[regenerated routed top](../records/2026-12-11-t071750-69fc7eb/summary.json) built
from the [regenerated RX cells](../../rx/records/2026-12-11-t071715-69fc7eb/summary.json).
`top.request.sha256` now holds
`f433902552497eafd70a96ee653775f6ae2a2a112c8e938e238bfe8fe40ee11a`, and
`manifests/evidence/item4.analog.json` is the matching report. The foundry
comparison still reports `mismatch` (exit 3), so analog item 4 remains unmet
(#128). After simplification the extracted layout holds 30 `sg13_lv_pmos` and
43 `sg13_lv_nmos` (both equal to the reference), 81 `npn13G2`, 65 `rsil` and
17 `rppd`. The digests in the two errata above, `d2d3a812…` and `29d6dc17…`,
identify intermediate requests that this merge replaced; the PR #387 erratum's
figures describe its own assembly, which had no PMOS implants.

**Follow-up, 2026-12-11 (PR #390, issue #388).** In the comparison before the
RX resistor update, the merged supply group follows from the unrecognised
PMOS (#382) and the clock groups are schematic aliases. [Merged-label trace](merged-nets.md)

## Erratum (2026-12-11, issue #128, commit b72c090)

**The strict foundry LVS on the latest routed assembly reports `mismatch`.**
The run pairs 109 of 251 devices, 77 of 169 nets and 20 of 37 reference
pins. The reproducible analog item 4 grade is `unmet/check_failed`.
[Current LVS report](../../../../manifests/evidence/item4.analog.json) ·
[Graded manifest](../../../../manifests/sg13g2-serdes.signoff.json)

| Input | SHA-256 |
| --- | --- |
| Routed `serdes_analog_top.gds` | `6db85ac894c766cc74b66d411c830eaedd1a775faa1203a6a0884cf7ac3f579f` |
| Generated `serdes_analog_top.cir` | `e0f696a6737e995e02581203ae2c07b057f1797b0df82a8820ff067f4a2ae7f0` |
| IHP v0.3.0 `sg13g2.lvs` | `e01bcb1ec5858e8069bade8f7fd7ec28c1026fc2fd0590e8f611d3398a5bbbd7` |
| Strict `top.request.json` | `b01d133edb0113c6e65c453ba219a00b31a1fd22eac39a65b58ef9e0eaceb3a8` |

At `d453b92`, the same GDS used request `f4339025…` and reference
`33eb478b…`. The 13-device match and 46 ideal resistors belong to that
comparison. [Previous report](https://github.com/2AMLogic/sg13g2-serdes/blob/d453b92d6fb3ec037b1b2b862fab79d37725615b/manifests/evidence/item4.analog.json)

The reference now applies the nominal sizing rule to 30 RX core definitions,
giving 42 instantiated resistors with A/B terminals and VSS substrate.
The TX FFE enable resistors and mux XRSm follow the documented per-stripe
5 nm rounding. HBT cards use the PDK xschem symbol's LVS convention
`m=Nx`, with four terminals and 0.07 × 0.90 µm unit emitters.
[RX sizing rule](../../rx/resistor-sizing.md) ·
[TX grid rule](../../tx/records/2026-12-11-t043242-c1456fd/record.md)

| Simplified device class | Layout | Schematic |
| --- | ---: | ---: |
| npn13G2 | 81 | 81 |
| NMOS / PMOS | 43 / 30 | 43 / 30 |
| rsil / rppd | 65 / 17 | 61 / 17 |
| Ideal RX pad resistors | 0 | 4 |
| cap_cmim | 7 | 7 |
| diodevdd_2kv / diodevss_2kv | 4 / 4 | 4 / 4 |

The engine is `klayout-runset` at klt 0.10.0, with KLayout application
0.30.12 and Python bindings 0.30.14. The report discloses 35 unused runset
classes. Its independent `device_census.reference_source` is null. The
source reader rejects the PDK's three-terminal D card for either ESD clamp.
On a matching scratch comparison this produced the separate item 4 refusal
`runset_unrecognised_device`. [Grader reproduction](https://github.com/2AMLogic/klayout-tools/issues/9814)

### RX pads and strict port names

Foundry extraction of the RX pad and ngspice V/I at 1 mV, 27 °C and
`res_typ` gave the following values for each leg. Both measurements use
the v0.3.0 `r3_cmc` model and ngspice 47. The production reference retains
the schematic targets pending a verified physical pad sizing rule.
[Pad sizing issue](https://github.com/2AMLogic/sg13g2-serdes/issues/404)

| Devices | Schematic | Extracted rsil L × W (µm) | Simulated |
| --- | ---: | ---: | ---: |
| Rtp / Rtn | 50 Ω | 7.143 × 1 | 58.020588 Ω |
| Rsp / Rsn | 4 Ω | 4.571 × 8 | 5.114651 Ω |

In a diagnostic reference only, assigning these four resistors their
documented drawn sizes and VSS substrate paired all 251 devices and all
169 nets on the routed GDS. The foundry runset still reported 35 strict
port-name errors, including `c0,rx_c0` against `RX_C0`. Removing the 221
nested datatype-25 text labels in a scratch GDS produced a strict match
with 37/37 ports. Removing only the TX bias Q card from that diagnostic
pair changed the verdict to `mismatch` (exit 3, 81 layout and 80 reference
HBTs). Removing it from the production reference also gave 81/80 and exit
3. The production clean-to-failing control remains open.
[Port-label issue](https://github.com/2AMLogic/sg13g2-serdes/issues/405)

### Replay from the repository root

Provision the PDK with `scripts/setup-env.sh`. The shell below reads the
same LVS and grading pin as CI. The comparison exits 3 on this record.
Both input-hash verification and full replay of the saved verdict exit 0.

```sh
pin=$(jq -er .klt_signoff_install layout/toolchain.json)
(
  cd layout/analog/top/lvs || exit 1
  python3 -I gen_reference.py | cmp - serdes_analog_top.cir || exit 1
  sha256sum -c top.request.sha256 || exit 1
  uvx --from "$pin" klt lvs top.request.json --format json > ../../../../.cache/analog-lvs.json
  test "$?" -eq 3 || exit 1
  report=../../../../manifests/evidence/item4.analog.json
  uvx --from "$pin" klt lvs --check "$report" &&
    uvx --from "$pin" klt lvs --check "$report" --rerun
)
scripts/check-ci.sh fresh
scripts/check-ci.sh signoff
```

## Erratum (2026-12-11, PR #406, routed assembly from #407)

Strict foundry LVS pairs 243 of 251 devices, 163 of 169 nets and 35 of 37
pins on the 10:05 assembly. The production verdict is `mismatch` (exit 3).
The 109-device result above used the 07:17 GDS. On the 10:05 GDS, the
earlier reference used by #407 paired 85 devices.
[07:17 report with physical core cards](https://github.com/2AMLogic/sg13g2-serdes/blob/6f288762106ef74b5bdbb17b8871a46b7f638bb8/manifests/evidence/item4.analog.json) ·
[10:05 report before the reference update](https://github.com/2AMLogic/sg13g2-serdes/blob/adf799230af84ba3a1703f741b32cad71a348aa5/manifests/evidence/item4.analog.json)

| Production input | SHA-256 |
| --- | --- |
| Routed `2026-12-11-t100504-fc4b089/serdes_analog_top.gds` | `74e6a706e809e28e403c799b7d2a1bf55dd322fc0194c2a5226293b9af6bff88` |
| Generated `serdes_analog_top.cir` | `e0f696a6737e995e02581203ae2c07b057f1797b0df82a8820ff067f4a2ae7f0` |
| IHP v0.3.0 `sg13g2.lvs` | `e01bcb1ec5858e8069bade8f7fd7ec28c1026fc2fd0590e8f611d3398a5bbbd7` |
| Strict `top.request.json` | `bc90903841083bf8203003ef2c708eb4fff9336d93ee2dec2250449c55c796b2` |

The report counts 81 HBTs on each side. Four RX pad resistors and four ESD
clamps on each side remain unpaired. The report assigns its 24 errors to
devices (16) and nets (8). The four unmatched pin entries are warnings
on the two RX pad signals. The separate diagnostic reference with drawn
pad sizes pairs all 37 ports on this stream. The independent pad-sizing
work remains open in #404.
[Production report](../../../../manifests/evidence/item4.analog.json) ·
[Diagnostic port comparison](../records/2026-12-11-t100504-fc4b089/ports.lvs.json)

With klt 0.10.0, both `klt lvs --check` and `--check --rerun` returned 0.
All 13 freshness checks passed. Signoff reproduced 11/22 items met and
graded analog item 4 `unmet/check_failed`. The replay commands above use
the updated request.
[Signoff record](../../../../manifests/sg13g2-serdes.signoff.json)

**RX pad sizing, 2026-12-11 (#404).** The current request names the top
assembled with the resized RX pad. Its SHA-256 is
`fd812f74c3de747f98508b9ae09c184d9de554291ca7e36c3e5235b4ddc164aa`
for the request and `fe996ef81703bc4eb1bfdb3f94abe7fd2055991247c812d28302e9e82227870e` for the GDS. The full
comparison reports `mismatch`. The separate unsimplified readback verifies
the four physical RX pad resistors and their VSS substrate.
[Assembly and measured resistances](../records/2026-12-11-t100727-d3594ce/record.md)

**Re-derived on the label-localised top, 2026-12-11 (#404, merge of #405).**
The request now names `../records/2026-12-11-t103428-d3594ce/serdes_analog_top.gds`
(SHA-256 `d063fb3ba23513d54f92b043b90e83e6c4e42988819f2473ba53f7e33928545f`)
and keeps `ignore_top_ports_mismatch=false`; the request SHA-256 is
`a28f660969ac57da1002d2ae8cb1121ecec73588c8ee1ff637ab4a36ff38b791`. The comparison still
reports `mismatch`. This supersedes the request and GDS hashes in the
preceding "RX pad sizing" paragraph, which stays as written.
[Assembly and measured resistances](../records/2026-12-11-t103428-d3594ce/record.md)

**Erratum (2026-12-11, PR #408 after #406).** The strict LVS replay uses the
t103428 GDS and request identified above, with the physical core reference
from #406 (SHA-256 `e0f696a6737e995e02581203ae2c07b057f1797b0df82a8820ff067f4a2ae7f0`).
At klt 0.10.0 it pairs 243 of 251 devices, 163 of 169 nets and 35 of 37 pins.
The verdict is `mismatch` (exit 3). The production reference still has four
ideal RX pad resistors. The separate pad readback verifies the resized devices.
[Strict LVS report](../../../../manifests/evidence/item4.analog.json) · [Pad readback](../records/2026-12-11-t103428-d3594ce/rx-pad-resistors.csv)

## Erratum (2026-12-11, PR #268, merge with main at 5fa1207)

The reference was regenerated with `gen_reference.py` and is byte-identical to
the committed `serdes_analog_top.cir` (SHA-256 `2611ed8ad3711d9485ae64b3dbdfd58a6d3459112a18dad54155e021ca375eac`).
The request now names `../records/2026-12-11-t113715-a832d64/serdes_analog_top.gds`
(SHA-256 `b8c149279325ecc366325fdea2a89a70f1ebcfea3a19c0eac3602cee28203abd`); the request SHA-256 is
`b19e9132ab6ddac4a7d63c396eb539359cb3d27e47e57bd150f90b7da4f19ac7`. Strict production LVS at klt 0.10.0 reports
`mismatch` (exit 3), pairing 251 of 259 devices, 171 of 177 nets and 35 of 37
pins (24 errors); `klt lvs --check` and `--check --rerun` return 0. Analog item 4
remains unmet (#128). This supersedes the request and GDS hashes of the
preceding paragraphs, which stay as written.
[Production report](../../../../manifests/evidence/item4.analog.json)

## Erratum (2026-12-11, PR #268, merge with main at efc8b74)

Main's TX pad record (#409) changed the pad input, so the top was reassembled
as `../records/2026-12-11-t120604-6820176/serdes_analog_top.gds` (SHA-256
`fa16e0fb87797f743fd50c58593a928d2b84f07edcf1795b96f94cf55d43445d`); the request
SHA-256 is `8b61eb2a39fc15182dd52b720a9d10160a3f2cdee0885841248dae63a05c6ba4`. The reference is unchanged
(SHA-256 `2611ed8ad3711d9485ae64b3dbdfd58a6d3459112a18dad54155e021ca375eac`).
Strict production LVS at klt 0.10.0 reports `mismatch` (exit 3), pairing 251 of
259 devices with 24 errors, the same counts as the preceding replay. Analog
item 4 remains unmet (#128). This supersedes the request and GDS hashes of the
preceding paragraphs, which stay as written.
[Production report](../../../../manifests/evidence/item4.analog.json)

**Erratum, 2026-12-15 (issue #249).** `mux2to1_cml` gained `XCvlm`, the MiM
bypass on its load return, so `gen_reference.py` now projects
`CCvlm vlm vss cap_cmim w=58u l=58u m=1` into each of its two instances.
`top.request.json` names the [new routed GDS](../records/2026-12-15-t175910-86c0256/record.md)
and `top.request.sha256` therefore holds
`89def8b1d31359b1a4f4c453656360162f90e594640c63bf347a60d7fabb51dd`.
Strict production LVS at klt 0.10.0 reports `mismatch` (exit 3) with the same
`mismatch_count` 28 and `error_count` 24 in the same categories as the
preceding replay; its device census carries 9 `cap_cmim` on each side (was 7).
Analog item 4 remains unmet (#128). The paragraphs above stay as written.
[Production report](https://github.com/2AMLogic/sg13g2-serdes/blob/a1e1f3a96163782b1e2ebe1677c704650470f6ff/manifests/evidence/item4.analog.json)

## Erratum (2026-12-16, #128) — strict routed LVS matches

The four RX pad resistor cards now use the schematic sizing rule. Each
50 Ω termination has a 5.975 × 1 µm stripe and each 4 Ω series resistor
has a 3.295 × 8 µm stripe. All four are three-terminal `rsil` devices
with VSS substrates. The native ESD diode cards come from the TX and RX
schematics. [RX pad sizing rule](../../rx/resistor-sizing.md#rx-pad-terminations-and-series-resistors)

On the routed `2026-12-11-t120604-6820176` top, the SG13G2 v0.3.0 foundry
runset with strict port names now reports **match** (exit 0) at the
production klt 0.10.0 pin. It pairs all 259 devices, 177 nets and 37 pins,
including 81 `npn13G2` HBTs on each side. Coverage identifies 35 unused
runset classes. [Production LVS report](https://github.com/2AMLogic/sg13g2-serdes/blob/1c48600bdfaeb6ccf6c2d06f912fc225727269f4/manifests/evidence/item4.analog.json)

| Input | SHA-256 |
| --- | --- |
| Routed GDS | `fa16e0fb87797f743fd50c58593a928d2b84f07edcf1795b96f94cf55d43445d` |
| Generated reference | `af9566a22edf819ae590784e91295b01d1a2e2dc1977d0ce3196cee65a39f751` |
| Strict request | `8b61eb2a39fc15182dd52b720a9d10160a3f2cdee0885841248dae63a05c6ba4` |
| Foundry runset | `e01bcb1ec5858e8069bade8f7fd7ec28c1026fc2fd0590e8f611d3398a5bbbd7` |

**Production signoff.** The manifest binds `4.analog` to the report and
the GDS digest above. The published 0.10.0 reader returns a null
`device_census.reference_source` on the three-terminal ESD cards, so the
item grades `unmet/runset_unrecognised_device`. All 13 freshness axes and
the byte-for-byte signoff check pass at 11/22 items met.
[Signoff record](https://github.com/2AMLogic/sg13g2-serdes/blob/1c48600bdfaeb6ccf6c2d06f912fc225727269f4/manifests/sg13g2-serdes.signoff.json)

**ESD source census.** On the same inputs, upstream tag v0.10.4
(`0d935c6c53e45a4cea0e23e13358ee291c45831f`) reports a strict match and
counts four `DIODEVDD_2KV` and four `DIODEVSS_2KV` in the source census.
Grading that report with the same tag's tiers document gives `4.analog: met`
and 12/22 items met. As of December 16 its PyPI publication is waiting.
[v0.10.4 comparison](2026-12-16-klt-0.10.4.json) · [Upstream publication](https://github.com/2AMLogic/klayout-tools/actions/runs/49236181481)

**Removed-device control.** Removing only the TX bias `QQref` from the
passing reference changes the verdict to `mismatch` (exit 3) at both
versions. The layout retains 81 HBTs and the reference drops to 80.
To replay at the production pin, run from `layout/analog/top/lvs` after
provisioning the PDK.

```bash
set -eu -o pipefail
pin=$(jq -er .klt_signoff_install ../../../toolchain.json)
report=../../../../manifests/evidence/item4.analog.json
python3 -I gen_reference.py | cmp - serdes_analog_top.cir
sha256sum -c top.request.sha256
uvx --from "$pin" klt lvs --check "$report"
uvx --from "$pin" klt lvs --check "$report" --rerun
scratch=$(mktemp -d)
sed '/^QQref /d' serdes_analog_top.cir > "$scratch/removed.cir"
test "$(grep -c '^QQref ' serdes_analog_top.cir)" -eq 1
rc=0
jq --arg ref "$scratch/removed.cir" '.reference.netlist = $ref' top.request.json |
  uvx --from "$pin" klt lvs - --format json > "$scratch/removed.json" || rc=$?
test "$rc" -eq 3
jq -e '.status == "mismatch" and .device_census.layout.npn13G2 == 81
       and .device_census.reference.NPN13G2 == 80' "$scratch/removed.json"
```

## Erratum (2026-12-22, #128) — analog item 4 grades met

The dedicated signoff pin now reads `klayout-tools==0.10.9`, the newest
published release and one that carries upstream PR #9818. The request, the
routed GDS and the reference are unchanged from the December 16 record.
The SG13G2 v0.3.0 foundry runset with strict port names reports **match**
(exit 0) at the new pin, pairing all 259 devices, 177 nets and 37 pins. The
source census now counts four `DIODEVDD_2KV` and four `DIODEVSS_2KV` devices,
so the grader accepts the report.
[Production LVS report](../../../../manifests/evidence/item4.analog.json)

| Input | SHA-256 |
| --- | --- |
| Routed GDS | `fa16e0fb87797f743fd50c58593a928d2b84f07edcf1795b96f94cf55d43445d` |
| Generated reference | `af9566a22edf819ae590784e91295b01d1a2e2dc1977d0ce3196cee65a39f751` |
| Strict request | `8b61eb2a39fc15182dd52b720a9d10160a3f2cdee0885841248dae63a05c6ba4` |
| Foundry runset | `e01bcb1ec5858e8069bade8f7fd7ec28c1026fc2fd0590e8f611d3398a5bbbd7` |

**Production signoff.** `4.analog` grades **met** and 12 of 22 T1 items are
met. No other item changed status. The report carries
`klt_reinstall_spec: klayout-tools==0.10.9`, the wheel's build commit
`af4268097dde` is the v0.10.9 tag commit, and both `klt lvs --check` and
`--check --rerun` return 0. All 13 freshness axes and the byte-for-byte
signoff check pass at the pin. The citation still qualifies coverage as
partial: the runset discloses 35 classes the design does not instantiate, and
`power_connectivity` is `unchecked` because this engine reports no
instance-level power connectivity.
[Signoff record](../../../../manifests/sg13g2-serdes.signoff.json)

The comparison body is identical to the v0.10.4 tag comparison linked above;
only the provenance version fields differ. The 0.10.9 grader additionally
discloses `deck_drift` on the DRC and ERC citations: the curated deck it
bundles (`sha256:bcfa8067d9f7…`) differs from the 0.9.0 and 0.10.0 decks those
reports ran with. The disclosure changes no grade. Regenerating that evidence
belongs to the next `klt_install` bump, which stays at 0.10.0.

**Removed-device control.** Removing only the TX bias `QQref` from the
passing production reference still changes the verdict to `mismatch` (exit 3)
at 0.10.9. The layout retains 81 HBTs; the reference drops to 80 and its
source census from 56 to 55. The replay block above reads the pin from
`layout/toolchain.json` and runs unchanged.

## Combined TX bypass and RX pad reference (2026-12-16)

On the [December 15 routed top](../records/2026-12-15-t175910-86c0256/record.md),
the reference includes the TX mux bypass from #249 and the four schematic-sized
RX pad resistors from #128. Its SHA-256 is
`1d1f21fa94573edf9dd5b61c9e03d64c460600d7ab897d261ff161068a3fb7bf`.
The strict foundry runset at klt 0.10.0 matches all **261 devices, 177 nets
and 37 pins**, including nine MiM capacitors on each side. The run reports
zero mismatches and zero errors. [Production LVS report](../../../../manifests/evidence/item4.analog.json)

For a negative control, removing the single `CCvlm` card from the mux
subcircuit removes both bypass instances from the reference. The layout
then has nine MiM capacitors and the reference has seven. Strict LVS
exits 3 with five errors.

The production reader returns `null` for `device_census.reference_source`
on the three-terminal ESD cards. Analog item 4 therefore grades
`unmet/runset_unrecognised_device`, with 11 of 22 T1 items met.
[Production signoff record](../../../../manifests/sg13g2-serdes.signoff.json)

## Erratum (2026-12-25, PR #426) — merged assembly with the TX bypass

The two sections above describe different assemblies: the December 16 one with
the `Cvlm` bypass, and the December 22 one without it. PR #426 merges both.
The [December 25 assembly](../records/2026-12-25-t121015-68a3579b/record.md)
(GDS sha256 `e80eb0176698577922e4faaaa5c8c8948ced3a4ddb2bf3ed1566a5c4ce86eea8`,
reference sha256
`1d1f21fa94573edf9dd5b61c9e03d64c460600d7ab897d261ff161068a3fb7bf`) matches at
`klayout-tools==0.10.9`: 261 devices, 177 nets, 37 pins, zero errors. Removing
`CCvlm` from the reference gives `mismatch` with five errors. The
[production report](../../../../manifests/evidence/item4.analog.json) now
describes this assembly.

## Erratum (2026-12-25, #456) — new routed top

The request now names
`../records/2026-12-25-t101217-edb8d3a/serdes_analog_top.gds`. This supersedes
the GDS and request hashes of the preceding paragraphs, which stay as written.
The reference and the foundry runset are unchanged. At klt 0.10.9 the strict
comparison reports **match** (259/259 devices, 177/177 nets, 37/37 pins);
`klt lvs --check` and `--check --rerun` return 0. Removing only `QQref` from the
reference gives `mismatch` (exit 3), 81 layout against 80 reference HBTs.

| Input | SHA-256 |
| --- | --- |
| Routed GDS | `c4ad16503f7a950eb09d9025c5dd44aceaf4d5c77bab908c90acf54cd7a6c5c6` |
| Strict request | `f9cc99ce619be422ee9d207611eb20a978b5001338a4b0f10f10296bf09e854b` |

[Production report](../../../../manifests/evidence/item4.analog.json) ·
[Assembly record](../records/2026-12-25-t101217-edb8d3a/record.md)

## Re-run on the re-sized CTLE, 2026-12-27 (#475)

`top.request.json` now names
`../records/2026-12-27-t013529-4715a07/serdes_analog_top.gds` (SHA-256
`17d8fba41d4d20a8a942ba014b0c5973374cf37509509d92c2cf47649e4c60f9`).
`serdes_analog_top.cir` is the `gen_reference.py` output for the #475 netlists.
Strict foundry LVS at klt 0.10.9: `match`, 259/259 devices, 177/177 nets,
37/37 pins (`manifests/evidence/item4.analog.json`). The removed-device control
was not repeated on this GDS.
[Assembly record](../records/2026-12-27-t013529-4715a07/record.md)

## Erratum (2026-12-27, issue #475, PR #486)

The [revised assembly](../records/2026-12-27-t021727-0f02c15/record.md) supersedes the 26 µm CTLE layout. The [strict LVS request](top.request.json) now compares its GDS to the reference generated at `0f02c15`. The [foundry-runset report](../../../../manifests/evidence/item4.analog.json) returns `match`.

## Erratum (2026-12-27, issue #336, PR #491, commit 5689840b)

The [routed top with the 6 µm mux second-inverter NMOS](../records/2026-12-27-t193109-5689840b/record.md) supersedes `2026-12-27-t021727-0f02c15`; the preceding section's GDS and request hashes stand as written. `serdes_analog_top.cir` is the `gen_reference.py` output for the netlists at `5689840b`: against the preceding reference it differs only in `MMN2a` and `MMN2b` (`w=8u` to `w=6u`), the [TX schematic netlist](../../../../design/tx/netlists/tx_top.spice) having changed in those two devices (issue #336). The [strict LVS request](top.request.json) now names the new GDS. At klt 0.10.9 the strict comparison returns `match`, 259/259 devices, 177/177 nets, 37/37 pins; `klt lvs --check` and `--check --rerun` return 0, and the removed-device control (`QQref`) gives `mismatch` (exit 3), 81 layout against 80 reference HBTs. The runset is unchanged (`sha256:e01bcb1ec5858e8069bade8f7fd7ec28c1026fc2fd0590e8f611d3398a5bbbd7`).

| Input | SHA-256 |
| --- | --- |
| Routed GDS | `2db045afaa3d354b1f6ffacc837cf3a3fdcf5389f0abf685aefe40da81a0217a` |
| Generated reference | `de3ca60533af7893c96f259889cc57d3acba3ace0e37e5472bdbb43046e2ba89` |
| Strict request | `f0acc171975d2856d610af62e7afe05507621dccfe91eb8668b400f7950dc22d` |
| Foundry runset | `e01bcb1ec5858e8069bade8f7fd7ec28c1026fc2fd0590e8f611d3398a5bbbd7` |

[Production report](../../../../manifests/evidence/item4.analog.json)

## Merged 6 µm mux and bypass, 2026-12-29 (#426)

The [new top](../records/2026-12-29-t234107-b3c69323/record.md) supersedes the two
December 25 assemblies and the December 27 top. The regenerated reference
includes `CCvlm` in each mux. The [strict request](top.request.json)
at klt 0.10.9 matches 261 devices, 177 nets and 37 pins, including nine
MiM capacitors on each side. [Production report](../../../../manifests/evidence/item4.analog.json)
