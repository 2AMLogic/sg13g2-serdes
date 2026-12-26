# Digital partition P&R record, 2026-12-24 (netlist source commit d30eb10)

Append-only. Do not edit; a new run goes in a new dated directory
(`scripts/pnr-regen.sh`).

**Why this record exists.** Issue #451 changed the eye monitor RTL
(`rtl/serdes_eye_mon.v` at `1daf0af`: the monitor reads `chk_locked` in its
closing cycle as well, so a point whose last counted word loses lock is
flagged invalid), so the synthesized netlist is new (`rtl/synth/` at
`d30eb10`) and the previous route (`layout/digital/records/2026-12-07-be57ca9/`)
no longer matches it. The request is unchanged: same implementation corner
(`slow_1p08V_125C`), floorplan (`utilization_pct: 40`), PDN, IO layers, clock
target and seed. The tool is not: the `klt_install` pin moved from
`klayout-tools==0.9.0` to `0.10.0` (issue #425) after the 2026-12-07 run, so the
two records differ in tool as well as in netlist, and a difference below is not
attributed to the RTL change alone. Nothing in this record is a measurement and
no timing-closure claim is made; the 2026-12-07 record's account of the slow
1.08 V miss (issue #197, partial closure) carries over unless a number below
says otherwise.

| Item | Value |
|---|---|
| Request | `layout/digital/place-and-route.request.json` (unchanged) |
| Input netlist | `rtl/synth/serdes_digital_top_synth.v`, sha256 `62ea2215…` (equals `netlist_sha256` in `rtl/synth/serdes_digital_top.synth.json` and `provenance.input.content_hash` in `report.json`) |
| Liberty / LEF | `sg13g2_stdcell`, implementation corner `slow_1p08V_125C`, interconnect corner `nom`, PDK IHP-Open-PDK v0.3.0 (`sim/pdk.json`) |
| Tool | `klayout-tools==0.10.0` (`9152898a`, pinned in `layout/toolchain.json`), OpenROAD 26Q3-1510-g6cb3f2b704, KLayout 0.30.14 |
| Furthest `target_stage` | `route` (floorplan, place, cts, route); `status: ok` |
| Die / core area | 201 395 / 183 089 um2 (was 201 242 / 182 884); utilization 49.8 % (was 49.0 %), wirelength 163 843 um (was 163 995 um) |
| Post-route netlist | 6,123 instances, 752 flip-flops, 46 masters (was 6,048, 752 and 45), including one `sg13g2_antennanp` diode (none before) and 1,457 buffers (was 1,401) |
| Route DRC (OpenROAD) | 0 violations; antenna 0; global-route total overflow 0 |
| Files | `serdes_digital_top.gds` (sha256 `0b08ef4c…`), `serdes_digital_top.def` (`eff451ca…`), `serdes_digital_top_postroute.v` (`6fa4bab4…`, as-built netlist, the LVS reference), `report.json` (verbatim `klt place-and-route --format json`), `drc.json` (`klt drc --deck sg13g2` on this GDS) |

## Timing: the same six corners; slow 1.08 V still open, with more endpoints negative

Post-route STA from `report.json` `corners[]` (in-flow model: ideal clocks,
`interconnect_corner: nom`, global-routing RC estimates), against the
2026-12-07 record (same request, the pre-#451 netlist routed at klt 0.9.0).
Every corner carries `timing_status: constrained`.

| corner | setup 2026-12-07 | setup this record | hold this record | setup TNS this record | violating endpoints |
|---|---|---|---|---|---|
| fast_1p32V_m40C | +0.64437 | +0.64929 | +0.14110 | 0 | 0 |
| fast_1p65V_m40C | +0.93223 | +0.93403 | +0.10423 | 0 | 0 |
| slow_1p08V_125C | **-0.71411** | **-0.69597** | +0.33426 | -118.857 (was -97.139) | 445 (was 385) |
| slow_1p35V_125C | +0.14339 | +0.15243 | +0.21809 | 0 | 0 |
| typ_1p20V_25C | +0.13991 | +0.14948 | +0.21060 | 0 | 0 |
| typ_1p50V_25C | +0.63453 | +0.64076 | +0.14562 | 0 | 0 |

Hold slack is positive in all six corners (worst +0.10423 ns); transition and
capacitance violation counts are 0 in every corner. The same five corners meet
setup in both runs, gaining 1.80 to 9.57 ps of slack. slow_1p08V_125C improves by
18 ps on its worst path and stays **open**, with 60 more endpoints negative and
a 22 ns worse TNS. The worst path is a little better and the failing set is a
little worse, so this record adds no closure claim and does not read as an
improvement at slow 1.08 V. Partial closure (typ_1p20V_25C and slow_1p35V_125C
met, slow 1.08 V not) is kept. The 1.6 ns target is a synthesis constraint from
the (still PROPOSED) spec, not a clock-frequency claim.

The in-flow reading at the implementation corner, stage by stage from
`stages[]`: worst slack -0.9101 ns after floorplan, -0.5604 ns after place (349
endpoints negative), -0.63017 ns after cts (421) and -0.65277 ns after route
(445, TNS -102.83 ns).

No standalone `klt sta` report is part of this record (the 2026-11-21 record
has one, `sta-corners.json`, for the pre-#134 route). The 445 violating
endpoints are the in-flow count over the constrained endpoint set; klt 0.10.0
names no path for it, so which module carries them is unmeasured here. The
pre-layout synthesis STA of the same netlist (`rtl/synth/sta/`) puts the global
worst setup slack at +0.014 ns at typ, unchanged, with the eye monitor at
+0.07 ns; that is a different model and is not evidence about the 1.08 V route.

## DRC

`klt drc --deck sg13g2` on this record's GDS: `status: clean`,
`violation_count: 0` (`drc.json`, `provenance.input.content_hash` equal to the
GDS sha256 `0b08ef4c57ee519337980368a2b94ecbe8dc0d3340493e98aa852e7d1cb20407`).
This is the first digital DRC report run at the 0.10.0 pin: deck content hash
`sha256:9ba87a3f…` (the 2026-12-07 report is the 0.9.0 deck, `sha256:1c95db40…`),
60 rules checked against 54, the six new ones being `cont.ongrid.1` and
`metal1..5.enclosing.{cont,via1..4}.1`. All six pass on this stream, so the
verdict `clean` holds under the wider deck as well. `layers_in_stream_without_rules`
lists `99/31` again, which the 2026-12-07 stream did not carry; `rules_skipped`
is the same eight nwell and mim rules. `klayout_version_mismatch: true`
(KLayout 0.30.14 against the engine's tested 0.30.12), as in every committed
report here; it changes no verdict.

## Reproducibility

`scripts/check-pnr-fresh.sh` runs `klt place-and-route --check` (re-hashes the
netlist and liberty against `report.json`). Single local OpenROAD process
(`--backend local`), about 13 minutes, never fanned out as a grid. Record id
`2026-12-24-t060842-d30eb10`: the directory name is the HEAD at the end of the
run (the synthesis-record commit), which is also the commit that carries the
netlist it routed.

## Erratum (2026-12-25, issue #462)

`rtl/synth/serdes_digital_top_synth.v`, pinned above as this record's input
netlist with sha256 `62ea2215…`, changed with issue #462 (the checker's sticky
lost-lock flag and the control block's one-hot read address, RTL at `18654b5`).
As run here (`d30eb10`) the file hashed to
`62ea221534023037424ab74947303be40cc687e4dde40464533795cae78a752d`; at `b990901`
(the synthesis-record commit of `feature/issue-462`) it is
`42e1dc83d33902ab31e8ed9ee434dfa3583df5a02cfb1f72573de0ca8ae52bcd`. So the
parenthetical "equals `netlist_sha256` in
`rtl/synth/serdes_digital_top.synth.json`" held at `d30eb10` and does not hold
from `b990901` on: the committed path is a later netlist, routed in
`layout/digital/records/2026-12-25-t233012-b990901/`. `report.json` in this
directory names the netlist that was routed. Every figure above describes that
netlist and is unchanged.
