# Work Plan

This snapshot summarizes the GitHub backlog. The [roadmap](ROADMAP.md) describes the project's milestones.

<!-- guide:plan-body:start -->
_Generated: 2027-01-01T12:55:14Z (snapshot; compare against live labels)_
## Operator Attention: Merge-Risk-Hold Pileup

Judge-approved PRs under a hold (`loom:blocked` or `loom:operator`) — a human merge decision, or the prerequisite shown, is missing.

_None._

## Very Important

`loom:very-important` (one counts per workspace); every stage takes these first.

- **#2**: Draft and ratify the target spec *(held)*
- **#44**: Install the two-key ratification path and ratify spec/target-spec.md *(held)*

## Important

`loom:important`; taken before unlabelled work.

- **#238**: spec: close the four evidence gates (G1-G4) that hold R2, R3 and R9 at target-only *(held)*
- **#249**: tx: fix remaining TX mux R3 collector overshoot at +10% supply
- **#302**: sim/rx: rppd termination bench draws l = 0.5015 um, off the PDK 5 nm drawing grid *(held)*
- **#349**: rx: bound the 9.24 mV latch and 5.49 mV driven-CTLE R3 margins under per-resistor mismatch, and establish R3 for the rail-returned CTLE loads
- **#429**: rx: the latch collector misses R3 at hbt_bcs/1.320 V/125 C on the drawn PDK resistors (3 of 100 samples, mean+3sigma 1.32128 V) *(held)*
- **#504**: Assign a host-native Builder for the five RX termination fleet requests in #302 *(held)*
- **#523**: Cut a tagged release with layout renders and signoff files (Bronze requirement) *(held)*
- **#525**: Accept a store-held layout where records and checks read a layout over 5 MB from the checkout *(held)*

## Ready

Human-approved issues (`loom:issue`) ready for implementation — excluding held (`loom:blocked`/`loom:operator`/`loom:frozen`), `loom:building`, and issues with an open linked PR (native admission `OPEN_PR`; listed under Issues with Open PRs).

_None._

## Issues with Open PRs (Not Dispatchable)

`loom:issue` issues an open linked PR already holds — native admission would refuse them (`OPEN_PR`); listed with the PR and its stage, not counted above.

- **#251**: rx: lvl_cml2cmos gives no valid CMOS level inside the first-look window at 43 of 45 corners (schematic, latch-driven) — open PR #372 (held)
- **#349**: rx: bound the 9.24 mV latch and 5.49 mV driven-CTLE R3 margins under per-resistor mismatch, and establish R3 for the rail-returned CTLE loads — open PR #424 (held)

## In Progress

Issues currently being built (`loom:building`).

- **#249**: tx: fix remaining TX mux R3 collector overshoot at +10% supply
- **#253**: spec: decide where the RX CML-to-CMOS boundary sits; the deserializer behind the four converters is not implemented and its first stage would be CMOS at 2.5 GHz

## PRs Awaiting Review

PRs waiting on Judge (`loom:review-requested`).

- **#372**: fix(rx): restore latch-driven CMOS levels at 28 of 45 simulated corners *(held)*

## Approved (Awaiting Merge)

PRs that passed review (`loom:pr`); unmarked PRs are queued for Champion auto-merge, PRs marked `*(held …)*` are not (the hold decides), and PRs marked `*(draft: not queued)*` are drafts the Champion queue skips.

_None._

## Proposed

Issues carrying `loom:curated`.

- **#2**: Draft and ratify the target spec *(curated)* *(held)*
- **#44**: Install the two-key ratification path and ratify spec/target-spec.md *(curated)* *(held)*
- **#238**: spec: close the four evidence gates (G1-G4) that hold R2, R3 and R9 at target-only *(curated)* *(held)*
- **#249**: tx: fix remaining TX mux R3 collector overshoot at +10% supply *(curated)*
- **#251**: rx: lvl_cml2cmos gives no valid CMOS level inside the first-look window at 43 of 45 corners (schematic, latch-driven) *(curated)*
- **#253**: spec: decide where the RX CML-to-CMOS boundary sits; the deserializer behind the four converters is not implemented and its first stage would be CMOS at 2.5 GHz *(curated)*
- **#302**: sim/rx: rppd termination bench draws l = 0.5015 um, off the PDK 5 nm drawing grid *(curated)* *(held)*
- **#349**: rx: bound the 9.24 mV latch and 5.49 mV driven-CTLE R3 margins under per-resistor mismatch, and establish R3 for the rail-returned CTLE loads *(curated)*
- **#504**: Assign a host-native Builder for the five RX termination fleet requests in #302 *(curated)* *(held)*

## Proposed (Architect / Hermit)

- **#503**: Remove the CTLE report dependency from the R11 and R13 CDR benches *(hermit)* *(held)*
- **#518**: Remove the unreachable shelf-packing fallback from the TX layout generator *(hermit)*
- **#519**: Remove obsolete sheet-resistance overrides from the RX p.11 generator *(hermit)*
- **#526**: Remove the intermediate measurement tables from the TX HBT sizing generator *(hermit)*
- **#527**: Read the four F4 baseline gains without rebuilding the CTLE frequency responses *(hermit)*

## Epics

_None._

## Backlog Balance

| Bucket | Count |
|------|-------|
| Operator merge-risk holds | 0 |
| Very important | 2 |
| Important | 8 |
| Ready (`loom:issue`, net of holds/building/open-linked-PRs) | 0 |
| In Progress (`loom:building`) | 2 |
| Held, no other bucket | 3 |
| PRs awaiting review | 1 |
| Approved PRs awaiting merge | 0 |
| Curated | 9 |
| Architect / Hermit proposals | 5 |
| Active epics | 0 |
<!-- guide:plan-body:end -->
