# Roadmap

`sg13g2-serdes` is a single-lane 10 Gb/s-class SerDes on IHP SG13G2: HBT
current-mode logic at the serial edge, CMOS behind it, moving raw bits and
proving them with on-chip PRBS. It is driving toward T1 (sim-validated) on the
klayout-tools evidence checklist (`manifests/design-evidence-tiers.md`, tracker
#5), with every claim traced to a recorded PVT result against a ratified spec,
and from there up the README's maturity ladder to a shuttle seat and measured
silicon. 10 Gb/s is the target; 5 Gb/s is the fallback and 12.5 Gb/s a stretch
that does not drive architecture.

Status as of 2026-12-22, `main` @ `3db1913`. This file orders the work. The
evidence of record is `manifests/sg13g2-serdes.signoff.json`, the append-only
records under `sim/` and `layout/`, and the decision records in
[`spec/decisions/`](spec/decisions/); where this page and a record disagree,
the record is right.

## Where it stands

Design sources, layout and testbenches for both partitions are on `main`. The
spec is still **PROPOSED** (#2), so results are graded against draft rows, and
every figure is simulated, never measured. The partitions are not assembled
into one top-level block ([README](README.md)).

Position on the T1 checklist (`manifests/design-evidence-tiers.md`, tracker #5),
read from the verdict of record `manifests/sg13g2-serdes.signoff.json`
(klt 0.10.9, kept current by CI): **14 of 22 items met**.

| Item | Analog | Digital | Evidence or reason |
|---|---|---|---|
| 1 Design sources | met | met | `manifests/evidence/item1.json` |
| 2 Layout | met | met | `layout/analog/top/records/2026-12-31-t075815-30b4148a/`, `layout/digital/records/2026-12-25-t233012-b990901/` |
| 3 DRC clean | met | met | The [routed analog DRC report](layout/analog/top/records/2026-12-31-t075815-30b4148a/drc.json) and the digital report are clean. See the [partition reports and deck coverage](layout/README.md#drc-t1-item-3-26). |
| 4 LVS clean | met | met | `manifests/evidence/item4.json` (digital), `manifests/evidence/item4.analog.json` (analog, #128) |
| 5 Corner verification vs a ratified spec | unmet | unmet | no ratified spec (#2) |
| 6 Monte Carlo | unmet | unmet | no ratified spec (#2) |
| 7 Post-layout verification | unmet | unmet | not started |
| 8 Characterization report | unmet | unmet | Started: the [evidence map](verification/evidence-map.md) traces TX and RX records to the proposed rows, all partial or failed; no verdict until #2 is ratified |
| 9 Testbenches shipped | met | met | `manifests/evidence/item9.json` pins `verification/testbench-inventory.json` |
| 10 Repo hygiene | met | met | `manifests/evidence/item10.json` |
| 11 Power delivery | met | met | digital: `layout/digital/erc-records/2026-12-25-t234323-05e1e11/`; analog: `layout/analog/top/erc-records/2026-12-31-t080051-30b4148/` (#29) |

Qualifications the table does not show:

- **Analog DRC is clean within the curated deck's scope.** The routed top of
  `2026-12-31-t075815-30b4148a` has 0 markers and no waiver under the 0.10.0
  deck (#456). The deck does not model the `LU.*`/`Pad.*` rules or check
  `NW.b1` and four pSD rules, and the foundry DRC deck was not run on the top
  ([layout/README.md](layout/README.md#drc-t1-item-3-26)).
- **Analog LVS `met` rests on the foundry runset.** The strict comparison
  pairs 259/259 devices, 177/177 nets and 37/37 pins
  (`manifests/evidence/item4.analog.json`) and is graded `met` at klt 0.10.9
  (#128). The runset discloses 35 classes the design does not instantiate,
  and the report's `power_connectivity` is `unchecked`: that half of item 4
  was not asked on this engine.
- **Analog item 11 is the structural half on one layout.** The ERC supply
  record (`layout/analog/top/erc-records/2026-12-31-t080051-30b4148/`) grades
  the GDS the analog LVS request names, with `vdd` and `vss` resolved through
  the child cells' supply labels as well as the top's ports. It declares no
  `nets[].roles`, so a severed unlabelled rail is not measured, and no
  IR-drop or EM analysis exists (not yet a T1 item).
- **Post-route timing is open at one corner.** The 2026-12-25 record meets
  setup in five of six corners at the 1.6 ns word clock and misses at slow
  1.08 V, 125 C by 0.652 ns (399 endpoints); hold is met in all six
  ([record](layout/digital/records/2026-12-25-t233012-b990901/record.md)).
- **R3 (no collector above 1.32 V) is not held everywhere.** The operator kept
  R3 as written and ruled the over-limit nodes are redesign work (#249). The
  RX latch still exceeds it under per-resistor mismatch (#429). At the former
  0.300 Vpp failure the adopted TX mux now peaks at 1.29597 V with the fine
  solver setting ([#338 range study](sim/tx/records/20270101-054000-470a7178-mux-r3-range/record.md)).
- **The stage boundary is ruled, not built.** The operator chose DR-008 B1 on
  #253: the whole 2:1 tree and divider chain in CML, converters at the 625 MHz
  word boundary. [`spec/clock-domains.md`](spec/clock-domains.md) lists those
  stages as not implemented, and the RX netlist still converts at 5 Gb/s.

Outside the checklist: the second-order CDR loop of DR-011 is in RTL (#134),
and the behavioural link benches read its parameters from the RTL
([sim/README.md](sim/README.md)). R18 and R19 run on devices extracted from the
pad cell (DR-012, DR-013). Both review-key directories are installed
(`ratification/`).

## Now

In progress on the tracker; each entry names its issue and PR so it can be
checked instead of trusted.

1. **TX mux under the R3 ceiling** — #249, PR #426. The bypass proposal in
   #426 clears R3 by 4.5 mV at its worst sample. It is separate from the
   adopted squarer changes verified in #338. Both designs compared in #426
   miss the ±30 mV switching thresholds at −40 °C and 27 °C
   (`ss_wcs`, 1.08 V). The operator held ratification until a redesign meets
   those thresholds or DR-005 explicitly limits its claim to the catalog tier.
   [December 19 ruling on #426](https://github.com/2AMLogic/sg13g2-serdes/pull/426#issuecomment-7877901500)
2. **RX R3 margins under resistor mismatch** — #349, PR #424; the latch
   failure it records needs a design disposition, #429.
3. **Record the B1 boundary in the spec** — #253, PR #346 (changes requested):
   ratify DR-008 decision 1 and reconcile DR-001.
4. **R9 `rppd` tolerance source and RX termination record** — #240 (G1).
   The operator kept PR #247 parked. Beyond the merge conflict, G1 needs new
   Monte Carlo runs with a deterministic negative control, an account of contact
   sensitivity, and Erratum 5 using the derived 0.53 Ω `MATRPPD` bound.
   #301, #302 and #345 wait on it. [December 19 ruling on #247](https://github.com/2AMLogic/sg13g2-serdes/pull/247#issuecomment-7870072164)
5. **TX clock-swing decks and freshness** — #308, PR #315 (operator-held);
   #320 follows it.
6. **TX pad swing against R4 at 1.08 V** — resume PR #288 on a fleet worker.
   Rerun its 21 corrected requests and record the full-grid comparison.
   [Rerun commands on #286](https://github.com/2AMLogic/sg13g2-serdes/issues/286#issuecomment-7189305787)

## Next

- **Extend the adopted TX mux evidence past the schematic bench.** With the
  first squarer inverters widened (#520) the cell passes the ±33 mV cycle
  screen at all 405 sampled points (MOS, HBT and RES untied) at the retained
  0.400 Vpp per loaded clock input, with 20 ps edges and with a 5 GHz
  sinusoid; worst margin +5.07 mV (sinusoid, `mos_ss`, 1.08 V, -40 C)
  ([record](sim/tx/records/20261231-074500-30b4148a-mux-inv1/record.md)).
  [DR-015](spec/decisions/DR-015-mux-clock-swing.md) records the earlier
  switching failures; it stays `proposed`. Beyond the resistor samples in
  #338, device mismatch, extracted parasitics and the loaded-pad R4 check stay open.
  Not filed.
- **Implement the B1 stages** once PR #346 lands: the CML divider chain and
  serializer/deserializer stages S1 to S3, the TX word-data converter, and the
  RX rework to convert at the word boundary
  ([`spec/clock-domains.md`](spec/clock-domains.md)). Not filed.
- **Close the evidence gaps under #238.** #240 (G1, R9) is the only open
  child issue. PR #254 closed #241 with the clock-domain inventory. G3 (R2)
  remains open. Specify the converter timing limits at the intended loads
  and grade extracted timing against them. [G3 gate table](spec/clock-domains.md#gate-g3-status)
- **Items 5 to 8** after ratification. Not filed; there are no ratified rows
  to grade against yet.

## Later

- **Behavioural-model fit validation** (DR-002, validation-plan G4). The latch
  records are fit inputs only; no model is validated on held-out corners
  ([evidence map](verification/evidence-map.md)).
- **Sampler offset and noise statistics.** The first latch-offset population used unequal
  thermal histories for its two writes. R8 awaits the corrected fleet population and
  reversed-order controls (#457). Sampler noise remains an unfitted assumption.
- **Clock provider and R20 random jitter** (validation-plan G6,
  [`spec/clock-requirement.md`](spec/clock-requirement.md)). No sibling is a
  complete provider today.
- **Pad capacitance.** DR-012: the 100 fF target is not met, the 150 fF
  fallback trigger is not hit.
- **Post-layout re-simulation** (item 7). Every traced result is a schematic
  bench.
- **Assembly of the two partitions, shuttle seat, measured silicon**: the
  later rungs of the README's maturity ladder. `measurements/` is empty.

## Blocked and waiting

| Waiting on | What | Where |
|---|---|---|
| Operator | Ratify the target spec; the proposal PR is operator-held | #2, #44, PR #47 |
| Operator | Post or authorize the correction to **0.400 Vpp per loaded 5 GHz clock input** on VCO #319, PLL #312 and LC PLL #206. Link the replies on #315. The EE review still requests changes on the nominal-resistor R3 violation, minimum loaded-pin slew, and how increasing mux swing reduces R3 headroom. | PR #315 ([operator handoff](https://github.com/2AMLogic/sg13g2-serdes/pull/315#issuecomment-7497956734), [EE review](https://github.com/2AMLogic/sg13g2-serdes/pull/315#issuecomment-7513036793)), then #320 |
| Operator | Manual acceptance check on a provisioned host | #180 |
| Fleet worker with `batch-runner-submit` | Run the corrected R4 sweep on the existing, blocked PR | #286, PR #288 |
| 45-corner fleet verification | Adopt or drop the HBT RX converter candidate | #374, PR #372, #251 |
| Next item-9 re-attestation | Migrate the six-deck TX corner workaround | #263 |
| PR #247 | `rppd` bench corrections | #301, #302, #345 |

The forge, not this document, is the source of truth for what is ready to
build; a snapshot of a moving tracker decays in hours. The live queues are
`gh issue list --label loom:issue` and `gh pr list`.

## Not planned

- A PLL or VCO here; the repo specifies the clock it needs ([README](README.md)).
- Line coding (8b/10b, 64b/66b) or any protocol layer ([README](README.md)).
- Letting the 12.5 Gb/s stretch drive architecture, or relaxing a spec row to
  make a result pass ([CLAUDE.md](CLAUDE.md)); R3 and the 0.4 Vpp clock bound
  were both kept on that footing (#249, #336).

## Open direction questions

1. Does ratification of the target spec (PR #47) wait for the open R3 and R4
   design failures to be fixed, or can the rows be ratified as targets
   now so that T1 items 5 to 8 can be filed?
2. The validation plan's G3 stop condition is "negative slack after one
   restructure round → B3", and the slow 1.08 V corner still misses by 0.652 ns
   after the closure round. Does that trigger the 312.5 MHz fallback, or is the
   corner to be closed (or re-scoped) under the B1 ruling on #253?
3. Under B1 the RX converter moves to the 625 MHz word boundary. Is the 5 Gb/s
   converter work (#251, PR #372, #374) still wanted, or superseded?
4. When should we file the drafted four-phase and jitter requirements with
   `sg13g2-lc-pll` for validation-plan G6? Swing and load are already tracked
   in VCO #319, PLL #312 and LC PLL #206. [Draft clock request](spec/clock-requirement.md#requirement-to-file-on-the-closest-sibling-sg13g2-lc-pll) · [Sibling issues in DR-015](spec/decisions/DR-015-mux-clock-swing.md)
