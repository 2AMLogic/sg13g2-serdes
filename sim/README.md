# sim

Simulation toolchain, pins and evidence. See the repo README "Bring-up" for the
reproduce steps.

| Path | What |
|---|---|
| `pdk.json` | PDK pin (IHP-Open-PDK v0.3.0, tarball sha256) |
| `toolchain.json` | simulator floors |
| `tools/build-osdi.sh` | compiles the PDK's Verilog-A sources (PSP103, r3_cmc, mosvar) with a checksum-pinned OpenVAF-Reloaded; exit 5 = built, but the host ngspice cannot load OSDI v0.4 |
| `tools/record-dir.sh` | the record storage contract shared by the rx/tx/smoke runners. `reserve_sim_record_dir` builds the `<ts>-<sha>` record id and delegates the exclusive creation to the single `reserve_record_dir` primitive in `scripts/klt-lib.sh` (reads the `mkdir(2)` result via python `os.mkdir`, immune to the uutils `mkdir` false-success of #220), so a same-second relaunch, a retry, or a double reservation refuses instead of overwriting saved evidence (issues #202, #220, #244). `run_sim_request` files one request's run in that directory (#468): it submits from the request directory, saves the report as `<stem>.report.json` and the stderr as `<stem>.stderr.txt`, appends `<stem> exit=<status>` to `exit-codes.txt` (the names `tools/record_common.py` reads) and returns the simulator's own status for the runner to judge; tx counts exit 3 as completed evidence, rx and smoke as a failed run; `tools/test-record-dir.sh` proves both halves with a fixed clock and a mock klt |
| `tools/record-dir-race-investigation.md` | issue #220 findings (append-only record, dated errata at the end): the hosted-runner double reservations came from the uutils coreutils 0.10.0 `mkdir` EEXIST rescue, which the python `os.mkdir` primitive `tools/record-dir.sh` delegates to is immune to (#244); the one-shot probe behind its measurements is removed, retrievable at `42fd372`, the revision that produced the full evidence set (the first-reproduction rows were taken at `de832e9`) |
| `smoke/` | toolchain smoke grid: HBT Gummel at every HBT corner section, MOS inverter DC at `tt/ff/ss/fs/sf`, and a mixed MOS+HBT transient. Placeholder devices, not design values |
| `smoke/records/<id>/` | append-only run records (reports, `record.md`); never edited after the fact |
| `rx/` | RX sizing benches (CTLE AC per setting, latch regeneration at 5 GHz, HBT node stress, termination first look). `rx/tools/gen_requests.py` writes the bench bodies and `klt sim` requests; `rx/run_sizing.sh` submits the 27-point HBT PVT grid to the batch fleet and writes `rx/records/<id>/` (append-only); `rx/run_sizing.sh mos` submits the 45-corner MOS set (`lvl_cml2cmos`, latch-driven, issue #241) into `rx/records/<id>-mos/`; `rx/run_sizing.sh r9` submits the 81-corner R9 return loss grid (`r9_sdd11`, issue #243) into `rx/records/<id>-r9-sdd11/`; `rx/run_sizing.sh offset` submits the latch input-offset population with its controls (issue #457) into `rx/records/<id>-latch-offset/`. The R9 resistor runs use `rx/run_rppd_corners.sh` and write `rx/records/<id>-rppd-corners/` (#240). Sizing evidence, not spec results |
| `tx/` | TX sizing decks, requests and append-only records (issue #21); see `tx/README.md` |
| `bench/` | testbench registry for T1 item 9: `benches.json` (one entry per bench: spec rows, requests, corner set, declared measurements) and `gen_inventory.py`, which derives `verification/testbench-inventory.json` from it. Also the DR-002 behavioural benches (`link_bench.py`, `linkcore.py`, `cdrmodel.py`, smoke test `test_link_bench.py`, and `link_sensitivity.py`, the one-factor-at-a-time CDR dither attribution of DR-009, `ctle_fit_error.py`, the three-point CTLE fit against the dense AC response of issue #485). The F4 benches of issue #460: `gen_f4.py` (the loaded TX FFE single-bit response decks `f4_ffe_pulse_*`, the dense CTLE AC request `f4_ctle_ac_dense` on a verbatim copy of `rx/ctle_ac.sp`), `run_f4.sh` (one `--batch-set` to the fleet, append-only `records/<id>-f4-ffe-ctle/`) and `make_record_f4.py` (the R5 / R10 grade and the combined TX FFE -> CH-A -> CTLE response, `grade.json` + `record.md`; each section is graded over the corners its own reports hold, renderer test `test_make_record_f4.py`). The extracted-cell comparison of issue #484: `extract_ctle.py` (IHP foundry `--net_only` extraction of the routed `ctle` leaf -> ngspice adapter, the dense bench with its include swapped and the request with the resistor sections; test `test_extract_ctle.py`) and `compare_f4_extracted.py` (R10 on both responses, per-code gain and phase differences, the materiality verdict and the CH-A recomposition as `comparison.json` + `record.md` in `rx/records/<id>-ctle-extracted/`; test `test_compare_f4_extracted.py`) |
| `harness/` | fetched by `scripts/setup-env.sh` per `reuse.lock.json` (gitignored, never committed) |

## HBT models

The SG13G2 HBT (`npn13G2`, VBIC) is built into ngspice and needs no OSDI. The PDK
provides corner sections `hbt_typ`, `hbt_bcs`, `hbt_wcs` plus `_mismatch` /
`_stat` Monte Carlo variants in `cornerHBT.lib`. MOS devices (PSP103) need the
OSDI models and `cornerMOSlv.lib` sections `mos_tt/ff/ss/fs/sf`.

## Known gaps (tool issues filed on 2AMLogic/klayout-tools)

- [#3818](https://github.com/2AMLogic/klayout-tools/issues/3818): batch jobs that stage `.osdi` inputs exit 2 with no diagnostic. Fixed in klt 0.8.0 (the pin since issue #42). Re-run by PR #76 (smoke) and by the TX MOS-cell benches in `tx/` (issue #80: executed on the fleet under klt 0.9.0, record `tx/records/20261110-221849-506b37e-mos/`, see `tx/README.md`). It is why the MOS and mixed smoke runs in the first record (klt 0.7.0) are `error`, not `pass`.
- [#3819](https://github.com/2AMLogic/klayout-tools/issues/3819): the submit-time OSDI ABI check judges the client's ngspice, not the worker's.

- PDK resistors (`rsil`, `rppd`) are `r3_cmc` OSDI models. They now load with `osdi_preload` (PR #76) and the TX MOS-cell benches in `tx/` simulate them (issue #80). The six TX HBT-bench decks still use a behavioural `rsil`, and `design/rx` uses ideal resistors and records that -- except the RX termination, which has a dedicated `rppd` resistor-corner bench (`rx/run_rppd_corners.sh`, issue #240) quoting the process-spec p.11 window via `spec/sources/rppd-tolerance-window.md`.

## PDK pin

Every record under `smoke/records/` and `rx/records/` traces to `pdk.json`; a bump to that file
is a new decision, not an edit of an earlier record.

## Pinned inputs

A record that cites a file by sha256 pins that file's bytes. **Any byte change to a pinned file, a
comment-only edit included, owes a dated `Erratum` paragraph, in the same PR, appended to every
record that cites it**, naming the file, the cited hash, the new hash at a named revision and the
correcting commit or PR. The editor finds citations using the file's pre-edit Git revision, even
after committing the edit. A claim that the circuit is unchanged needs a comparison of the deck
and all its included netlists. [DR-016](../spec/decisions/DR-016-pinned-input-edits-owe-erratum.md)
gives the lookup command and the evidence to include (issue #323).

## Testbenches (T1 item 9)

Graded against the PROPOSED draft rows (#2, not ratified) and DR-001 to DR-004; re-grade at ratification.
Use `scripts/run-bench.sh --list` to list the bench IDs. For an analog bench,
`scripts/run-bench.sh <id>` validates its requests locally, expands the corner set and checks the
declared measurements. The `rx-mos-*` and `tx-mos-*` checks also validate their `osdi_preload`
files. Run `scripts/setup-env.sh` to install the pinned IHP PDK and build its OSDI models, then
run `source scripts/env.sh` to set `PDK_ROOT` and select the pinned klt. For example,
`scripts/run-bench.sh rx-mos-lvl-cml2cmos` should report 45 corner units after setup.
With the same environment, `scripts/run-bench.sh <id> --run` submits the full analog grid
with `klt sim --backend batch --wait-for-capacity 600`. Digital benches run the cocotb test.
Every printed figure is simulated, never measured, and no bench result is recorded by
this item (recording is T1 item 5). Analog checks grade with the klt pinned in `layout/toolchain.json`:
`run-bench.sh` resolves `.venv/bin/klt` by path (installed by `scripts/setup-env.sh`), so the pin holds even
inside `klt signoff --attest 9`'s sanitized cold-start environment; with no `.venv` it falls back to PATH `klt` (#176).

| Bench id | Rows | Corner set | Deck |
|---|---|---|---|
| `tx-link` | R3 R4 R5 R7 R16 | 54-pt PVT-full (3 HBT corners x 3 V x 3 T, six requests) | `tx/tx_sizing_ffe{0,1}_*` |
| `tx-mos-ffe-en` | R5 | 5 MOS corners x 3 V x 3 T | `tx/tx_mos_ffe_en` |
| `tx-mos-mux2to1-cml` | R3 R7 R16 | same | `tx/tx_mos_mux2to1_cml` |
| `tx-mos-lvl-cml2cmos` | R16 | same | `tx/tx_mos_tx_lvl_cml2cmos` |
| `rx-ctle-ac` | R10 | 27-pt HBT PVT-full | `rx/ctle_ac` |
| `rx-ctle-op` | R3 | same | `rx/ctle_op` |
| `rx-latch-regen` | R3 R8 (latch record only) | same | `rx/latch_regen` |
| `rx-latch-offset` | R8 (sampler offset record) | 4 PVT points x 32 mismatch Monte Carlo draws, two threshold searches per draw | `rx/latch_offset` |
| `rx-latch-offset-rev` | R8 (write-order control) | 4 PVT points x 2 seed-matched draws | `rx/latch_offset_rev` |
| `rx-latch-offset-nom`, `rx-latch-offset-ka`, `rx-hbt-mismatch-indep` | R8 (controls of the offset record) | typical point x 6 / 8 / 24 draws | `rx/latch_offset_nom`, `rx/latch_offset_ka`, `rx/hbt_mismatch_indep` |
| `rx-term-pad` | R9 (|Zdiff| only) | same | `rx/pad_ac` |
| `rx-return-loss` | R9 (SDD11 to 5 GHz and 7.5 GHz from a 100 ohm differential port, and |Zdiff|; the request's one limit is the R9 target of -10 dB to 5 GHz) | 27-pt HBT PVT-full x 3 resistor rows (0.9, 1.0, 1.1) | `rx/r9_sdd11` |
| `rx-mos-lvl-cml2cmos` | R2 R16 | 5 MOS corners x 3 V x 3 T | `rx/lvl_cml2cmos` |
| `tx-return-loss` | R6 (SDD22 on the extracted pad load; driver on and off requests) | 27-pt HBT PVT-full per request | `bench/r6_tx_return_loss_{on,off}` |
| `rx-clk-quality` | R20 (duty, quadrature; RJ is a gap) | 27-pt HBT PVT-full | `bench/r20_clk_quality` |
| `link-r8-sensitivity` | R8 | 27-pt HBT PVT-full x sampler offset MC (offset from the qualified latch-offset record `rx/records/20261227-074741-9cc6ccd-latch-offset`, #457 / #485) | `bench/link_bench.py r8` |
| `link-r11-cdr-lock` | R11 | PVT-edge (corner-independent, see below) | `bench/link_bench.py r11` |
| `link-r12-jtol` | R12 | 4 PVT-edge corners for the eye | `bench/link_bench.py r12` |
| `link-r13-offset` | R13 | PVT-edge (corner-independent) | `bench/link_bench.py r13` |
| `link-r15-method` | R15 | 27-pt HBT PVT-full | `bench/link_bench.py r15` |
| `rtl-*` (8) | R22, R11 (digital), R2 | functional | `rtl/tests/test_*.py` |

The five `link-*` rows run one script, `bench/link_bench.py <row>`. The attested inventory (item 9) lists the model
source files, one cold start each, because klt refuses a path listed twice: `link_bench.py` (`link-r15-method`),
`linkcore.py` (`link-r8-sensitivity`), `cdrmodel.py` (`link-r11-cdr-lock`). `link-r12-jtol` and `link-r13-offset`
therefore have no attested cold start of their own; `scripts/run-bench.sh` still runs all five.

Each bench's `limitations` field in `bench/benches.json` states what it does not cover.
**R6** (`tx-return-loss`) loads both TX legs with the same extracted pad-metal capacitance
(70.66 fF to ground per leg, quasi-static lumped) and the PDK ESD diodes. The
[extraction record](../layout/analog/pads/records/2026-11-12-fc8a7fa/record.md)
tabulates padp and takes padn as identical (PR #145, DR-012). The PDK `bondpad` SPICE model
supplies no capacitance. R6's extracted per-leg load includes 25.41 fF from the bondpad
top metal. The model excludes bondwire, package, pad-to-pad coupling and distributed 5 GHz effects.
**R9** (`rx-term-pad`) uses the routed RX cell's metal-to-substrate capacitance,
26.284768 fF on `padp` and 26.064676 fF on `padn`, with ideal resistors and
PDK clamp diodes. It reports differential impedance magnitude at 0.1 and 5 GHz.
**R9** (`rx-return-loss`) drives the same network from a 100 ohm differential port and reports
SDD11, with the ideal resistors scaled together by a `corners.params` row. Its
[record](rx/records/20261213-064209-2404b48-r9-sdd11/record.md) grades the model against R9 (81 of 81
corners inside -10 dB to 5 GHz, worst -18.42 dB): simulated, with no bondpad, package or PDK
sheet-resistance corner in the model.
Both benches report simulations. The R6/R20 decks are generated by `python3 -I sim/bench/gen_r6_r20.py`.

**Declared gaps** (inventory `unbenched_rows`, none silently omitted): none (R18 and R19 are bench-backed by `pad-cap-extracted` and `pad-esd-iv-extracted`, #94). Not simulation rows: R1 (graded by R15),
R14 (committed model), R17, R21. The random-jitter part of R20 is a gap inside `rx-clk-quality` (see its `limitations`); R22 is graded by the `rtl-*` benches (the eye monitor lives in #23's RTL).

Regenerate the inventory after editing `bench/benches.json`: `python3 -I sim/bench/gen_inventory.py`, then
`scripts/check-ci.sh --regen` (re-attests items 9 and 10; the cold starts are `local_only`, so CI re-hashes
rather than re-running them).

### Behavioural link benches (R8, R11, R12, R13, R15; issue #93, DR-002)

Cold start, one command per row (numpy + a pinned scipy -- installed into `.venv` by `scripts/setup-env.sh`
at the `bench_install` pins in `layout/toolchain.json`, which `run-bench.sh` resolves by path so the pins hold
even inside `klt signoff --attest 9`'s sanitized cold-start environment; `linkcore.py` prefers scipy's compiled
`erfc` and falls back to `math.erfc` without it, but scipy is a pinned dependency and that fallback is a
per-element Python loop, ~5x slower -- a degraded fallback, not an equivalent option (issue #170); one local
process, no fleet, no `-j`/`-n`); add `--quick` for a short configuration. The cold start exits 0 whenever the bench ran (the verdict, e.g.
`NOT MET`, is in the output and is never relaxed); `--strict` makes a missed threshold exit 3:

    scripts/run-bench.sh link-r8-sensitivity     # python3 -I sim/bench/link_bench.py r8 (27 corners x 16 offset draws; 59 s wall with the pinned scipy, 363 s without it -- measured 2026-11-15 on a 16-vCPU Xeon 8488C shared worker at load 15-27, issue #170)
    scripts/run-bench.sh link-r11-cdr-lock       # r11
    scripts/run-bench.sh link-r12-jtol           # r12 (SJ sweep, 4 edge corners)
    scripts/run-bench.sh link-r13-offset         # r13 (+-300 ppm, 1e6 UI)
    scripts/run-bench.sh link-r15-method         # r15 (27 corners)
    python3 -I sim/bench/test_link_bench.py      # smoke + negative controls

Chain: `sim/rx/records/<newest>/ctle_ac.report.json` (per-corner CTLE gain at 0.1/2.5/5 GHz) -> piecewise CTLE
model -> `spec/channel/channel_model.py` (R14) pulse response -> statistical eye (PRBS-31 as independent symbols)
-> dual-Dirac Q-scale wall/amplitude fit to 1e-12. The time-domain CDR uses `rtl/tests/serdes_ref.CdrFilter`
(bit-exact against the RTL) with KP/KI/FMAX/FRAC/DECIM parsed from `rtl/serdes_cdr_filter.v` (the DR-011
second-order loop since #134; its 27-corner R11/R12/R13/R15 grading is recorded per CTLE fit record: on the
pre-#475 CTLE `bench/records/20261207-155232-c966a41-cdr-dr011-27corners/record.md`, on the revised CTLE
(`sim/rx/records/20261227-021607-0f02c15-ctle`) the newest `*-27corners` record under `bench/records/`,
issue #485) and the delay parsed from
DR-007; its recovered-clock error feeds the R15 eye. `--kp/--ki/--frac/--decim` are model what-ifs. Every printed figure carries its DR-002 label and the record
it is fitted to; `linkcore.ctle_fits` refuses a `ctle_ac` record measured on another CTLE netlist. The
three-point CTLE fit and its error against the dense AC response are quantified by `ctle_fit_error.py`
(§ "Three-point CTLE fit", below). The latch records give q swing and regeneration times. R8 requires 32 latch-offset draws at each
of four PVT points. On each seed-matched control pair, the rising and falling thresholds must each
reproduce within 0.2 mV when the prior-state order is reversed. The first fleet record used unequal
thermal histories and is withdrawn; see its
[latch-offset erratum](rx/records/20261226-091720-8745444-latch-offset/record.md#erratum-2026-12-26-issue-457-pr-473).
The matched-history fleet record on the revised CTLE, `rx/records/20261227-074741-9cc6ccd-latch-offset`
(issue #485), passes its reversed-order controls (0 mV threshold change over 6 + 8 seed-matched pairs) and
supplies R8's offset: pooled sigma 5.27-6.51 mV at the four PVT points, every mean interval covering zero.
R8 fitted to it reads 363.2 mVppd worst against the 50 mVppd target
([`bench/records/20261227-081925-e86a202-link-ctle0f02c15-27corners`](bench/records/20261227-081925-e86a202-link-ctle0f02c15-27corners/record.md)),
where R8 on the UNFITTED 5 mV offset reads 342.2 mVppd. On the revised CTLE that record also has R12 below
the mask at `hbt_wcs/1.080V/-40C` and the R15 eye a third narrower than on the pre-#475 circuit; the limits
are unchanged.
`sim/rx/records/20261114-050716-eb34d10` is the first latch record with no `error` corner: regeneration is measured
to two fixed \|q\| levels, and every corner returns a time to the 0.10 V floor level (1.5-17.5 ps) plus either a
time to the 0.25 V decision level or an explicit `not_reached` verdict. The six 1.080 V corners are `not_reached`
at the decision level -- a swing limit, not a speed limit; no corner in the grid misses the 100 ps first-look limit
(`sim/rx/README.md` § "Regeneration at low supply"). Sampler noise, RJ/DJ, PD decision noise and the analog
loop delay are still printed as `UNFITTED ASSUMPTION`s; they are inputs, not results. Fit validation on held-out corners
(DR-002 step 3) is not done. PVT-edge for R11/R13 is corner-independent in this model (no per-corner PI/sampler
record); the latch/CTLE fits enter R12 through the per-corner eye.

### F4 setting grade: CTLE and FFE codes, and their combined CH-A response (R5, R10; issue #460)

Three transistor-level benches and one behavioural composition, all simulated:

- `sim/bench/f4_ffe_pulse_{typ,bcs,wcs}.sp`: bias, two predrivers and `driver_ffe` with the `tx_sizing_*` pad
  load; one transient per process corner steps the enable codes 000/001/011/111 and samples the pad
  single-bit response at 32 points per UI over -1..+5 UI, plus the steady-state and transition instants.
- `sim/bench/f4_ctle_ac.sp` is `sim/rx/ctle_ac.sp` byte for byte; `f4_ctle_ac_dense.request.json` measures it at
  23 frequencies from 10 MHz to 15 GHz, all on the 10 MHz grid of the linear AC sweep. ngspice's
  `.meas ac` returns `vp()` in radians by default. Setting `options.ngspice_init` to
  `["set units=degrees"]` switches the whole session to degrees. The request records `vr` and `vi`
  for complex composition. Those values give phase as `atan2(vi, vr)` independently of that setting.
- `sim/bench/make_record_f4.py <record>` grades R10 (peaking per CTLE code) and R5 (de-emphasis per FFE code from
  the loaded driver). For the combined TX FFE -> CH-A -> CTLE single-bit response, it selects the usable pair
  with the least residual ISI. It needs numpy (`uv run --no-project --with "numpy==2.3.4" -- python -I ...`).
- `sim/bench/compose_f4.py <tx record> <ctle record> <new record>`: the same grade from a record that returned
  the TX members and one that returned the CTLE member, when no fleet attempt launched all four. The reports
  stay in their records and every input path is prefixed with its record's name (`test_compose_f4.py`).

    source scripts/env.sh && python3 -I sim/bench/gen_f4.py && sim/bench/run_f4.sh
    uv run --no-project --with "numpy==2.3.4" -- python -I sim/bench/make_record_f4.py sim/bench/records/<id>

Records under `bench/records/` (append-only): `20261225-213000-263e0c16-f4-ffe-ctle` is the fleet refusal of
2026-12-25 (no report, no grade). The graded fleet runs of 2026-12-26 (decks at `43fbdc0`) are
`20261226-105239-43fbdc0-f4-ffe-ctle`, whose dense CTLE report grades R10 at all 27 corners, and
`20261226-111622-43fbdc0-f4-ffe-ctle`, whose three loaded TX reports grade R5 at all 27 corners. No fleet
attempt launched all four members (shared-budget refusals, `batch_no_capacity`), so neither record carries
the combined response on its own. `20261226-122000-43fbdc0-f4-ffe-ctle-composed` is written by
`sim/bench/compose_f4.py` from those two records, after each passes the renderer's checks on its own: the same
R5 and R10 grades and the combined TX FFE -> CH-A -> CTLE response over the 32 setting pairs per corner. It
holds `grade.json` and `record.md` and names the source records under `sources`. Before composition,
the filenames and SHA-256 digests of the HBT, CAP and DIO libraries and their dependencies must agree
across the returning workers of all four members and with each available staged model manifest.
Every `grade.json` or `record.md` a source holds must also agree with what the renderer computes from
the collected inputs, whether one survives or both, with an appended dated Erratum allowed in
`record.md`. The check is read-only, and a source with neither output is composed from its inputs.
The composed grade pins both
batch envelopes and only the report and request snapshot used for each member. A late report's job IDs
and status come from that member's source.
The composer publishes both files together with an exclusive directory rename.
A competing writer that reserves the destination keeps it, even while the directory is empty.
If publication is interrupted before the rename, the same command can be retried.

The runner checks all eight generated F4 files before submitting to the fleet. If the batch fails, the runner
returns its exit status and retains the original reports in `members/<member>/report.json`. A member the fleet
refuses for capacity is re-submitted in up to `F4_CAPACITY_RETRIES` further passes (default 1), each with its own
600 s capacity wait, while the members that finished are kept.
The `report` and `expected_report` paths in `batch-set.json` are relative to the record directory.
A `not_launched` error with a null `report` preserves the batch's outcome at its launch deadline,
even if a report subsequently arrives at the expected path. The renderer accepts a late report only
when all its remote job IDs belong to that entry's recorded job IDs. It records the original error and
the late report's acceptance or exclusion separately. Other members remain independently gradable.

The renderer grades only `run_f4.sh` record directories: a lone report without `batch-set.json` is refused.
`run_f4.sh` submits the four requests from the record's `inputs/sim/bench/` directory on every attempt,
including capacity retries. The archive mirrors the source paths of the decks and the CTLE include under
`inputs/`. Since klt reports omit the model sections and `.meas` cards, the renderer checks the submitted
request against the generator and grades only its requested corners (which may be a subset of the grid).
Older records with only a pre-submission copy in `requests/` cannot establish which request ran.

The report's `environment.netlist_sha256` must also match the generated FFE deck for that process or
the RX CTLE deck. For CTLE reports,
`environment.netlist_closure` must also contain exactly the RX deck and its
`design/rx/netlists/ctle.spice` include, with both SHA-256 hashes matching the checkout.
Hashes that klt marks `client-at-collection` describe the collecting checkout, so they count only when
the worker or the submit receipt corroborates them. A lost shard (`null` in `environment.remote.fleet`)
is noted in the record; the returning workers' job IDs must belong to the batch entry, and the
completed corners are graded.
The renderer also checks reports against the batch envelope. Older archives with flat
`<member>.report.json` paths are supported. If both a flat copy and an original member report exist,
they must agree byte for byte before publication. If the runner stops after klt writes the batch
envelope but before path normalization, make the non-null `report` and `expected_report` paths
relative to the record directory (for example, `members/f4_ffe_pulse_typ/report.json`).
Preserve the original member files, statuses, job IDs, errors and null report entries.

The renderer publishes `grade.json` and `record.md` once per record, including the SHA-256 hashes of
the input reports and batch envelope. Per corner, `pairs` and `excluded_pairs` account for all 32 setting
pairs: each one is composed, or listed with the reason it is not (an unusable FFE code, a CTLE code
without its complex samples, a non-positive composed main cursor). When both analyses ran but no pair
was usable, the corner has `pairs: 0`, a null `best` and a reason for each pair. The coverage denominator
is the full 27-corner grid. The grade also pins the original rendered Markdown. If only one
output exists after an interrupted publication, rerun the same renderer command with the same inputs.
The surviving output must agree with the recomputed content (an appended dated Erratum in
`record.md` is allowed). The renderer creates the missing file and preserves the survivor. When
both outputs exist, rerendering is refused.

The record preserves ngspice diagnostics. After a completed analysis, R10 uses each code's
0.1 and 5 GHz gains, and composition uses its complex frequency samples. R5 uses the steady-state
and transition levels and the signed pulse cursors. The combined response also requires the full
TX waveform. Missing measurements are shown alongside the surviving results.

Both runs are the 27-point HBT-family grid, not PVT-full: no MOS device is in either deck (the TX bench drives
`vbp0..2` from ideal sources) and the CTLE resistors are ideal, so the MOS and resistor axes are absent.

### Three-point CTLE fit against the dense response (issue #485)

The link benches fit each corner's CTLE through three points (gain at 0.1 / 2.5 / 5 GHz per code,
`linkcore.ctle_gain_db`), so a revised CTLE with a sharper low-frequency turn needs the fit error
written down beside the eye figures. `python3 -I sim/bench/ctle_fit_error.py [<rx record>]` compares
that model with the dense AC report (`f4_ctle_ac_dense.report.json`, 23 frequencies) of the same record,
both bound to the committed CTLE: model minus dense |H| in dB at every dense frequency up to 5 GHz per
code and corner, and the R15 eye without CDR jitter with the dense response in the model's place (the
same -20 dB/dec roll-off above 5 GHz, so only the fit differs). It refuses a record whose two reports
disagree at the fit frequencies or were measured on another CTLE. Self-test: `test_ctle_fit_error.py`.

