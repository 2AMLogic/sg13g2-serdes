# sim/rx

Sizing benches for the RX path in `design/rx/` (issue #22). **Sizing evidence,
not spec results**: `spec/target-spec.md` is PROPOSED, the five HBT sizing benches use ideal resistors. Their pad bench uses the extracted RX metal capacitance. The dedicated R9 resistor benches
use PDK `rppd` termination legs and schematic 50 fF pad shunts. In both sets the CTLE load is a placeholder,
and the clock source is ideal.
The MOS level converter has its own set and record (issue #241, below).

| File | What |
|---|---|
| `ctle_ac.sp` | 8 copies of `ctle`, one per peaking code; AC gain at 0.1, 2.5, 5 GHz |
| `ctle_op.sp` | same circuit at its operating point: output common mode, max collector V and reverse Vbe per HBT |
| `ctle_tran.sp` | 16 copies of `ctle` (8 codes x 2 input levels): transient max Vc, Vce and reverse Vbe per HBT over a driven run (both polarities of a settled long run, each followed by 5 GHz alternation) |
| `latch_regen.sp` | clock buffer + latch at 5 GHz with a code-7 CTLE common-mode reference: regeneration time to two fixed \|q\| levels (0.25 V decision, 0.10 V floor), collector/Vbe stress |
| `pad_ac.sp` | termination + pad + CTLE: differential drive current, so \|Zdiff\| at 0.1 and 5 GHz |
| `pad_ac_rppd.sp` | Schematic 50 fF pad shunts with the two ideal 50 Ω termination legs replaced by PDK `rppd` instances (`r3_cmc` OSDI, w=2 µm as p.11 recommends), over the RES library corners ganged with the same-index HBT/CAP/DIO sections (issue #240, R9 gate G1) |
| `pad_ac_rppd_p11win.sp` | same circuit with both 2 µm channel-envelope edges crossed with −40, 27 and 125 °C at nominal supply ([derivation](../../spec/sources/rppd-tolerance-window.md)) |
| `pad_ac_rppd_mm.sp`, `pad_ac_rppd_stat.sp` | Differential-current Monte Carlo benches for local mismatch at both p.11 edges and global sheet variation on the nominal deck at 125 °C |
| `pad_ac_rppd_control.sp` | One strip open on the negative leg at hot nominal. Both campaigns use its differential grade and expect a result above 110 Ω. |
| `r9_sdd11.sp` | the same network from a 100 ohm differential port: SDD11 to 5 GHz (R9 target, the request's one limit) and 7.5 GHz, plus \|Zdiff\| at 1 MHz, 0.1 and 5 GHz; the four ideal resistors scaled together by a `corners.params` row |
| `latch_offset.sp` | the latch with its five resistors as `rsil` devices under the HBT and RES `_mismatch` sections, the clock buffer and common mode of `latch_regen.sp` at nominal devices; per Monte Carlo draw two `klt sim` threshold searches find the differential input that flips the decision from prior state 0 and from prior state 1 (issue #457). `latch_offset_ka.sp` adds a +5 mV ideal source in series with the input (known-answer control) |
| `lvl_cml2cmos.sp` | the `latch_regen` deck with one `lvl_cml2cmos` on `qp`/`qn`: output levels, delays, edges, pulse widths and the converter's own supply current (PSP103 via `osdi_preload`) |
| `*.request.json` | `klt sim` requests: the five HBT benches on HBT corners (ganged with CAP and DIO sections) x 1.08/1.2/1.32 V x -40/27/125 C; `lvl_cml2cmos` on 5 MOS corners (ganged with HBT/CAP/RES; the pairings in `sim/tools/mos_corners.py`, shared with the TX MOS benches) x the same supplies and temperatures; `r9_sdd11` on the HBT set x three resistor rows (0.9, 1.0, 1.1), 81 corners |
| `tools/make_record_offset.py` | renders the latch offset record: `record.md` and `offset-summary.json`, the sampler offset input `sim/bench/link_bench.py` reads |
| `run_sizing.sh` | `offset` submits the latch offset population and its controls into `records/<id>-latch-offset/` (issue #457); submits the five HBT requests to the batch fleet and writes `records/<id>/`. The `vce` argument adds the `-vce` suffix for the R3 per-device Vce pass (#242). The `mos` argument submits `lvl_cml2cmos` and writes `records/<id>-mos/`; `r9` submits `r9_sdd11` and writes `records/<id>-r9-sdd11/` |
| `tools/gen_requests.py` | generates the `.sp` bodies and requests; the node-stress `.meas` cards follow the exported netlists |
| `tools/make_record.py` / `tools/make_record_mos.py` / `tools/make_record_r9.py` | render `record.md` from the reports: HBT set / MOS set / R9 return loss grid |
| `run_rppd_corners.sh` | submits the RES grid (27), p.11 edges (6), deterministic control (1) and the two Monte Carlo requests (200 local-mismatch units and 100 global-process units) on the batch fleet and writes `records/<id>-rppd-corners/` (issue #240) |
| `tools/make_record_rppd.py` | renders `record.md` for the rppd-corner record family |
| `tools/make_record_rppd_window.py` | renders `record.md` for a six-case p.11 window record (issue #345) |

Requests and bodies are generated: edit `tools/gen_requests.py`, rerun it,
commit the output. From the repository root, run `source scripts/env.sh`.
Use `sim/rx/run_sizing.sh mos` for the converter or `sim/rx/run_rppd_corners.sh`
for the resistor suite. `sim/rx/run_rppd_corners.sh window` submits only the six
p.11 window cases; render that record with
`python3 -I sim/rx/tools/make_record_rppd_window.py <record directory>` after the
source note it hashes is final. To verify their size without submitting to the fleet,
run `sim/rx/tools/check_debug_units.sh`.

The resistor runner submits the requests from the new record directory. Each
request points back to its deck in `sim/rx/`. The renderer checks the entire
request, including the selected PDK sections, against the production request
and klt's job receipt. It checks the job ID, deck, CTLE and every requested
corner before reporting results. A completed sweep can have limit misses
(klt exit 3). The record lists each missed draw and impedance. To rerun,
start a new record directory. The renderer creates `record.md` exclusively.

Every HBT now carries three stress cards per bench: `*_vc_max` (collector to
ground, <= 1.32 V), `*_vce_max` (collector to emitter through a B source,
<= 1.4 V open-base BVCEO) and `*_vbe_rev_max` (<= 1.0 V). The renderer's
per-device table aggregates the 8 CTLE code copies into 36 rows (ctle 22,
clk_buf_quad 8, latch_cml 6), matching the `npn13G2` instances of the exported
netlists; first `-vce` record: `records/20261123-025159-fedf656-vce/` (issue #242,
gate G2 / row R3 of tracker #238).
Caveat: in the `-vce` record above the 22 `ctle.*` rows come from `ctle_op`,
a zero-input DC operating point (`.meas dc ... at=0`), so they are
quiescent-only; only `clk_buf_quad` and `latch_cml` (and all TX) rows are
transient maxima there. The `ctle_tran` bench (issue #256) supplies the CTLE
transient maxima, and the renderer folds its rows into the same `ctle.*` rows
whenever a record carries a `ctle_tran` report.

## Records (append-only)

**R9 at 0.505 µm, fleet (January 1, issue #302).** All five requests ran on
the batch fleet from `0e74dafc` with one loaded `r3_cmc.osdi` digest. The 27
library corners span **91.655–108.298 Ω** at 100 MHz, all inside 90–110 Ω.
The smaller margin is 1.655 Ω at hot BCS and 1.32 V. With one width
convention all six p.11 cases are inside and the hot, low-sheet edge gives
**90.544 Ω** (+0.544 Ω from the floor). Adding local mismatch at that edge,
**4 of 100 draws fall below 90 Ω**, down to 89.584 Ω. All 100 high-sheet
draws and all 100 global-sheet draws (93.379–103.846 Ω) are inside. The
seeded open-strip control read 131.04 Ω differential and both single-leg
moment checks passed. Both populations use typical sections at 125 °C and
1.2 V only. The contact spread is unknown, the implemented pad uses `rsil`
and R9 remains proposed.
[Fleet record](records/20270101-202208-0e74dafc-rppd-corners/record.md) ·
[Earlier submission that day, two of five jobs](records/20270101-175353-d17b22dc-rppd-corners/record.md)

**R9 at 0.505 µm, local (December 30, issue #302).** The on-grid strips put
all 27 library corners inside 90–110 Ω at 100 MHz (91.655–108.298 Ω). All 100
global-sheet draws passed and the seeded open-strip fault gave 131.04 Ω
differential. That run's window and mismatch decks used the mixed convention
(all six p.11 cases inside, four of 100 hot, low-sheet draws below 90 Ω, down
to 89.490 Ω). All five batch submissions stopped before launch because the
submit profile was unavailable.
[On-grid local record](records/20261230-000629-d78bbba9-rppd-local/record.md) ·
[Batch submission record](records/20261230-000833-d78bbba9-rppd-corners/record.md)

**R9 p.11 window, one width convention (December 30, issue #345).** Body and
contact terms both scale by 2.006/W. On CTLE `9fea193a…` at the earlier
0.5015 µm length, the six-case fleet run put all six inside 90–110 Ω at
100 MHz. The hot, low-sheet edge gave **90.134 Ω** (+0.134 Ω from the floor).
Only the window cases were run. `l = 0.5015 µm` is off the 5 nm drawing grid,
the contact spread is unknown, the implemented pad uses `rsil` and R9 remains
proposed.
[Window record](records/20261230-022237-75ad50ed-rppd-window/record.md)

**December 29, mixed convention (historical window figures).** At 0.5015 µm on the revised CTLE (SHA-256 `9fea193a…`), the December 29
local replay put all 27 library cases and all six p.11 cases inside 90–110 Ω.
The hot, low-sheet edge gave **90.041 Ω** at 125 °C and 1.2 V. With mismatch,
**9 of 100 low-sheet draws fell below 90 Ω**, down to 89.082 Ω. All 100
high-sheet draws and all 100 nominal global-sheet draws were inside the
window. Its window and mismatch decks scaled the contacts by `35/W`. The negative control gave 130.428 Ω differential and both single-leg
moment checks passed. The five fleet jobs were not run at that length: the
January 1 fleet run above draws 0.505 µm. [Local replay and individual misses](records/20261229-080832-1e332fba-rppd-local/record.md)

The [December 7 record](records/20261207-070856-adfe6f6-rppd-corners/record.md)
used CTLE `38acd492…`. It had 27/27 RES library corners and 5/6 p.11
cases inside 90–110 Ω. Its hot, low-sheet simulation gave **89.975 Ω**.
The two consistent width conventions gave 90.06–90.15 Ω to first order (#345).
With the current convention at 0.505 µm, contacts contribute 31.27 Ω of the
90.58 Ω first-order pair at that edge. Each +1% in RCRPPD adds 0.313 Ω. Each +1% in the magnitude of TC3NRPPD
subtracts 0.032 Ω at 125 °C. A ±10% RCRPPD change would move the pair by
±3.13 Ω. Page 11 gives only targets for both terms, so the edge uncertainty
and the governing production temperature are unbounded by these data.
The length sensitivity is ≈1.2 Ω per 10 nm. The independent-strip MATRPPD
estimate is 0.53 Ω at one sigma. MOS process variation remains unswept.
[Source and derivation](../../spec/sources/rppd-tolerance-window.md)

The December 7 statistical runs had no deterministic negative control.
Both used typical process sections at 125 °C and 1.2 V, without BCS/WCS.
The 100 global-sheet samples spanned 92.88–103.26 Ω at hot nominal. The
old mismatch table used the positive pad alone and its differential statistics
were withdrawn. The December 29 single-case checks preceded the local replay.
The batch submissions stopped during staging on a worker without the
submission profile.
[December 29 control and submission record](records/20261229-030918-3f89b4b5-rppd-mc-check/record.md)

*History, superseded.* The [December 4 R9 rerun](records/20261204-041527-b8be5f4-rppd-corners/record.md)
reported a `pass` with 90.53 Ω at 125 °C. It folded the width limit into the body term
only; its figures are superseded by the December 7 record above and its Erratum
(2026-12-07) says so.

**Erratum (2026-12-04) for the November 23 and December 3 rppd records.** Their
run statuses count completed cases. The sheet/width calculation holds
strip length fixed, and p.11 gives no length-delta limits. The PDK's
`res_typ_stat` section varies global sheet resistance (3.3 % sigma).
`res_typ_mismatch` enables local mismatch (MATRPPD 15 nm). Those runs
used deterministic sections. [PR #247](https://github.com/2AMLogic/sg13g2-serdes/pull/247).

The [R9 temperature sweep](records/20261203-201908-a2a1bd9-rppd-corners/record.md)
(superseded for the channel-edge figures by the December 7 record above)
crosses both channel edges with −40, 27 and 125 °C. At 100 MHz it reported
90.53 Ω at the hot, low-sheet edge and 108.54 Ω at the cold, high-sheet edge;
both used the body-only width fold and are not the current edge values. The 27 library cases
and the two 27 °C edges reproduce the earlier currents at both frequencies.
The local ngspice 47 run used workspace storage for anonymous temporary files.

The [R9 termination rerun](records/20261203-195028-6589ae1-rppd-corners/record.md)
reproduces the 27 library corners and two channel-envelope points with hashes
for the SPICE libraries and compiled models.

The R9 pad record compares the 50 fF shunts with the routed RX capacitances
at both frequencies over all 27 corners. [R9 comparison](records/20261211-053744-d08c0c7-r9-extracted-pad/record.md).
On the revised CTLE the same two benches are in `records/20261227-021607-0f02c15-ctle` (|Zdiff| at 5 GHz
93.906-94.742 ohm over 27 corners, 81 of 81 SDD11 cases inside -10 dB to 5 GHz); the
[before/after table](../bench/records/20261227-081925-e86a202-link-ctle0f02c15-27corners/r9-comparison.md)
against those two records is written by `tools/compare_r9.py` (issue #485).

`records/20261227-021607-0f02c15-ctle` is the newest record and the one the
behavioural link benches fit to (its `ctle_ac` is the newest by name, and `linkcore.ctle_fits`
refuses a record measured on another CTLE). It is the CTLE of PR #486 (issue #475: 300 ohm `Rt1a`,
8 um `XCca`, include sha256 `9fea193a9c02`), run with the local backend at `0f02c15`: `ctle_ac`,
`ctle_op`, `ctle_tran`, `latch_regen`, `pad_ac`, `r9_sdd11` and the dense AC report, 27 corners each.
All 27 `latch_regen` corners completed: 9 are `not_reached` at the 0.25 V level, no stress reading is
over a DR-003 limit and the highest collector is 1.31369 V (hbt_bcs/1.320V/125C); `ctle_tran` peaks at
1.26630 V Vc and 1.25025 V Vce (hbt_wcs/1.320V/-40C, 800 mVppd, code 7). The 27-corner link-bench
grading against it is [`bench/records/20261227-081925-e86a202-link-ctle0f02c15-27corners`](../bench/records/20261227-081925-e86a202-link-ctle0f02c15-27corners/record.md)
(issue #485): R8 363.2 mVppd worst (NOT MET), R12 below the mask at one corner, R15 eye +0.137 UI worst.
`records/20261227-003105-0cc209d-vce`, `records/20261227-010155-eaaf9d6-vce` and
`records/20261227-021119-d6822ac-r9` are the partial records of that review, kept as found: the first two
on the 26 um coupling MIM (members refused for fleet capacity are missing), the last the reviewed head
of PR #486 where the pad impedance fell to 53.984 ohm and 0 of 81 SDD11 cases met -10 dB.

`records/20261123-102613-14d2158` is the last record on the pre-#475 CTLE (220 ohm `Rt1a`, 10 um
`XCca`), kept because earlier records cite it by hash. It re-runs the four benches of
`records/20261114-050716-eb34d10` (identical latch verdicts: 0 `error`
corners, 12 `not_reached`, the nine 1.32 V collector findings unchanged) and
adds the CTLE transient node-stress bench of issue #256 — see "CTLE transient
node stress" below. `records/20261114-050716-eb34d10` is the previous record
and the first with no `error` corner for `latch_regen`, so every corner
carries a regeneration number or an explicit `not_reached` verdict.
`records/20261110-222737-506b37e` is the previous
complete record (6 `error` corners; see "Regeneration at low supply" below).
`records/20261027-022309-00c2ed7` is the first complete record. The three
earliest directories are failed submissions, kept as found:

- `20261027-015751-ace29de`: client `klt 0.8.1.dev` against a `0.7.0` fleet runner (`batch_runner_version_mismatch`). Use the pinned client from `layout/toolchain.json` (repo-local `.venv`).
- `20261027-020212-ace29de`: `corners.units` silently ignored by the `0.7.0` runner; one default corner ran with no models (klayout-tools#4215).
- `20261027-020651-dc25cd0`: `measurements[].expr` jobs exit 2 with no diagnostic (klayout-tools#4217); the requests use plain `.meas` cards since.

The [December collector-ceiling study](records/20261207-rx-collector-ceiling/record.md) compares both latch edges and clock pairs on the corrected benches.

The R9 return loss record grades the termination + routed pad + CTLE input against R9
(evidence gate G4, issue #243): SDD11 from a 100 ohm differential port, 27 PVT corners x three
resistor rows. [R9 return loss](records/20261213-064209-2404b48-r9-sdd11/record.md).
`pad_ac.sp` is not extended: it is a recorded bench driven by an ideal source, with no port
and so no reflection coefficient. The SDD11 bench is a new deck with the same network.
`records/20261213-063645-2404b48-r9-sdd11` is the failed submission just before it, kept as
found: every corner errored because the pinned klt 0.9.0 client met a 0.10.0 fleet runner
(`batch_runner_version_mismatch`). The run record was submitted from klt 0.10.0.

The [first latch input-offset record](records/20261226-091720-8745444-latch-offset/record.md)
is retained as submitted. Its erratum withdraws the fit because the two write histories gave an
order-dependent midpoint. The corrected population on the revised CTLE is
[`records/20261227-074741-9cc6ccd-latch-offset`](records/20261227-074741-9cc6ccd-latch-offset/record.md)
(issue #485): 32 valid dies at each of the four PVT points, both trip points, all five controls holding
(reversed-order threshold change 0 mV over 6 + 8 seed-matched pairs), pooled sigma 5.27-6.51 mV, qualified
for R8; its erratum records how the fleet run was composed. R8 fitted to it reads 363.2 mVppd worst against
the 50 mVppd target (`bench/records/20261227-081925-e86a202-link-ctle0f02c15-27corners/record.md`).

`records/20261123-025944-cd608e7-mos` is the MOS-set record (`run_sizing.sh mos`, issue #241), the first that simulates `lvl_cml2cmos`. The HBT records above say the converter is "not simulated"; that statement is superseded for that cell only.

## Latch input offset (issue #457)

The bench estimates the input-referred decision offset of `latch_cml` under mismatch. `run_sizing.sh offset` archives the submitted requests, decks and latch in the record's `inputs/` directory.
`latch_offset.sp` keeps the `latch_regen.sp` clock buffer and common mode
(a quiescent code-7 CTLE with ideal resistors) and gives the latch physical `rsil` resistors; the HBT `_mismatch`
section is global, so the two environment cells sit behind `npn13G2_nom` (`mm_ok=0`) and only the latch's six HBTs
and five resistors draw. In each Monte Carlo unit, two `klt sim` threshold searches bisect the differential input
in a ±60 mV bracket to 0.2 mV. Each probe starts a fresh transient on the same devices from
zero differential drive. The prior-state write ramps to ±0.3 V at 20 ps and tapers to zero
from 250 to 270 ps while the test voltage turns on. Both directions use the sign of q at
495 ps, at the end of hold. HBT self-heating is enabled.

For a schema 5 fit, the renderer checks each archived search's transient analysis and decision
predicate against the corresponding checked-in production measurement. A retimed run preserves
its submitted stop times in the diagnostic record and supplies no fit to R8.

Four PVT points: the typical corner and the three worst regeneration corners of
`records/20261114-050716-eb34d10` (`hbt_wcs/1.200V/-40C`, `hbt_bcs/1.080V/27C`, `hbt_wcs/1.080V/-40C`), 32 draws
each (seed 20261226, scope `point`). The controls check for a constant trip point at plain sections, a −5 mV
shift for each paired draw with a +5 mV series source, and independent currents in four `npn13G2` at one bias.
Before either search, the population uses `Vd = 0` and the known-answer control uses `Vd = −5 mV` to
cancel its series source. Both sample the latch fingerprint on that initial transient and check that
the differential voltage at the latch follows the same prior-state waveform to within 1 µV.
The first search varies `Vd`. The second varies `Vd2`, whose initial 1 V value lies outside
the bracket. Entering the bracket selects the opposite write and the second test voltage.
The reversed-order control repeats the nominal draws and the first two mismatch draws at every
PVT point with the positive write first. At the same PVT, sample index and seeds, the first-write
q signs must be opposite and each threshold (rising and falling) must reproduce within 0.2 mV.
Both thresholds enter the pooled sigma. A shortened population produces a diagnostic record
listing the missing coverage. R8 qualification requires all 32 draws at each of the four PVT points.
The PDK's only HBT variation is a per-instance area factor `agauss(1, 0.1, 1)`.
The renderer writes each record once. For the first run, the appended `withdrawal` in
`offset-summary.json` supersedes the original qualification and R8 input. R8 reports the
reason and uses the UNFITTED 5 mV offset sigma until a qualified replacement arrives.
With a qualified record, `link_bench.py r8` draws the offset of a simulated corner from N(pooled mean, pooled sigma) of both trip points, gives
every other R8 corner the simulated corner with the largest sigma, and refuses a record whose `latch_cml.spice` hash
is not the committed latch. Sampler noise stays an assumption.

## Regeneration at low supply: swing, not speed

**Sizing evidence from a simulation, never a measurement.** All figures below
are read from `records/20261114-050716-eb34d10/latch_regen.report.json`
(27-corner HBT grid, `klt sim` on the batch fleet, `errored: 0`,
`not_reached: 12`).

Regeneration is measured to **two fixed absolute levels** of |q|, both plain
`.meas` cards (neither is swing-relative -- see Constraints below):

- **0.25 V, the decision level** the DR-002 sampler fits need the latch to
  resolve to. Declared `on_unreached: "null"`, so a corner whose |q| asymptotes
  below it is graded `not_reached` -- an explicit "does not regenerate to the
  decision level" verdict -- instead of erroring the corner, which is what the
  previous record `20261110-222737-506b37e` did at 6 of 27 corners.
- **0.10 V, a floor level** every corner in the grid crosses (worst-case peak
  |q| is 0.148 V), so a regeneration *speed* is returned even where the
  decision level is not reached. This is what separates "too slow" from
  "too weak".

### Cause of each of the 6 `error` corners in the previous record

All six were the **threshold, not the latch's speed**: the measurement could
not fire because 0.25 V is an absolute level the output swing never reaches at
1.080 V. The six are exactly the six corners whose peak |q| is below 0.25 V,
with no overlap in either direction, and each of them regenerates to the 0.10 V
floor level well inside the 100 ps limit:

| corner | peak \|q\| (V) | vs 0.25 V | t_regen to 0.10 V, up / dn (ps) | cause |
|---|---|---|---|---|
| hbt_wcs/1.080V/-40C | 0.148 | below | 17.5 / 16.8 | swing |
| hbt_typ/1.080V/-40C | 0.176 | below | 10.6 / 10.2 | swing |
| hbt_wcs/1.080V/27C | 0.187 | below | 14.1 / 13.1 | swing |
| hbt_bcs/1.080V/-40C | 0.206 | below | 6.9 / 6.6 | swing |
| hbt_typ/1.080V/27C | 0.222 | below | 8.6 / 8.0 | swing |
| hbt_wcs/1.080V/125C | 0.240 | below | 14.1 / 12.6 | swing |

The latch *is* weak at the low supply corner, but that weakness shows up as
swing, not as a missed timing limit.

### Per corner that misses the 100 ps first-look limit: speed or swing

**No corner in the 27-point grid misses the 100 ps limit on speed, at either
level.** The slowest regeneration anywhere is 93.9 ps to the decision level
(hbt_wcs/1.200V/-40C) and 17.5 ps to the floor level
(hbt_wcs/1.080V/-40C); the report's own "slower than 100 ps" counts are `0` for
both levels. So:

- **Misses on speed: none.** No corner reached a level later than 100 ps.
- **Misses on swing: the 6 corners in the table above**, all at 1.080 V. They
  never reach the 0.25 V decision level at all, so no regeneration time to that
  level exists to compare against 100 ps. Their floor-level times (6.6-17.5 ps)
  show the regeneration itself is fast; the deficit is amplitude.

The nearest corner to the decision-level limit is hbt_bcs/1.080V/27C at
92.5 / 92.3 ps with a peak |q| of 0.261 V -- 7.5 ps of margin and 11 mV of
swing margin. Margin at 1.080 V is thin on both axes, which is a sizing
finding for #22, not a spec relaxation.

### The record still exits 3, and that is the honest result

`latch_regen exit=3` in `records/20261114-050716-eb34d10/exit-codes.txt`:
`errored` is 0, but the **nine 1.320 V corners exceed the DR-003 collector
limit** -- six collector nodes over 1.32 V: `latch_xl_qs1_vc_max` and
`latch_xl_qh1_vc_max` at all 9, `clk_xclk_qq2a_vc_max` at 8,
`clk_xclk_qq2b_vc_max` at 7, and `latch_xl_qs2_vc_max` / `latch_xl_qh2_vc_max`
at 1 each. That is a separate, already-recorded finding, reported under
"HBT node stress versus DR-003" in `record.md`. It is not relaxed to make the
bench exit 0, so `run_sizing.sh` exits 1. The report's aggregate status is
`fail` (never an unqualified `pass`), and `coverage` carries 12 `skipped`
entries with `reason: "not_reached"` for the unreached decision-level limits --
recorded as found, not engineered around. A corner that is only `not_reached`
and otherwise clean still grades `pass` at the corner level: each of the six
1.080 V corners does, carrying two info-severity `measurement_not_reached`
diagnostics. The unreached decision-level limits are therefore visible only in
those diagnostics and in the 12 `skipped` coverage entries, never as a
corner-level penalty -- read `coverage`, not the corner status, to see them.

## Level converter at 5 Gb/s (MOS set, issue #241)

**Sizing evidence from a simulation, never a measurement.** All figures are
read from `records/20261123-025944-cd608e7-mos/lvl_cml2cmos.report.json`
(45-corner MOS grid, `klt sim` on the batch fleet, `errored: 0`, request
`exit=3`). The bench drives the `d0` latch input at **5 Gb/s** (200 ps/bit).
Transitions occur during hold, giving the transparent latch a full sample
aperture of settled data. Its 0.29–1.14 V differential swing drives one
converter into 20 fF. At 10 Gb/s the data samplers close at the eye centres,
about 50 ps after a crossing on alternating bits, and the Alexander edge
samplers close at the crossings. The settled `d0` result is an optimistic
bound on edge-sampler swing and settling margin. The 45 paired process,
voltage and temperature points are a subset of the 135-point mixed-stage grid.

The request declares two first-look bounds, neither a spec value (DR-008 item 3
leaves the converter unspecified): the output reaches 90 % of vdd rising and
10 % of vdd falling within 100 ps of the clock edge that closes the latch's
sample phase. Against them:

- 2 of 45 corners are inside both bounds with full levels at the archived
  default timestep (historical; timestep-sensitive, numerically unverified and
  inconclusive, see spec/clock-domains.md)
  (`ff_bcs/1.320V/-40C`, `ff_bcs/1.320V/27C`); 0 of 15 at 1.080 V and 0 of 15
  at 1.200 V.
- At 14 corners the output never rises above vdd/2. Eleven are at 1.080 V,
  three at 1.200 V. At ten of these corners neither latch extremum reaches
  the ±0.25 V decision levels. At the other four both levels are present,
  including `ss_wcs/1.200V/27C` where the latch swings 0.62 V and the
  converter stops at 0.274 V.
- At 4 more corners the rising edge stops under 90 % of vdd.
- Of the 27 corners that reach 90 %, the hold edge to 90 % is 86.4 to 210.2 ps
  and 24 are over 100 ps; of the 31 that switch high and then reach 10 %, the hold edge to 10 % is
  66.7 to 185.8 ps and 18 are over 100 ps.
- Typical, `tt_typ/1.200V/27C`: 158.4 ps to 90 % rising, 114.1 ps to 10 %
  falling; the output is high for 158.7 ps and low for 241.2 ps where the input
  is 200/200.

This is a sizing finding for the cell (`design/rx/lvl_cml2cmos`, issue #22),
not a spec relaxation: no limit was changed to produce it. The stage it sits
in, and what keeps evidence gate G3 open, are in `spec/clock-domains.md`.

## CTLE transient node stress

**Sizing evidence from a simulation, never a measurement.** The `ctle_op`
stress cards are quiescent (inputs at `dc 0`), so the R3 per-device table's
CTLE rows were operating-point values — a lower bound for a differential pair,
whose off-side collector rises under signal. The `ctle_tran` bench (issue
#256, record `records/20261123-102613-14d2158`) replaces them with
`.meas tran` maxima over a driven run that exercises **both polarities** of the
settled long run (the `ctle` input network is a symmetric pair with AC-coupled
feed-forward paths, so one polarity under-stresses half of it): 2 ns settled,
1 ns of 5 GHz alternation (200 ps period, 20 ps edges), 3 ns held at the
opposite polarity (> 8 tau of the 300 ps feed-forward), 1 ns of alternation
again; all 8 peaking codes, 27-corner grid, max Vc / Vce / reverse Vbe per HBT.

The spec declares **no maximum RX input swing** (R8 gives only the minimum
sensitivity), so the bench runs two named bounds rather than an invented one:

- **50 mVppd** — R8 nominal RX input sensitivity, the stress floor.
- **800 mVppd** — the R4 stretch (maximum) TX swing taken as the pad amplitude
  at zero channel loss: the committed channel model (`spec/channel/`) has
  S11 = S22 = 0 and IL(f) -> 0 dB as f -> 0, so the largest pad amplitude it
  admits is the TX swing itself.

Result over the whole grid, both levels, all codes: **no DR-003 violation**
(limits Vc 1.32 V, Vce 1.40 V/BVCEO, reverse Vbe 1.0 V/BVEBO). Worst Vc is
1.315 V (device `q1`, code 7, hbt_wcs/1.320V/-40C) — a 5 mV margin. The `hi`
(800 mVppd) swing fully switches off one side of the pair (Ic -> 0), pulling
that off-side collector up to the +10 % rail (1.320 V); the `lo` (50 mVppd)
swing does not, and its worst Vc is 1.067 V. Worst Vce
1.309 V; reverse Vbe never leaves forward bias anywhere (worst -0.334 V). An
earlier record (`records/20261123-050201-5214c04`) drove one polarity only and is superseded
by an Erratum in that record. The 5 mV collector margin is a sizing finding for #22, not a spec relaxation.

On the revised CTLE of PR #486 the same bench is `records/20261227-021607-0f02c15-ctle/ctle_tran`
(27 of 27 corners): again no DR-003 violation, with a wider margin — worst Vc 1.26630 V and worst Vce
1.25025 V (`ctle_hi_c7_xdh7_q1`, hbt_wcs/1.320V/-40C) and worst reverse Vbe -0.394 V
(`ctle_hi_c0_xdh0_spb2`, hbt_bcs/1.080V/125C). The 1.315 V figure above describes the pre-#475 circuit.

## Constraints that shaped the benches

- `.meas` cards only (see above). Operating-point values use a two-point dummy dc sweep (`Vdmy`), differences go through `B` sources (ngspice caps `par()` at 99 calls per deck, klayout-tools#4218).
- **No swing-relative threshold.** A `.meas` card cannot reference an earlier `.meas` result: `.meas tran vpk max v(q)` followed by `.meas tran t when v(q)='0.5*vpk'` fails with `Undefined parameter [vpk]` and aborts the whole deck (verified on ngspice 47), and `measurements[].expr` is refused by the fleet runner (klayout-tools#4217). Regeneration levels are therefore fixed absolute volts, with a floor level low enough that every corner crosses it.
- The PDK resistors (`rsil`, `rppd`) are `r3_cmc` OSDI models and simulate with `osdi_preload` (klayout-tools#3818 is fixed, see `sim/README.md`). The `design/rx` sizing benches still instantiate ideal resistors, so `res_*` corners do not affect them. The [RX layout sizing rule](../../layout/analog/rx/resistor-sizing.md) assigns drawn geometries from the schematic values. The dedicated `rppd` bench exercises RES corners on the two termination legs (#240).
