# Work Plan

This snapshot summarizes the GitHub backlog. The [roadmap](ROADMAP.md) describes the project's milestones.

<!-- guide:plan-body:start -->
_Generated: 2026-12-07T21:40:59Z (snapshot; compare against live labels)_
## Operator Attention: Merge-Risk-Hold Pileup

Judge-approved PRs under a hold (`loom:blocked` or `loom:operator`) — a human merge decision, or the prerequisite shown, is missing.

- **#247**: spec,sim/rx: committed rppd window source and RX termination corner record (G1/R9) *(held: champion ratification hold)*
- **#346**: docs(spec): ratify DR-008 decision 1 (B1) at the 625 MHz word boundary and reconcile DR-001 *(held: champion ratification hold)*

## Very Important

`loom:very-important` (one counts per workspace); every stage takes these first.

- **#2**: Draft and ratify the target spec *(held)*

## Important

`loom:important`; taken before unlabelled work.

- **#44**: Install the two-key ratification path and ratify spec/target-spec.md *(held)*
- **#127**: T1 item 2 follow-up (layout, analog): route the placed analog cells so they can be LVS-checked
- **#134**: rtl: second-order CDR loop with fractional integral path (DR-011)
- **#249**: design: R3 collector overshoot at the +10% supply (TX predriver/mux, RX latch/clk-buffer nodes over 1.32 V) *(held)*
- **#266**: rx: bring latch and clk-buffer collector nodes under R3's 1.32 V at +10% supply (operator ruling on #249)
- **#338**: TX mux exceeds the R3 collector ceiling at 0.300 Vpp clock drive *(held)*

## Ready

Human-approved issues (`loom:issue`) ready for implementation — excluding held (`loom:blocked`/`loom:operator`/`loom:frozen`), `loom:building`, and issues with an open linked PR (native admission `OPEN_PR`; listed under Issues with Open PRs).

- **#342**: Define the routed analog cells once for evidence generation and freshness checks

## Issues with Open PRs (Not Dispatchable)

`loom:issue` issues an open linked PR already holds — native admission would refuse them (`OPEN_PR`); listed with the PR and its stage, not counted above.

_None._

## In Progress

Issues currently being built (`loom:building`).

- **#134**: rtl: second-order CDR loop with fractional integral path (DR-011)
- **#240**: spec: evidence gate G1 (R9): committed source and RX run for the rppd tolerance window
- **#241**: spec: evidence gate G3 (R2): clock-domain list and PVT/post-layout record for CMOS stages at >= 1.25 GHz
- **#253**: spec: decide where the RX CML-to-CMOS boundary sits; the deserializer behind the four converters is not implemented and its first stage would be CMOS at 2.5 GHz
- **#266**: rx: bring latch and clk-buffer collector nodes under R3's 1.32 V at +10% supply (operator ruling on #249)
- **#286**: Characterize the TX pad swing shortfall against R4 at 1.08 V
- **#308**: Committed tx_mosck_*.sp decks are stale against design/tx/netlists/predriver.spice (DR-015 evidence predates bad094e)

## PRs Awaiting Review

PRs waiting on Judge (`loom:review-requested`).

_None._

## Approved (Awaiting Merge)

PRs that passed review (`loom:pr`); unmarked PRs are queued for Champion auto-merge, PRs marked `*(held …)*` are not (the hold decides).

- **#47**: docs(spec): propose ratification of target spec with DR-017 scope record
- **#247**: spec,sim/rx: committed rppd window source and RX termination corner record (G1/R9) — closes #240 *(held: champion ratification hold)*
- **#254**: feat: add the clock-domain stage list and a latch-driven RX converter record for gate G3 — closes #241
- **#344**: feat(rtl): second-order CDR loop filter with a fractional integral path (DR-011) — closes #134
- **#346**: docs(spec): ratify DR-008 decision 1 (B1) at the 625 MHz word boundary and reconcile DR-001 *(held: champion ratification hold)*

## Proposed

Issues carrying `loom:curated`.

- **#2**: Draft and ratify the target spec *(curated)* *(held)*
- **#44**: Install the two-key ratification path and ratify spec/target-spec.md *(curated)* *(held)*
- **#127**: T1 item 2 follow-up (layout, analog): route the placed analog cells so they can be LVS-checked *(curated)*
- **#134**: rtl: second-order CDR loop with fractional integral path (DR-011) *(curated)*
- **#180**: Remove scripts/klt-pin.env: derive the klt version from layout/toolchain.json in check-ci.sh *(curated)* *(held)*
- **#194**: Consider bumping the klayout-tools pin 0.9.0 → 0.9.2 for the gen-compose fail-loudly via-crowding rejection *(curated)* *(held)*
- **#220**: Root-cause the double record reservation seen on the 2-core CI runner (PR #216 hardened it without reproducing it) *(curated)* *(held)*
- **#240**: spec: evidence gate G1 (R9): committed source and RX run for the rppd tolerance window *(curated)*
- **#241**: spec: evidence gate G3 (R2): clock-domain list and PVT/post-layout record for CMOS stages at >= 1.25 GHz *(curated)*
- **#243**: spec: evidence gate G4 (R9): SDD11 S-parameter record of termination plus extracted pad to 5 GHz *(curated)* *(held)*
- **#251**: rx: lvl_cml2cmos gives no valid CMOS level inside the first-look window at 43 of 45 corners (schematic, latch-driven) *(curated)* *(held)*
- **#253**: spec: decide where the RX CML-to-CMOS boundary sits; the deserializer behind the four converters is not implemented and its first stage would be CMOS at 2.5 GHz *(curated)*
- **#266**: rx: bring latch and clk-buffer collector nodes under R3's 1.32 V at +10% supply (operator ruling on #249) *(curated)*
- **#286**: Characterize the TX pad swing shortfall against R4 at 1.08 V *(curated)*
- **#308**: Committed tx_mosck_*.sp decks are stale against design/tx/netlists/predriver.spice (DR-015 evidence predates bad094e) *(curated)*
- **#336**: TX mux does not switch at the 0.4 Vpp clock-swing bound at slow/1.08 V/−40 °C (DR-015) *(curated)* *(held)*
- **#338**: TX mux exceeds the R3 collector ceiling at 0.300 Vpp clock drive *(curated)* *(held)*

## Proposed (Architect / Hermit)

- **#180**: Remove scripts/klt-pin.env: derive the klt version from layout/toolchain.json in check-ci.sh *(hermit)* *(held)*

## Epics

_None._

## Backlog Balance

| Bucket | Count |
|------|-------|
| Operator merge-risk holds | 2 |
| Very important | 1 |
| Important | 6 |
| Ready (`loom:issue`, net of holds/building/open-linked-PRs) | 1 |
| In Progress (`loom:building`) | 7 |
| Held, no other bucket | 11 |
| PRs awaiting review | 0 |
| Approved PRs awaiting merge | 5 |
| Curated | 17 |
| Architect / Hermit proposals | 1 |
| Active epics | 0 |
<!-- guide:plan-body:end -->
