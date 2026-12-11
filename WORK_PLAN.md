# Work Plan

This snapshot summarizes the GitHub backlog. The [roadmap](ROADMAP.md) describes the project's milestones.

<!-- guide:plan-body:start -->
_Generated: 2026-12-11T04:13:08Z (snapshot; compare against live labels)_
## Operator Attention: Merge-Risk-Hold Pileup

Judge-approved PRs under a hold (`loom:blocked` or `loom:operator`) — a human merge decision, or the prerequisite shown, is missing.

_None._

## Very Important

`loom:very-important` (one counts per workspace); every stage takes these first.

- **#2**: Draft and ratify the target spec *(held)*

## Important

`loom:important`; taken before unlabelled work.

- **#44**: Install the two-key ratification path and ratify spec/target-spec.md *(held)*
- **#127**: T1 item 2 follow-up (layout, analog): route the placed analog cells so they can be LVS-checked
- **#249**: design: R3 collector overshoot at the +10% supply (TX predriver/mux, RX latch/clk-buffer nodes over 1.32 V) *(held)*
- **#266**: rx: bring latch and clk-buffer collector nodes under R3's 1.32 V at +10% supply (operator ruling on #249)
- **#338**: TX mux exceeds the R3 collector ceiling at 0.300 Vpp clock drive *(held)*

## Ready

Human-approved issues (`loom:issue`) ready for implementation — excluding held (`loom:blocked`/`loom:operator`/`loom:frozen`), `loom:building`, and issues with an open linked PR (native admission `OPEN_PR`; listed under Issues with Open PRs).

_None._

## Issues with Open PRs (Not Dispatchable)

`loom:issue` issues an open linked PR already holds — native admission would refuse them (`OPEN_PR`); listed with the PR and its stage, not counted above.

_None._

## In Progress

Issues currently being built (`loom:building`).

- **#127**: T1 item 2 follow-up (layout, analog): route the placed analog cells so they can be LVS-checked
- **#240**: spec: evidence gate G1 (R9): committed source and RX run for the rppd tolerance window
- **#253**: spec: decide where the RX CML-to-CMOS boundary sits; the deserializer behind the four converters is not implemented and its first stage would be CMOS at 2.5 GHz
- **#266**: rx: bring latch and clk-buffer collector nodes under R3's 1.32 V at +10% supply (operator ruling on #249)
- **#286**: Characterize the TX pad swing shortfall against R4 at 1.08 V
- **#308**: Committed tx_mosck_*.sp decks are stale against design/tx/netlists/predriver.spice (DR-015 evidence predates bad094e)
- **#363**: layout/analog: routed CMOS cells still fail the foundry main table (LU.b tie distance, 3.1 offgrid)
- **#368**: layout/pads: bind the drawn-metal probe set to the netlist, like assert_plan_is_netlist does
- **#369**: layout/pads: 24 cont.ongrid.1 violations appear under a post-0.9.0 klt deck (pre-existing, blocks a pin bump)

## PRs Awaiting Review

PRs waiting on Judge (`loom:review-requested`).

- **#372**: fix(rx): restore latch-driven CMOS levels at 28 of 45 simulated corners *(held)*
- **#373**: test(layout): bind the pad probe set to the netlist nets

## Approved (Awaiting Merge)

PRs that passed review (`loom:pr`); unmarked PRs are queued for Champion auto-merge, PRs marked `*(held …)*` are not (the hold decides).

- **#268**: feat(rx): return latch and clk-buffer loads through series R below the rail — closes #266

## Proposed

Issues carrying `loom:curated`.

- **#2**: Draft and ratify the target spec *(curated)* *(held)*
- **#44**: Install the two-key ratification path and ratify spec/target-spec.md *(curated)* *(held)*
- **#127**: T1 item 2 follow-up (layout, analog): route the placed analog cells so they can be LVS-checked *(curated)*
- **#180**: Remove scripts/klt-pin.env: derive the klt version from layout/toolchain.json in check-ci.sh *(curated)* *(held)*
- **#194**: Consider bumping the klayout-tools pin 0.9.0 → 0.9.2 for the gen-compose fail-loudly via-crowding rejection *(curated)* *(held)*
- **#220**: Root-cause the double record reservation seen on the 2-core CI runner (PR #216 hardened it without reproducing it) *(curated)* *(held)*
- **#240**: spec: evidence gate G1 (R9): committed source and RX run for the rppd tolerance window *(curated)*
- **#243**: spec: evidence gate G4 (R9): SDD11 S-parameter record of termination plus extracted pad to 5 GHz *(curated)* *(held)*
- **#251**: rx: lvl_cml2cmos gives no valid CMOS level inside the first-look window at 43 of 45 corners (schematic, latch-driven) *(curated)* *(held)*
- **#253**: spec: decide where the RX CML-to-CMOS boundary sits; the deserializer behind the four converters is not implemented and its first stage would be CMOS at 2.5 GHz *(curated)*
- **#266**: rx: bring latch and clk-buffer collector nodes under R3's 1.32 V at +10% supply (operator ruling on #249) *(curated)*
- **#286**: Characterize the TX pad swing shortfall against R4 at 1.08 V *(curated)*
- **#308**: Committed tx_mosck_*.sp decks are stale against design/tx/netlists/predriver.spice (DR-015 evidence predates bad094e) *(curated)*
- **#336**: TX mux does not switch at the 0.4 Vpp clock-swing bound at slow/1.08 V/−40 °C (DR-015) *(curated)* *(held)*
- **#338**: TX mux exceeds the R3 collector ceiling at 0.300 Vpp clock drive *(curated)* *(held)*
- **#363**: layout/analog: routed CMOS cells still fail the foundry main table (LU.b tie distance, 3.1 offgrid) *(curated)*
- **#368**: layout/pads: bind the drawn-metal probe set to the netlist, like assert_plan_is_netlist does *(curated)*
- **#369**: layout/pads: 24 cont.ongrid.1 violations appear under a post-0.9.0 klt deck (pre-existing, blocks a pin bump) *(curated)*

## Proposed (Architect / Hermit)

- **#180**: Remove scripts/klt-pin.env: derive the klt version from layout/toolchain.json in check-ci.sh *(hermit)* *(held)*

## Epics

_None._

## Backlog Balance

| Bucket | Count |
|------|-------|
| Operator merge-risk holds | 0 |
| Very important | 1 |
| Important | 5 |
| Ready (`loom:issue`, net of holds/building/open-linked-PRs) | 0 |
| In Progress (`loom:building`) | 9 |
| Held, no other bucket | 13 |
| PRs awaiting review | 2 |
| Approved PRs awaiting merge | 1 |
| Curated | 18 |
| Architect / Hermit proposals | 1 |
| Active epics | 0 |
<!-- guide:plan-body:end -->
