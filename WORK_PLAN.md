# Work Plan

This snapshot summarizes the GitHub backlog. The [roadmap](ROADMAP.md) describes the project's milestones.

<!-- guide:plan-body:start -->
_Generated: 2026-12-30T05:12:35Z (snapshot; compare against live labels)_
## Operator Attention: Merge-Risk-Hold Pileup

Judge-approved PRs under a hold (`loom:blocked` or `loom:operator`) — a human merge decision, or the prerequisite shown, is missing.

- **#498**: docs(spec): record the adopted TX mux switching result at the 0.400 Vpp clock bound *(held: champion ratification hold)*

## Very Important

`loom:very-important` (one counts per workspace); every stage takes these first.

- **#2**: Draft and ratify the target spec *(held)*
- **#44**: Install the two-key ratification path and ratify spec/target-spec.md *(held)*

## Important

`loom:important`; taken before unlabelled work.

- **#249**: tx: fix remaining TX mux R3 collector overshoot at +10% supply
- **#336**: Document the adopted TX mux switching result at the 0.400 Vpp clock bound (DR-015)
- **#338**: TX mux exceeds the R3 collector ceiling at 0.300 Vpp clock drive *(held)*
- **#429**: rx: the latch collector misses R3 at hbt_bcs/1.320 V/125 C on the drawn PDK resistors (3 of 100 samples, mean+3sigma 1.32128 V) *(held)*

## Ready

Human-approved issues (`loom:issue`) ready for implementation — excluding held (`loom:blocked`/`loom:operator`/`loom:frozen`), `loom:building`, and issues with an open linked PR (native admission `OPEN_PR`; listed under Issues with Open PRs).

_None._

## Issues with Open PRs (Not Dispatchable)

`loom:issue` issues an open linked PR already holds — native admission would refuse them (`OPEN_PR`); listed with the PR and its stage, not counted above.

- **#251**: rx: lvl_cml2cmos gives no valid CMOS level inside the first-look window at 43 of 45 corners (schematic, latch-driven) — open PR #372 (held)

## In Progress

Issues currently being built (`loom:building`).

- **#249**: tx: fix remaining TX mux R3 collector overshoot at +10% supply
- **#253**: spec: decide where the RX CML-to-CMOS boundary sits; the deserializer behind the four converters is not implemented and its first stage would be CMOS at 2.5 GHz
- **#308**: Committed tx_mosck_*.sp decks are stale against design/tx/netlists/predriver.spice (DR-015 evidence predates bad094e)
- **#336**: Document the adopted TX mux switching result at the 0.400 Vpp clock bound (DR-015)
- **#349**: rx: bound the 9.24 mV latch and 5.49 mV driven-CTLE R3 margins under per-resistor mismatch, and establish R3 for the rail-returned CTLE loads

## PRs Awaiting Review

PRs waiting on Judge (`loom:review-requested`).

- **#315**: fix(ci): derive sim/tx decks in the fresh axis; re-run ckswing sweep *(held)*
- **#372**: fix(rx): restore latch-driven CMOS levels at 28 of 45 simulated corners *(held)*

## Approved (Awaiting Merge)

PRs that passed review (`loom:pr`); unmarked PRs are queued for Champion auto-merge, PRs marked `*(held …)*` are not (the hold decides), and PRs marked `*(draft: not queued)*` are drafts the Champion queue skips.

- **#498**: docs(spec): record the adopted TX mux switching result at the 0.400 Vpp clock bound — closes #336 *(held: champion ratification hold)*

## Proposed

Issues carrying `loom:curated`.

- **#2**: Draft and ratify the target spec *(curated)* *(held)*
- **#44**: Install the two-key ratification path and ratify spec/target-spec.md *(curated)* *(held)*
- **#238**: spec: close the four evidence gates (G1-G4) that hold R2, R3 and R9 at target-only *(curated)* *(held)*
- **#249**: tx: fix remaining TX mux R3 collector overshoot at +10% supply *(curated)*
- **#251**: rx: lvl_cml2cmos gives no valid CMOS level inside the first-look window at 43 of 45 corners (schematic, latch-driven) *(curated)*
- **#253**: spec: decide where the RX CML-to-CMOS boundary sits; the deserializer behind the four converters is not implemented and its first stage would be CMOS at 2.5 GHz *(curated)*
- **#302**: sim/rx: rppd termination bench draws l = 0.5015 um, off the PDK 5 nm drawing grid *(curated)* *(held)*
- **#308**: Committed tx_mosck_*.sp decks are stale against design/tx/netlists/predriver.spice (DR-015 evidence predates bad094e) *(curated)*
- **#336**: Document the adopted TX mux switching result at the 0.400 Vpp clock bound (DR-015) *(curated)*
- **#338**: TX mux exceeds the R3 collector ceiling at 0.300 Vpp clock drive *(curated)* *(held)*
- **#349**: rx: bound the 9.24 mV latch and 5.49 mV driven-CTLE R3 margins under per-resistor mismatch, and establish R3 for the rail-returned CTLE loads *(curated)*
- **#504**: Assign a host-native Builder for the five RX termination fleet requests in #302 *(curated)* *(held)*

## Proposed (Architect / Hermit)

- **#469**: Remove the unused record overrides from the CI freshness gate *(hermit)* *(held)*
- **#470**: Remove the unused Vce opt-out from the RX stress-card generator *(hermit)* *(held)*
- **#477**: Remove the statistical-eye import from the standalone CDR model *(hermit)* *(held)*
- **#499**: Share the simulation deck patterns between Git and scratch-tree checks *(hermit)*
- **#500**: Keep tx_top out of the TX schematic generator leaf table *(hermit)*
- **#503**: Remove the CTLE report dependency from the R11 and R13 CDR benches *(hermit)*
- **#505**: Remove the uncalled check_record_rppd_guard.sh wrapper *(hermit)*
- **#507**: Share HBT emitter routing across the predriver, FFE driver, and latch *(hermit)*
- **#508**: Use the shared SPICE statement reader for the analog LVS reference *(hermit)*

## Epics

_None._

## Backlog Balance

| Bucket | Count |
|------|-------|
| Operator merge-risk holds | 1 |
| Very important | 2 |
| Important | 4 |
| Ready (`loom:issue`, net of holds/building/open-linked-PRs) | 0 |
| In Progress (`loom:building`) | 5 |
| Held, no other bucket | 3 |
| PRs awaiting review | 2 |
| Approved PRs awaiting merge | 1 |
| Curated | 12 |
| Architect / Hermit proposals | 9 |
| Active epics | 0 |
<!-- guide:plan-body:end -->
