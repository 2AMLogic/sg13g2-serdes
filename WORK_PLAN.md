# Work Plan

This snapshot summarizes the GitHub backlog. The [roadmap](ROADMAP.md) describes the project's milestones.

<!-- guide:plan-body:start -->
_Generated: 2026-12-26T21:11:12Z (snapshot; compare against live labels)_
## Operator Attention: Merge-Risk-Hold Pileup

Judge-approved PRs under a hold (`loom:blocked` or `loom:operator`) — a human merge decision, or the prerequisite shown, is missing.

- **#315**: fix(ci): derive sim/tx decks in the fresh axis; re-run ckswing sweep *(held: champion merge-risk hold)*

## Very Important

`loom:very-important` (one counts per workspace); every stage takes these first.

- **#2**: Draft and ratify the target spec *(held)*
- **#44**: Install the two-key ratification path and ratify spec/target-spec.md *(held)*

## Important

`loom:important`; taken before unlabelled work.

- **#249**: tx: fix remaining TX mux R3 collector overshoot at +10% supply
- **#286**: Characterize the TX pad swing shortfall against R4 at 1.08 V
- **#336**: TX mux does not switch at the 0.4 Vpp clock-swing bound at slow/1.08 V/−40 °C (DR-015) *(held)*
- **#338**: TX mux exceeds the R3 collector ceiling at 0.300 Vpp clock drive *(held)*
- **#429**: rx: the latch collector misses R3 at hbt_bcs/1.320 V/125 C on the drawn PDK resistors (3 of 100 samples, mean+3sigma 1.32128 V) *(held)*
- **#475**: rx: the CTLE does not equalize CH-A: code 7 below 10 dB at 14 of 27 corners and no code lowers residual ISI (R10, F4 records)

## Ready

Human-approved issues (`loom:issue`) ready for implementation — excluding held (`loom:blocked`/`loom:operator`/`loom:frozen`), `loom:building`, and issues with an open linked PR (native admission `OPEN_PR`; listed under Issues with Open PRs).

_None._

## Issues with Open PRs (Not Dispatchable)

`loom:issue` issues an open linked PR already holds — native admission would refuse them (`OPEN_PR`); listed with the PR and its stage, not counted above.

- **#286**: Characterize the TX pad swing shortfall against R4 at 1.08 V — open PR #288 (held)

## In Progress

Issues currently being built (`loom:building`).

- **#240**: spec: evidence gate G1 (R9): committed source and RX run for the rppd tolerance window
- **#249**: tx: fix remaining TX mux R3 collector overshoot at +10% supply
- **#253**: spec: decide where the RX CML-to-CMOS boundary sits; the deserializer behind the four converters is not implemented and its first stage would be CMOS at 2.5 GHz
- **#308**: Committed tx_mosck_*.sp decks are stale against design/tx/netlists/predriver.spice (DR-015 evidence predates bad094e)
- **#349**: rx: bound the 9.24 mV latch and 5.49 mV driven-CTLE R3 margins under per-resistor mismatch, and establish R3 for the rail-returned CTLE loads

## PRs Awaiting Review

PRs waiting on Judge (`loom:review-requested`).

- **#372**: fix(rx): restore latch-driven CMOS levels at 28 of 45 simulated corners *(held)*

## Approved (Awaiting Merge)

PRs that passed review (`loom:pr`); unmarked PRs are queued for Champion auto-merge, PRs marked `*(held …)*` are not (the hold decides).

- **#315**: fix(ci): derive sim/tx decks in the fresh axis; re-run ckswing sweep — closes #272, #308 *(held: champion merge-risk hold)*

## Proposed

Issues carrying `loom:curated`.

- **#2**: Draft and ratify the target spec *(curated)* *(held)*
- **#44**: Install the two-key ratification path and ratify spec/target-spec.md *(curated)* *(held)*
- **#240**: spec: evidence gate G1 (R9): committed source and RX run for the rppd tolerance window *(curated)*
- **#249**: tx: fix remaining TX mux R3 collector overshoot at +10% supply *(curated)*
- **#251**: rx: lvl_cml2cmos gives no valid CMOS level inside the first-look window at 43 of 45 corners (schematic, latch-driven) *(curated)*
- **#253**: spec: decide where the RX CML-to-CMOS boundary sits; the deserializer behind the four converters is not implemented and its first stage would be CMOS at 2.5 GHz *(curated)*
- **#286**: Characterize the TX pad swing shortfall against R4 at 1.08 V *(curated)*
- **#308**: Committed tx_mosck_*.sp decks are stale against design/tx/netlists/predriver.spice (DR-015 evidence predates bad094e) *(curated)*
- **#336**: TX mux does not switch at the 0.4 Vpp clock-swing bound at slow/1.08 V/−40 °C (DR-015) *(curated)* *(held)*
- **#338**: TX mux exceeds the R3 collector ceiling at 0.300 Vpp clock drive *(curated)* *(held)*
- **#349**: rx: bound the 9.24 mV latch and 5.49 mV driven-CTLE R3 margins under per-resistor mismatch, and establish R3 for the rail-returned CTLE loads *(curated)*
- **#475**: rx: the CTLE does not equalize CH-A: code 7 below 10 dB at 14 of 27 corners and no code lowers residual ISI (R10, F4 records) *(curated)*

## Proposed (Architect / Hermit)

- **#469**: Remove the unused record overrides from the CI freshness gate *(hermit)* *(held)*
- **#470**: Remove the unused Vce opt-out from the RX stress-card generator *(hermit)* *(held)*
- **#477**: Remove the statistical-eye import from the standalone CDR model *(hermit)* *(held)*

## Epics

_None._

## Backlog Balance

| Bucket | Count |
|------|-------|
| Operator merge-risk holds | 1 |
| Very important | 2 |
| Important | 6 |
| Ready (`loom:issue`, net of holds/building/open-linked-PRs) | 0 |
| In Progress (`loom:building`) | 5 |
| Held, no other bucket | 8 |
| PRs awaiting review | 1 |
| Approved PRs awaiting merge | 1 |
| Curated | 12 |
| Architect / Hermit proposals | 3 |
| Active epics | 0 |
<!-- guide:plan-body:end -->
