# sim/tx

PVT-edge sizing evidence for the TX high-speed path (issue #21). **Sizing evidence, not
a spec result and not a measurement.**

| Path | What |
|---|---|
| `make_tb.py` | Generates the sizing, MOS and clock-swing decks and requests from `design/tx/netlists/`. Also generates the collector-bound requests that use the archived 8 µm deck in `vcbound/`. |
| `tx_sizing_ffe{0,1}_{typ,bcs,wcs}.sp` / `.request.json` | six `klt sim` requests, each 3 supplies (1.08/1.2/1.32 V) x 3 temperatures (-40/27/125 C) = 9 corners (54 over the six); FFE off or all three post-cursor slices on; HBT, capacitor and resistor corners move together |
| `tx_mos_{mux2to1_cml,tx_lvl_cml2cmos,ffe_en}.sp` / `.request.json` | three MOS-cell `klt sim` requests (issue #80), each 5 process pairings x 3 supplies x 3 temperatures = 45 corners; PSP103 and the real `r3_cmc` resistors via `osdi_preload` |
| `run_sizing.sh [mos\|vce\|ckswing\|vcbound]` | Runs six HBT requests by default, three MOS requests with `mos`, all eight TX benches containing HBTs with `vce` (six HBT + mux2to1_cml + ffe_en), three mux clock-swing requests with `ckswing` (`tx_mosck_*`, issue #98), or five single-corner requests with `vcbound` (`vcbound/tx_mosvc_*`, issue #272, pinned to `--backend batch`). Each set runs on the batch fleet (`KLT_SIM_BACKEND=batch`) and writes to `records/<id>/` with the suffix `-mos`, `-vce`, `-ckswing` or `-mux-vc-bound` for the named modes. |
| `make_record.py` / `make_record_mos.py` / `make_record_vce.py` / `make_record_ckswing.py` / `make_record_vcbound.py` / `make_record_muxpvt.py` | render `records/<id>/record.md` for the HBT, MOS, VCE, clock-swing and collector-peak bound sets, and `record.md` plus `comparison.csv` for the 45-corner 8 µm against 6 µm mux comparison (`<id>-mux-w6-pvt`), respectively |
| `test_make_record_muxpvt.py` | renderer tests for the 45-corner mux comparison: the cycle grading, the committed record, and the missing-report, foreign-grid and foreign-deck refusals (`python3 -I sim/tx/test_make_record_muxpvt.py`) |
| `make_sweep_r4.py` / `run_r4sweep.sh <proc> [tag]` / `make_record_r4sweep.py` / `make_assessment_r4sweep.py` | R4 swing-shortfall sweep (issue #286). Tail-bias and back-termination candidates on the TX sizing bench with FFE off. The [verdict](records/20261126-r4sweep-verdict/verdict.md) links the historical and local sizing results; the dated [fleet assessment](records/20261228-r4sweep-fleet-assessment/assessment.md) covers all 189 fleet pairs. |
| `records/<id>/` | append-only run records; never edited after the fact |

Reproduce: `source scripts/env.sh && python3 -I sim/tx/make_tb.py && sim/tx/run_sizing.sh`.

For an archived R4 sweep, render a copy of its record directory with
`python3 -I sim/tx/make_record_r4sweep.py <copy> <proc> --input-rev <rev>`.
Use the revision of the submitted inputs, such as `4a2bb18` for the historical buffered
grid or `1a04151d` for the series-return grid. To recover a fleet result, use the
request and job ID from the record's set manifest with `klt sim <request> --attach <job-id>`.
A job whose launch was refused or never issued has a `job.json` but no `status.json`:
`--job-status <id>` reads `pending` and `--attach` reports "never started"; the client
never re-launches it, so re-submit the request (`run_r4sweep.sh` with `R4_CANDS=`) and
record both the dead ID and the new job. Every record traces to `sim/pdk.json`.

The series-return grid is collected: 21 requests, 189 candidate/corner pairs, across
`records/20261228-033952-1a04151d-r4sweep-{wcs,typ,bcs}-current/` (two completed reports,
13 job IDs that never launched) and the six `-fleet*` records of 2026-12-28.
`python3 -I sim/tx/make_assessment_r4sweep.py <dir> --input-rev 1a04151d` renders the dated
assessment from those records and the local cross-check, refusing any report whose deck
hash, receipt or job identity does not match the submitted inputs (exit 2 once written
while any requested corner is not a pass). `test_r4sweep_record.py` covers both renderers.

What runs, HBT set: `bias`, `predriver` (x2) and `driver_ffe`. The PDK `rsil` there is a
behavioural resistor from the PDK symbol's formula. The batch worker did not honour
`corners.params` (it returned 27 corner reports for 162 dispatched points,
`params_unsupported_worker`), so FFE and the resistor corner are baked into six decks
instead of being a parameter axis.

What runs, MOS set (the blocker #3 was cleared by PR #76; same `osdi_preload` as
`sim/smoke/mixed_tran.request.json`; `rsil`/`rppd` are the real `r3_cmc` models, no
behavioural resistor):

| Cell | Bench | Measured |
|---|---|---|
| `mux2to1_cml` | ideal 5 GHz complementary clock (0.4 Vpp per side), A held 1 / B held 0 so the output is a 1010 stream, loaded by the `predriver` main input + 20 fF | differential swing, rise/fall between fixed +-30 mV crossings (not a conforming 20-80 %), collector V and reverse Vbe per HBT, Vce |
| `tx_lvl_cml2cmos` | ideal 625 MHz CML input (300 mV; the word-boundary clock, DR-014 — before DR-014 this bench ran at 2.5 GHz), 20 fF load | CMOS high/low, duty, propagation delay |
| `ffe_en` | enable codes 000, 001, 011, 111 stepped, vbn from the real `bias` cell, vbp unloaded | `vbp0..2` against `vbn` per code |

Corner pairing (MOS / HBT / CAP / RES sections moved together): `mos_tt`/`hbt_typ`,
`mos_ff`/`hbt_bcs`, `mos_ss`/`hbt_wcs`, and `mos_fs`, `mos_sf` with the typical
HBT/CAP/RES (no HBT skew exists for them). Parameter axes are baked into the decks.

MOS-set run status:

- `records/20261106-054913-a506fea-mos/` (klt client 0.8.0): nothing simulated. The fleet
  runner was klt 0.9.0, so all 135 units returned `batch_runner_version_mismatch`.
- `records/20261110-221849-506b37e-mos/` (client pinned to 0.9.0 by issue #80, the runner
  version re-read from a fresh fleet report): all 135 units executed on the fleet, none
  errored on the version. `tx_lvl_cml2cmos` 45/45 and `ffe_en` 45/45 corners pass.
  `mux2to1_cml` is 36 pass, 7 fail, 2 error. Sizing evidence, not a spec result.
  - The 7 failures are `vc_max_mux_outp/outn` over the 1.32 V collector limit (about 1 to
    5 mV over at 1.32 V supply, same class as the RX latch finding), kept and reported.
  - The 2 errors (`ss_wcs/1.080V` at -40C and 27C) are the fixed +-30 mV rise/fall
    thresholds never both being crossed. At other
    low-swing corners the same thresholds give rise/fall values (some negative) that are
    threshold artifacts, not 20-80 % times. Do not read rise/fall from this record.
  - Not changed in this pass: node names and `.ic` values were exercised and the benches
    ran. The rise/fall measurement still needs a 20-80 % derivation from the measured swing.
  - The default bench matches the proposed mux lower bound. Each clock node swings
    from 0.4 to 0.8 V in antiphase (0.4 Vpp per side, 0.8 Vpp differential). The
    VCO's 0.40 Vpp differential target applies at the tank alone. The ring PLL
    specifies levels for one buffer output into ≤ 50 fF, and the LC PLL budgets
    tank loading while leaving the output buffer open. None specifies this drive
    at the mux squarers. [Clock requirement](../../spec/clock-requirement.md)
  - The issue #98 fleet sweep adds 0.1, 0.2 and 0.3 Vpp per side to the default
    0.4 Vpp point. Output swing kept rising through 0.4 Vpp per side. At that drive,
    `ss_wcs`/1.08 V produced only 4.1 mV differential peak-to-peak at −40 °C and
    31 mV at 27 °C. The later cold-corner study below gives the switching
    bracket for a ±33 mV output criterion at −40 °C.
    [Sweep record](records/20261110-232100-f7361f7-ckswing/record.md) · [DR-015](../../spec/decisions/DR-015-mux-clock-swing.md)
  - `records/20261201-004324-4bdf179-ckswing/` (issue #308): the same sweep re-run
    on the 8 µm mux with series-returned predriver and mux loads (`bad094e`),
    klt 0.9.0 client and runner, ngspice-47. Output swing is within 1 % of the
    2026-11-10 record at all 135 points and still rises with clock swing in this
    comparison. The simulator reports 28 of the 29 former collector-ceiling
    failures as passes (by collector measurement the count is 30 to 1; the
    30th was a timing `error` point, `sw100` `ss_wcs/1.320V/-40C`, now 0.85 mV
    under R3). All seven marginal samples stayed below R3 at their original drives
    in the lower-drive study. At 0.300 Vpp per input (`ss_wcs/1.320V/-40C`), both
    collectors exceed R3 at all three solver settings, reaching 1.32032 V on the
    default and 1.32028 V on the finest. The 0.175 Vpp cold `sf_typ` peak is
    solver-sensitive. [Lower-drive study](records/20261204-092628-09ffe70-mux-r3-swing/record.md)
    Each original drive covers 45 of 135 PVT-full points. The 16 / 11 / 6
    low-swing timing errors recur at the same corners.
    [R3 follow-up #338](https://github.com/2AMLogic/sg13g2-serdes/issues/338) ·
    [Re-run record](records/20261201-004324-4bdf179-ckswing/record.md)
  - `make_tb.py` generates the three `tx_mosck_*` decks for new runs from the
    adopted 6 µm mux and series-returned loads. CI checks their freshness.
    For the November 10 archive, see its [input recovery erratum](records/20261110-232100-f7361f7-ckswing/record.md#erratum-2026-12-01-issue-319-pr-322).
    The December 1 archive pins the [8 µm decks at `9bc1cb0`](https://github.com/2AMLogic/sg13g2-serdes/tree/9bc1cb0464cd9bd7bf515c90a8a95fdf295e7036/sim/tx).
    The [6 µm run](records/20261227-162959-0ad7e272-mux-w6-pvt/record.md) covers
    0.400 Vpp per input across 45 corners. The
    [range study](records/20270101-054000-470a7178-mux-r3-range/record.md)
    covers the later cell with the wider first inverters (#520).
  - Request bound: each 45-unit job finished in about 100 s, so the 45 x 1800 s
    `timeout_s` bound warning was advisory. `timeout_s` is now 75 s per unit in the MOS
    requests (45 x 75 s = 3375 s, under the fleet's 3600 s ceiling); per-unit runtime was
    not recorded, only the ~100 s per job, so a re-run confirms it fits: record `20261110-224611-4092fc2-mos` re-ran all 135 units at
    75 s with the same 36 pass / 7 fail / 2 error on `mux2to1_cml` and no timeouts.
  - Rise/fall stays at the fixed +-30 mV thresholds (artifacts at low swing, see above);
    no 20-80 % derivation was added because the benches keep no waveforms.
- `records/20261123-035024-5214c04-mos/` (DR-014, issue #252): the converter bench moved to
  the 625 MHz word-boundary clock (`make_tb.py` `LV_T = 1.6 ns`, was 400 ps; the request is
  unchanged -- same corners, measurements and window). `tx_lvl_cml2cmos` 45/45 corners pass
  at 625 MHz (out 1.087..1.349 V high, -0.036..-0.015 V low, tpd 60..216 ps, 0.20..0.49 mA);
  `mux2to1_cml` and `ffe_en` re-ran on unchanged decks with the same results as
  `20261110-224611-4092fc2-mos` (36 pass / 7 fail / 2 error, and 45/45). The 2.5 GHz
  converter records above are now margin data points (4x the intended rate, DR-014), not
  evidence at 625 MHz.
  - Duty (both rates): the column is a single-period trig/targ edge-pairing result --
    ngspice searches `trig` and `targ` independently from their own `td`. At 2.5 GHz it is
    a valid pulse width: **27.30..39.22 %** over the 45 corners of the two archived records,
    equal to the 50 % input duty plus the measured tpd skew (tpd HL - tpd LH) to within
    0.001 percentage points at every corner, i.e. real pulse-width distortion, not an
    artifact. At 625 MHz the `targ` edge is found in a different cycle than `trig`,
    `t_high_s` is negative and the renderer marks duty n/a in all 45 corners; no same-cycle
    duty is measured at 625 MHz. tpd, out hi/lo and Idd are unaffected.
  - `make_record_mos.py` takes the converter input rate from the reported `t_period_s`
    (heading included) and refuses to write when the corners disagree, so a record cannot
    be re-rendered under a rate its reports do not show.

## R3 per-device Vce pass (issue #242)

`run_sizing.sh vce` writes one record, `records/<id>-vce/`, that closes the R3 evidence
gap of gate G2 (tracker #238): a per-device table (24 rows) of collector / Vce /
reverse-Vbe worst cases over each bench family's full grid including the 1.32 V supply,
for every HBT on TX. Since that pass, the `tx_sizing_*` decks carry a **limited**
`vce_max_*` card (open-base BVCEO 1.4 V) for every HBT -- the post-cursor slice pairs and
tails, the predriver tails and the bias device were the missing ones -- and the `ffe_en`
bench measures the same three stress values for its one HBT (bias `XQref`). `tx_lvl_cml2cmos`
is not run for Vce: it has no HBT (R3 Vce n/a; its CMOS evidence is the `-mos` record).
Violations are kept and marked in the table, not dropped and not fixed there. First record:
`records/20261123-022802-fedf656-vce/`.

## Mux collector-peak numerical bound (issue #272)

The `-vce` record `records/20261123-211956-ee22e3c-vce/` leaves the worst mux collector 1.5 mV
under R3's 1.32 V ceiling (`ss_wcs/1.32 V/-40 C`, 1.31848 V over 6-10 ns), read from one
ngspice transient on the 8 µm cell. For replay, [vcbound/](vcbound/) holds the five
requests beside the 8 µm deck. `run_sizing.sh vcbound` checks that every request uses the
deck pinned by the baseline report before submitting the sweep. The renderer checks each
report's staged deck hash against those bytes before grading. The sweep varies the `.tran` card with and without an explicit `tmax`, `tmax` at
2 / 0.5 / 0.1 ps, and a `reltol`/`abstol`/`vntol` ladder (1e-3 to 1e-5) as `corners.options`
units, each re-measured over consecutive 2 ns windows. Record
`records/20261201-005047-addc0c5-mux-vc-bound/`: spread 0.07 mV across the settings, every
setting under the ceiling; the peak is settled by the 6 ns window to 0.02 mV. Over the whole run
the collectors exceed 1.32 V only in the first 2 ns, starting from the bench's `.ic` values,
which is outside the graded window and is noted there for #249. Clock swing is not swept here
(that is the `ckswing` sweep of issue #98; its 0.4 V per-side point is an unratified lower
bound under [DR-015](../../spec/decisions/DR-015-mux-clock-swing.md), `Status: proposed`,
pending #2 / #44, and the residual R3 exposure is tracked in #249). Simulated, not measured.

### R3 at lower clock drives (issue #338)

The [production mux sweep](records/20270101-054000-470a7178-mux-r3-range/record.md)
checks both collectors at 0.100–0.400 Vpp per input on the #520 cell with
the production predriver. It spans 405 PVT points every 25 mV and refines
the 1.320 V rail to 5 mV steps. The former 0.300 Vpp failure now gives
1.29597 V on both collectors at the fine setting. The record separates R3
from the ±33 mV switching screen and includes resistor variation samples.

The four current mux requests also grade each HBT's Vce against 1.4 V,
alongside the 1.320 V collector and 1.0 V reverse Vbe limits. To recover
the requests without klt Vce limits, use `470a7178` for all four drives
except the default request in the first two MOS records. Those records pin
the [1800 s version](records/20261110-221849-506b37e-mos/record.md#erratum-2027-01-01-issue-338-pr-524)
of `tx_mos_mux2to1_cml.request.json` at `cba82b8a`. The five archived
`vcbound/` inputs are unchanged.

In the 8 µm sweep at 0.300 Vpp per input, both mux collectors reach 1.32028 V with a 0.1 ps maximum timestep
at `ss_wcs`, 1.320 V, −40 °C. The seven earlier samples with less than 1 mV of collector headroom
stay below R3 at their original drives. A 5 mV drive grid also finds a solver-sensitive
peak near the ceiling at `sf_typ`, −40 °C. The record gives both collector voltages,
margins, process coverage and replay inputs for design correction under #249.
[Low-drive R3 simulation record](records/20261204-092628-09ffe70-mux-r3-swing/record.md)

## Pad ESD benches (issue #94)

`pad_cap_5ghz.sp` (ESD diode capacitance at the pad, AC) and `pad_esd_iv.sp` (DC clamp IV), with requests; record `records/20261112-pad/`. ESD diode share only, no bondpad, no R18/R19 grade. See `spec/decisions/DR-011-pad-model-source.md`.

`pad_cap_extracted_5ghz.sp` (R18: extracted pad-metal C 70.66 fF from the #131 layout record plus the ESD diodes, AC, 27 corners); record `records/20261112-pad-extracted/`: 119.5 to 125.9 fF per leg, simulated. Lower-bound model, no R18 pass claimed. See `spec/decisions/DR-012-pad-cap-extracted-r18.md`.

`pad_esd_iv_extracted.sp` (R19 DC clamp IV on the devices extracted from `pad_esd.gds`: dantenna/dpantenna at extracted area/perimeter plus the seam resistor), request, record `records/20261112-pad-esd-iv-extracted/`. Simulated, no ESD claim. See `spec/decisions/DR-013-r19-extracted-clamp-iv.md`.

## Pad network on the TX benches (issue #142)

The R4 sizing decks (`tx_sizing_*`, generated by `make_tb.py`) and the R6 decks (`sim/bench/gen_r6_r20.py`) now load each output with the extracted pad-metal C (70.66 fF per leg, `layout/analog/pads/records/2026-11-12-fc8a7fa`) plus the PDK ESD clamp diodes, in place of the 100 fF stand-in. Records: `records/20261112-141317-582746a/` (R4, with `compare-vs-20261027.md` per-corner) and `../bench/records/20261112-r6-extracted-pad/` (R6, old run kept in `placeholder-100f/`). R4 steady swing is insensitive to the pad C; R6 SDD22 improves about 1 dB at 5 GHz. Simulated, not measured; no bondwire/package or pad coupling; clamp-model equivalence is LVS #27.

## Cold mux clock swing and tail sizing (issue #336)

At `ss_wcs`, 1.08 V, −40 °C, the historical 8 µm control first reaches the ±33 mV output criterion in every settled clock period at 0.641 Vpp per input on a 1 mV grid. A bench trial narrowing both second-inverter NMOS devices from 8 to 6 µm passes at 0.400 Vpp per input with 4.17 mV of margin. The record includes the failed points, tail currents, HBT headroom, and the two requests subsequently run across 45 corners. [Cold-corner simulation record](records/20261203-192946-4dd9cdc-cold-ckswing/record.md)

### 6 µm second-inverter NMOS across 45 corners (issue #336)

The two archived 45-corner requests ran unmodified on the batch fleet (client and runner klt 0.10.0) at 0.400 Vpp per input. The 8 µm control fails the ±33 mV cycle criterion at `ss_wcs/1.080V/-40C` (−31.31 mV, 0 of 20 cycles) and `ss_wcs/1.080V/27C` (−19.99 mV, 0 of 20), and holds under 6 mV of margin at `fs_typ`, `tt_typ` and `sf_typ` at 1.08 V, −40 °C. Narrowing `XMN2a` and `XMN2b` to 6 µm passes all 20 cycles at all 45 corners, with 4.17 mV to spare at the DR-015 corner. Over 6–10 ns, no corner of either cell exceeds 1.32 V on a mux collector, 1.0 V of reverse Vbe or 1.4 V of Vce; the 6 µm cell's collector peak is 4.99 to 31.42 mV below the control's at every corner (worst 1299.58 mV against 1318.48 mV). It draws 0.48 mA more loaded-bench current on average and 1.19 mA at most (0.56 mW and 1.43 mW), and never reduces the output swing. `make_record_muxpvt.py` renders `records/<id>-mux-w6-pvt/` from the two reports and pairs every corner in `comparison.csv`; `test_make_record_muxpvt.py` covers the grading and the refusals. The 6 µm cell is adopted: `XMN2a` and `XMN2b` are 6 µm in the generator, the schematic and both exported netlists, and the default `tx_mos_mux2to1_cml.sp` deck carries it. The deck `mux_cold.py` now emits for `control` from the adopted netlist is byte-identical to the comparison record's `w6.sp`, so that record is the 45-corner run of the adopted cell; its `control` was the 8 µm cell at generator commit `4dd9cdc`. Removing the DR-015 note is a separate ratified step. [45-corner comparison record](records/20261227-162959-0ad7e272-mux-w6-pvt/record.md)

### First squarer inverter widened, 405 points (issue #520)

`records/20261231-074500-30b4148a-mux-inv1/` compares the #336 cell with the
cell whose first inverters are 12 µm PMOS / 6 µm NMOS, at 0.400 Vpp per input
on the untied 405-point grid, with 20 ps edges and a 5 GHz sinusoid. The
candidate passes 405 of 405 with both. `mux_cold.py ... control` now emits the
candidate; the record's `make_requests.py` rebuilds both decks.
