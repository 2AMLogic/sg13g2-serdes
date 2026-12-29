# Digital partition P&R record, 2026-12-07 (netlist source commit c966a41)

Append-only. Do not edit; a new run goes in a new dated directory
(`scripts/pnr-regen.sh`).

**Why this record exists.** Issue #134 changed the CDR loop filter RTL
(`rtl/serdes_cdr_filter.v` at `e582a86`: the DR-011 second-order loop), so the
synthesized netlist is new (`rtl/synth/` at `c966a41`) and the previous route
(`layout/digital/records/2026-11-21-eec180f/`) no longer matches it. The
request is unchanged: same implementation corner (`slow_1p08V_125C`, the
2026-11-21 record's only change), floorplan (`utilization_pct: 40`), PDN, IO
layers, clock target and seed. Nothing in this record is a measurement and no
timing-closure claim is made; the 2026-11-21 record's account of the slow
1.08 V miss (issue #197, partial closure) carries over unless a number below
says otherwise.

| Item | Value |
|---|---|
| Request | `layout/digital/place-and-route.request.json` (unchanged) |
| Input netlist | `rtl/synth/serdes_digital_top_synth.v`, sha256 `90035638…` (equals `netlist_sha256` in `rtl/synth/serdes_digital_top.synth.json` and `provenance.input.content_hash` in `report.json`) |
| Liberty / LEF | `sg13g2_stdcell`, implementation corner `slow_1p08V_125C`, interconnect corner `nom`, PDK IHP-Open-PDK v0.3.0 (`sim/pdk.json`) |
| Tool | `klayout-tools==0.9.0` (`5dbbad0`, pinned in `layout/toolchain.json`), OpenROAD 26Q3-1510-g6cb3f2b704, KLayout 0.30.14 |
| Furthest `target_stage` | `route` (floorplan, place, cts, route); `status: ok` |
| Die / core area | 201 242 / 182 884 um2 (was 195 404 / 177 029: the die follows the cell area at the request's `utilization_pct: 40`); utilization 49.0 % (was 49.3 %), wirelength 163 995 um (was 156 649 um) |
| Route DRC (OpenROAD) | 0 violations; antenna 0; global-route total overflow 0 |
| Files | `serdes_digital_top.gds` (sha256 `b7073cf1…`), `serdes_digital_top.def` (`05f6b97e…`), `serdes_digital_top_postroute.v` (`9907d01c…`, as-built netlist, the LVS reference), `report.json` (verbatim `klt place-and-route --format json`), `drc.json` (`klt drc --deck sg13g2` on this GDS) |

## Timing: the same six corners, a little more margin; slow 1.08 V still open

Post-route STA from `report.json` `corners[]` (in-flow model: ideal clocks,
`interconnect_corner: nom`, global-routing RC estimates), against the
2026-11-21 record (same request, the pre-#134 netlist). Every corner carries
`timing_status: constrained`.

| corner | setup 2026-11-21 | setup this record | hold this record | setup TNS this record | violating endpoints |
|---|---|---|---|---|---|
| fast_1p32V_m40C | +0.63951 | +0.64437 | +0.14378 | 0 | 0 |
| fast_1p65V_m40C | +0.92507 | +0.93223 | +0.10616 | 0 | 0 |
| slow_1p08V_125C | **-0.73221** | **-0.71411** | +0.34192 | -97.139 (was -108.556) | 385 (was 394) |
| slow_1p35V_125C | +0.13260 | +0.14339 | +0.22292 | 0 | 0 |
| typ_1p20V_25C | +0.13280 | +0.13991 | +0.21488 | 0 | 0 |
| typ_1p50V_25C | +0.62616 | +0.63453 | +0.14852 | 0 | 0 |

Hold slack is positive in all six corners (worst +0.10616 ns); transition and
capacitance violation counts are 0. The three corners that met setup in
2026-11-21 still do, with 7 to 11 ps more; slow_1p08V_125C improves by 18 ps
and stays **open**. This record therefore keeps the partial closure of
2026-11-21 (typ_1p20V_25C and slow_1p35V_125C met, slow 1.08 V not) and adds
no closure claim. The 1.6 ns target is a synthesis constraint from the (still
PROPOSED) spec, not a clock-frequency claim.

No standalone `klt sta` report is part of this record (the 2026-11-21 record
has one, `sta-corners.json`, for the pre-#134 route). The 385 violating
endpoints are the in-flow count over the constrained endpoint set; klt 0.9.0
names no path for it, so which module carries them is unmeasured here. The
pre-layout synthesis STA of the same netlist (`rtl/synth/sta/`) puts the loop
filter's worst setup path at +0.16 ns at typ (was +0.04 before #134); that is a
different model and is not evidence about the 1.08 V route.

## DRC

`klt drc --deck sg13g2` on this record's GDS: `status: clean`,
`violation_count: 0` (`drc.json`, `provenance.input.content_hash` equal to the
GDS sha256 `b7073cf126436552455ff38e6c221982c6c3fe042624e04d4819198af7669a59`).
Deck content hash `sha256:1c95db40…`, unchanged since 2026-11-14. The coverage
lists are identical to the 2026-11-21 report except `layers_in_stream_without_rules`,
which no longer lists `63/0` and `99/31` (layers the previous stream carried
and this one does not); the coverage gaps quoted in `layout/README.md` carry
over. `klayout_version_mismatch: true` (KLayout 0.30.14 against the engine's
tested 0.30.12), as in every committed report here; it changes no verdict.

## Reproducibility

`scripts/check-pnr-fresh.sh` runs `klt place-and-route --check` (re-hashes the
netlist and liberty against `report.json`). Single local OpenROAD process
(`--backend local`), about 13 minutes, never fanned out as a grid. Record id
`2026-12-07-be57ca9`: the directory name is the HEAD at the end of the run
(the link-bench record commit); the netlist it routed is the one committed at
`c966a41`.
