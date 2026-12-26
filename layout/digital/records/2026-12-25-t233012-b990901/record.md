# Digital partition P&R record, 2026-12-25 (netlist source commit b990901)

Append-only. Do not edit; a new run goes in a new dated directory
(`scripts/pnr-regen.sh`).

**Why this record exists.** Issue #462 gave the checker a sticky lost-lock
flag (`rtl/serdes_prbs_chk.v` at `18654b5`: `lock_lost`, read back over SPI as
STATUS[5]). Adding that bit to the control block's `case` readback mux put its
address-decode-to-shifter path 21 ps past the 1.6 ns period in the pre-layout
estimate, so the same commit replaced `serdes_ctrl`'s binary read address with
a one-hot select and the mux with an AND-OR. The synthesized netlist is new
(`rtl/synth/` at `b990901`: 4,934 cells, 74 622 um2, 37 329 um2 sequential; was
4,856, 73 532 and 36 840) and the previous route
(`layout/digital/records/2026-12-24-t060842-d30eb10/`) no longer matches it.
The request and the tool are unchanged since that record: same implementation
corner (`slow_1p08V_125C`), floorplan (`utilization_pct: 40`), PDN, IO layers,
clock target and seed; `klayout-tools==0.10.0` and OpenROAD 26Q3-1510-g6cb3f2b704.
So a difference below is attributable to the netlist change alone, which the
2026-12-24 record could not say. Nothing in this record is a measurement and
no timing-closure claim is made; the 2026-12-24 record's account of the slow
1.08 V miss (issue #197, partial closure) carries over unless a number below
says otherwise.

| Item | Value |
|---|---|
| Request | `layout/digital/place-and-route.request.json` (unchanged) |
| Input netlist | `rtl/synth/serdes_digital_top_synth.v`, sha256 `42e1dc83…` (equals `netlist_sha256` in `rtl/synth/serdes_digital_top.synth.json` and `provenance.input.content_hash` in `report.json`) |
| Liberty / LEF | `sg13g2_stdcell`, implementation corner `slow_1p08V_125C`, interconnect corner `nom`, PDK IHP-Open-PDK v0.3.0 (`sim/pdk.json`) |
| Tool | `klayout-tools==0.10.0` (`9152898a`, pinned in `layout/toolchain.json`), OpenROAD 26Q3-1510-g6cb3f2b704, KLayout 0.30.14 |
| Furthest `target_stage` | `route` (floorplan, place, cts, route); `status: ok` |
| Die / core area | 204 245 / 184 319 um2 (was 201 395 / 183 089); utilization 49.4 % (was 49.8 %), wirelength 165 892 um (was 163 843 um) |
| Post-route netlist | 6,125 instances, 762 flip-flops, 45 masters (was 6,123, 752 and 46); 1,390 buffers (was 1,457) and no `sg13g2_antennanp` diode (one before) |
| Route DRC (OpenROAD) | 0 violations; antenna 0; global-route total overflow 0 |
| Files | `serdes_digital_top.gds` (sha256 `c3ab6769…`), `serdes_digital_top.def` (`620aec0b…`), `serdes_digital_top_postroute.v` (`45194af9…`, as-built netlist, the LVS reference), `report.json` (verbatim `klt place-and-route --format json`), `drc.json` (`klt drc --deck sg13g2` on this GDS) |

## Timing: the same six corners; slow 1.08 V still open, better on all three measures

Post-route STA from `report.json` `corners[]` (in-flow model: ideal clocks,
`interconnect_corner: nom`, global-routing RC estimates), against the
2026-12-24 record (same request, same tool, the pre-#462 netlist). Every
corner carries `timing_status: constrained`.

| corner | setup 2026-12-24 | setup this record | hold this record | setup TNS this record | violating endpoints |
|---|---|---|---|---|---|
| fast_1p32V_m40C | +0.64929 | +0.66647 | +0.14400 | 0 | 0 |
| fast_1p65V_m40C | +0.93403 | +0.94233 | +0.10636 | 0 | 0 |
| slow_1p08V_125C | **-0.69597** | **-0.65182** | +0.34222 | -98.687 (was -118.857) | 399 (was 445) |
| slow_1p35V_125C | +0.15243 | +0.17170 | +0.22319 | 0 | 0 |
| typ_1p20V_25C | +0.14948 | +0.17402 | +0.21517 | 0 | 0 |
| typ_1p50V_25C | +0.64076 | +0.65176 | +0.14875 | 0 | 0 |

Hold slack is positive in all six corners (worst +0.10636 ns); transition and
capacitance violation counts are 0 in every corner. The same five corners meet
setup in both runs, gaining 8.3 to 24.5 ps of slack. slow_1p08V_125C improves
by 44 ps on its worst path, with 46 fewer endpoints negative and a 20 ns better
TNS, and stays **open**: it still misses the 1.6 ns period by 0.652 ns. The
direction is the one the pre-layout estimate predicts (the control block's
readback path left the critical set, `rtl/README.md`), but this record adds no
closure claim: the routed design still fails the corner, by less. Partial
closure (typ_1p20V_25C and slow_1p35V_125C met, slow 1.08 V not) is kept. The
1.6 ns target is a synthesis constraint from the (still PROPOSED) spec, not a
clock-frequency claim.

The in-flow reading at the implementation corner, stage by stage from
`stages[]`: worst slack -0.84521 ns after floorplan, -0.53529 ns after place
(316 endpoints negative), -0.57879 ns after cts (385) and -0.64992 ns after
route (399, TNS -83.58 ns).

No standalone `klt sta` report is part of this record (the 2026-11-21 record
has one, `sta-corners.json`, for the pre-#134 route). The 399 violating
endpoints are the in-flow count over the constrained endpoint set; klt 0.10.0
names no path for it, so which module carries them is unmeasured here. The
pre-layout synthesis STA of the same netlist (`rtl/synth/sta/`) puts the global
worst setup slack at +0.070 ns at typ (was +0.014 ns), with the control block
at +0.13 ns and the eye monitor's bit-count carry chain the worst path at
+0.07 ns; that is a different model and is not evidence about the 1.08 V route.

## DRC

`klt drc --deck sg13g2` on this record's GDS: `status: clean`,
`violation_count: 0` (`drc.json`, `provenance.input.content_hash` equal to the
GDS sha256 `c3ab6769365b5974efbcd566f4a36ec5a52d712f67ef642a53b1ed80cc0c051c`).
Deck content hash `sha256:9ba87a3f…` (the 0.10.0 pin's curated deck), as in the
2026-12-24 report: 60 rules checked against the same 25 deck scopes, the same
eight nwell and mim rules skipped. `layers_in_stream_without_rules` is
`["8/2", "8/25", "30/2", "30/25", "134/2", "134/25", "189/4"]`: the 2026-12-24
list also carried `99/31`, and that stream had `63/0` (TEXT) among its deck
layers. Neither is in this stream. The one `sg13g2_antennanp` instance of the
2026-12-24 route, absent here, is the visible difference between the two
netlists (its two pin texts were that stream's only 63/0 objects, per its ERC
record); what carried `99/31` was not traced. `klayout_version_mismatch: true`
(KLayout 0.30.14 against the engine's tested 0.30.12), as in every committed
report here; it changes no verdict.

## Reproducibility

`scripts/check-pnr-fresh.sh` runs `klt place-and-route --check` (re-hashes the
netlist and liberty against `report.json`). Single local OpenROAD process
(`--backend local`), about 20 minutes on a loaded shared worker (23:10 to
23:30 UTC), never fanned out as a grid. Record id `2026-12-25-t233012-b990901`:
the directory name is the HEAD at the end of the run (the synthesis-record
commit), which is also the commit that carries the netlist it routed.
