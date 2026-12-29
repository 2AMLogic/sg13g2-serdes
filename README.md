# sg13g2-serdes

A single-lane 10 Gb/s-class serializer/deserializer on
[IHP SG13G2](https://github.com/IHP-GmbH/IHP-Open-PDK), a 130 nm SiGe BiCMOS
open PDK — CMOS for the parallel and control logic, SiGe HBT current-mode
logic for the high-speed edge — designed by AI agents driving
[klayout-tools](https://github.com/2AMLogic/klayout-tools), xschem + ngspice
on the analog side and Yosys/OpenROAD on the digital side.

**Status: design in progress against a PROPOSED specification.** The target
spec is not ratified (issue #2), so nothing in [`spec/`](spec/README.md) binds
design work yet. The analog partition has TX and RX CML schematics in
[`design/`](design/) with simulated PVT corner records under [`sim/`](sim/README.md).
The [analog top](layout/analog/top/records/2026-11-12-0193777/record.md)
(`serdes_analog_top`) places the TX and RX core and pad cells and is DRC-clean
under the curated `sg13g2` deck, with inter-cell routing still outstanding.
Separately, the per-cell records route five cells end to end: the TX level
converter, `ffe_en` and the HBT cells `bias` and `predriver`
([TX](layout/analog/tx/records/2026-12-08-be27689/record.md); the HBT pair is
DRC-clean and checked against its netlist by the generator's plan gates, with
no LVS verdict at the pinned tool) and the RX level
converter ([RX](layout/analog/rx/records/2026-11-23-9f3e17c/record.md)). The
other two TX CML core cells are placement and pins only, and the
three HBT RX core cells have only partial intra-cell routing, none with a
cell-level DRC or LVS claim. Each
[TX pad net](layout/analog/pads/records/2026-11-12-fc8a7fa/record.md)
connects its seam resistor, ESD diodes and bondpad. The digital partition has
CMOS RTL in [`rtl/`](rtl/), cocotb benches, and an append-only synthesis and
routing record under `layout/digital/`. The analog and digital partitions are
not assembled into a single top-level block, and nothing has been fabricated
or measured. The T1 evidence position
of record is
[`manifests/sg13g2-serdes.signoff.json`](manifests/sg13g2-serdes.signoff.json)
(`t1_met_count` of `t1_item_count`) — read the counts from that file rather
than from this page, which drifts.

**Built agent-native.** Every specification, decision record, testbench, and
line of documentation here is produced by AI agents working from a written
spec and an append-only evidence trail — not human-authored work that agents
merely assisted with. Verification is the product: every claim traces to a
recorded result under PVT corners. Where the agents hit friction with the
open-source tooling — most often
[klayout-tools](https://github.com/2AMLogic/klayout-tools) — that friction is
filed as a public issue against the tool itself, so the fix benefits everyone
using SG13G2, not just this repo.

## Why this block, on this node

A multi-gigabit SerDes is one of the most common blocks in a modern chip
and, to our knowledge, one with no open-source design that has published
measured silicon results on any open PDK. It is also a hard one to do in
130 nm CMOS: at 10 Gb/s a half-rate architecture needs 5 GHz clocks and
latches that resolve in a fraction of a 100 ps unit interval.

SG13G2 changes that arithmetic. Its SiGe HBTs are high-speed devices
alongside ordinary CMOS, so the last serializer stage, the line driver, the
receiver's front end and the decision latches can be bipolar current-mode
logic while everything slower stays CMOS. The block is a test of the PDK's
distinguishing devices in a role that CMOS at this node struggles to fill.

## Scope

- **In scope**: TX serializer and CML line driver with feed-forward
  equalization; RX termination, continuous-time linear equalizer, sampling
  latches, clock-and-data recovery and deserializer; on-chip PRBS generator
  and checker; loopback modes; the high-speed pad cells and their ESD.
- **From siblings**: the reference/high-speed clock synthesis. This repo has
  no `consumes:` edge yet; it specifies the clock it needs (frequency,
  phases, jitter budget) and the spec issue names the sibling candidates.
  Do not design a PLL or VCO here.
- **Not in scope**: line coding (8b/10b, 64b/66b) and any protocol layer —
  the block moves raw bits and proves them with PRBS.

## Target specification (PROPOSED — operator to ratify, see issue #2)

The target specification is in [`spec/`](spec/README.md): the
[parameter table](spec/target-spec.md) (10 Gb/s target, 5 Gb/s fallback,
12.5 Gb/s stretch, each with verification and PVT corners), the
[clock requirement](spec/clock-requirement.md), the
[channel model](spec/channel/README.md) and the
[decision records](spec/decisions/). It is a proposal until the operator
ratifies it by merge.

Every error-rate figure in this repo is simulated or extrapolated until
silicon exists, and says so.

Maturity ladder: spec ratified → TX and RX building blocks simulated across
PVT → link simulated end to end over the channel model → pads DRC-clean →
assembled and LVS-clean → post-layout re-verification → shuttle seat →
measured silicon. **Current position: pre-spec** — the first rung is the
operator's ratification and it has not happened, so every later rung is
reached only provisionally, against PROPOSED rows that can still change: the
TX and RX blocks have PVT corner records, the behavioural link benches run
over the declared channel model, the digital partition is synthesized and
routed, and the pad cells and the placed analog top are DRC-clean under the
curated `sg13g2` deck — the `pads DRC-clean` rung, and no further: the
`assembled and LVS-clean` rung is not reached. Which T1 items that actually
satisfies is in the signoff record cited above, not here.

## Repo layout

```
spec/          target spec (PROPOSED, issue #2) + decision records
rtl/           PRBS, serializer/deserializer control, CDR logic; cocotb benches in tests/
verification/  T1 item 9 testbench inventory and T1 item 8 evidence map (generated; see verification/README.md)
design/        analog schematics (CML stages, driver, CTLE, latches)
sim/           testbenches + PVT corner results (ngspice), link-level eye studies
layout/        GDS + DRC/LVS reports, including the pad cells
manifests/     T1 evidence envelopes + the klt signoff record of verdict
ratification/  the two non-author review-key rubrics for spec ratification
measurements/  silicon characterization (empty until tape-out)
```

## Bring-up (reproduce the toolchain)

```
scripts/setup-env.sh        # fetch + sha256-verify the PDK, build the OSDI models,
                            # fetch the pinned sim harness, install the pinned klt into .venv
source scripts/env.sh       # PDK_ROOT / PDK / PATH for this shell
sim/smoke/run_smoke.sh      # smoke grid through `klt sim`; writes sim/smoke/records/<id>/
scripts/setup-env.sh --check   # re-verify everything, no network
```

Everything lands in repo-local, gitignored paths (`.cache/`, `.venv/`,
`sim/harness/`); nothing is installed on the host. Any checksum mismatch aborts
with exit 4. Pins: `sim/pdk.json` (PDK v0.3.0), `sim/tools/build-osdi.sh`
(OpenVAF-Reloaded), `layout/toolchain.json` (`klt` commit), `reuse.lock.json`
(sim harness from `2AMLogic/sg13g2-stdcells`). Requires `ngspice`, `python3`,
`curl`, `uv`, `jq` on `PATH`.

OpenVAF-Reloaded emits OSDI v0.4, which needs ngspice >= 44; a host with an
older ngspice builds the models but cannot load them, and the multi-corner
smoke grid is run on the `klt sim` batch fleet instead (see
`sim/smoke/records/` for what has actually run).

## Reproduce

Each recorded result appends the exact command that reproduces it here.

The T1 item 8 evidence map, [`verification/evidence-map.md`](verification/evidence-map.md), maps the
committed TX and RX simulation records to the PROPOSED spec rows. It regenerates from a clean
checkout with `python3 -I verification/gen_evidence_map.py`; CI fails when it drifts from its pinned
reports ([what it covers](verification/README.md)).

Run `npm run check:ci` for JSON validity, README links and signoff drift.
`scripts/check-ci.sh` reads the attestation and grading pins from `layout/toolchain.json`.

Testbenches (T1 item 9, against the PROPOSED draft rows): `scripts/run-bench.sh --list`, then
`scripts/run-bench.sh <id>`. Analog checks validate the `klt sim` request and expand the corner set.
Digital checks run the cocotb bench. For RX and TX MOS checks, run `scripts/setup-env.sh` to install
the PDK and build the OSDI models, then `source scripts/env.sh`. Use the same environment for a full
analog grid with `scripts/run-bench.sh <id> --run`. Table and gaps: `sim/README.md`. Outputs are simulated, never measured.

## License

Apache License 2.0 — see [LICENSE](LICENSE).
