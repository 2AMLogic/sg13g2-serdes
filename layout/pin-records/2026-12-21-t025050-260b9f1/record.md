# gen-compose via-crowding rejection verified at klt 0.10.0 (2026-12-21, base 260b9f1)

Issue #194. This record holds the verification that the `klt gen-compose`
via-crowding rejection of upstream `2AMLogic/klayout-tools#5398` (PR #5399,
fix commit `70b93f22`) is in effect in the klt release this repository
installs since #425, read on the real SG13G2 PDK. Nothing here edits or
supersedes an earlier record: the `2026-11-11-6b21302` analog top (826
markers) and the `2026-12-05-f99fd49` landing probe (8 markers) stay the
klt 0.9.0 readings they are. KLayout is 0.30.14 in every run
(`klayout_version_mismatch: true` against the klt build's tested version:
0.30.12 on klt 0.9.0, 0.30.13 on klt 0.10.0).

## 1. The release `scripts/env.sh` installs

A fresh worktree at `260b9f1` (origin/main, 2026-12-21), provisioned with
`scripts/setup-env.sh`: it installs `klayout-tools==0.10.0` (with
`klayout==0.30.14`, `numpy==2.3.4`, `scipy==1.16.2`) into the repo `.venv`
from `layout/toolchain.json`'s `klt_install`, and `scripts/setup-env.sh
--check` exits 0. After `source scripts/env.sh`, `command -v klt` is
`<repo>/.venv/bin/klt` and `klt --version` prints `klt 0.10.0`
(`klt-0.10.0/provenance.json`: `klt_resolved_path`, `klt_version`).

| | |
|---|---|
| `layout/toolchain.json` `klt_install` | `klayout-tools==0.10.0` |
| `layout/toolchain.json` `klt_last_verified_commit` | `9152898a2cde84ba0ec2d95b1053ba3274053108` |
| `gh api repos/2AMLogic/klayout-tools/commits/v0.10.0 --jq .sha` | `9152898a2cde84ba0ec2d95b1053ba3274053108` |
| `provenance.klt_git_commit` in every 0.10.0 report below | `9152898a2cde84ba0ec2d95b1053ba3274053108` |
| fix commit | `70b93f220ae873b83fe91f66e1a89fd6aa910ccb`, 2026-11-12T12:34:03Z, "fix: reject gen-compose via drops whose cut crowds the block's own via cuts" -- the first of PR #5399's two commits (merged 2026-11-12T13:48:05Z as `937ab1c9`) |
| `compare/70b93f22...v0.10.0` | `status: ahead`, `ahead_by: 7532`, `behind_by: 0` -- the tag contains the fix |
| `compare/70b93f22...v0.9.0` | `status: behind`, `behind_by: 1039` |
| `src/klayout_tools/gen_compose_via_cuts.py` at the tag | present at `v0.10.0` (9176 bytes); `404` at `v0.9.0` |

The ancestry is necessary, not sufficient: the fix is a route-time check
whose firing depends on the deck's resolved `via1.space.1` minimum and on the
PDK cell's own geometry, so it is read behaviourally in section 2.

## 2. Upstream's minimal case at both klt versions

The reproduction PR #5399 was accepted on: one 1 x 2 `npn13G2` `bjt_array`
block (`klt gen bjt_array`, params `{"flavor": "npn13G2", "rows": 1, "cols":
2}`, cell `probe_Q`, 15.4 x 7.11 um, 2 devices) and one net, `N`, from `Q1_E`
to `Q2_E` on `metal2`, 0.3 um. Each emitter port is a 0.16 um Metal1 port on
the emitter pad (`[3.0, 2.545, 3.7, 4.1]` um), which carries the foundry
cell's own 2 x 4 Via1 array, so a metal2 route onto it has to drop a via1 cut
beside the cell's own cuts. The request is `klt-<version>/compose.request.json`
(row placement, spacing 1.0 um, cell `hbt_top`); the exact command lines are
in each `commands.txt`. The 0.10.0 run uses the repo-local `.venv/bin/klt`
and the 0.9.0 run uses `uvx --quiet --from klayout-tools==0.9.0 klt`.
Each command runs in its version directory. To replay both from the root of
a provisioned checkout, copy the two requests and the command log into empty
scratch directories. The generator writes `q.gds` and the composer writes
`c.gds` alongside those requests.

```bash
source scripts/env.sh
record=layout/pin-records/2026-12-21-t025050-260b9f1
scratch=$(mktemp -d)
for version in klt-0.9.0 klt-0.10.0; do
  mkdir "$scratch/$version"
  cp "$record/$version/"{commands.txt,compose.request.json,drc.request.json} "$scratch/$version/"
done
(cd "$scratch/klt-0.9.0" && sh commands.txt) || test "$?" -eq 3
(cd "$scratch/klt-0.10.0" && sh commands.txt)
```

At 0.9.0 DRC exits 3 for the violations. At 0.10.0 compose exits 3 for the
unrouted net and writes a partial layout, which DRC checks in the next command.
To verify all four manifest entries, run this in each published version directory.

```sh
jq -r '.files | to_entries[] | "\(.value[7:])  \(.key)"' provenance.json | sha256sum -c -
```

| | klt 0.9.0 (`5dbbad05ff42`) | klt 0.10.0 (`9152898a2cde`) |
|---|---|---|
| `klt gen bjt_array` | exit 0; `q.gds` sha256 `aa6b031202e34d5f...` | exit 0; **the same `q.gds`**, byte for byte |
| `klt gen-compose` exit code | 0 | **3** (partial) |
| `unrouted_nets` | `[]` | `["N"]` |
| net `N` | `routed: true`, no `reason` | `routed: false`, `legs[0].reason` below |
| Via1 cuts in the composed cell / outside the block's own 16 | 18 / 2 | 16 / 0 |
| `klt drc --deck sg13g2` on `c.gds` | `violations`, 16 | `clean`, 0 |
| DRC markers by rule and `source_cell` | 16 x `via1.space.1` [`npn13G2_base_CDNS_675179387640`] | none |
| deck `content_hash` | `sha256:1c95db40596a...` | `sha256:9ba87a3f12db...` |
| `c.gds` sha256 (`provenance.input.content_hash`) | `sha256:37e580cae301...` | `sha256:f549324e4b75...` |

At 0.9.0 the composer reports the net routed and draws one 0.19 um via1 cut
at each emitter, at (3255, 3230, 3445, 3420) and (11955, 3230, 12145, 3420)
nm: inside the hole of the foundry cell's 2 x 4 array (columns x 3050-3240
and 3460-3650 nm, rows y 2610-2800, 3020-3210, 3430-3620, 3840-4030 nm),
15 nm from each column, 10 nm below the row above and 20 nm above the row
below -- 18 nm from the two cuts diagonally above and 25 nm from the two
diagonally below. `via1.space.1` reports one marker per edge pair, 8 per
drop, 16 in all, every one attributed to the foundry cell (`source_cell`),
the attribution that first made the 2026-11-11 analog top read as a deck
false positive.

At 0.10.0 the same request, on the byte-identical block, is rejected at
generation. `compose.response.json`: `unrouted_nets: ["N"]`,
`nets[0].routed: false`, and in `drc_hints.notes[0]` and
`nets[0].legs[0].reason`, verbatim:

> draws a via cut on layer (19, 0) at (3.35, 3.325) that comes within 0.018um
> of block 'a''s own via cuts on that layer -- closer than the resolved deck's
> own 'via1.space.1' minimum same-layer spacing rule (no overlap, but a real
> `klt drc` violation on the composed layout, issue #5398: the pin sits inside
> a cell that already draws its own via array). Reach the net at a port
> outside that array, or route this net on the block's own metal plane
> (routing.layer_role) so no via is needed

(3.35, 3.325) is the `Q1_E` port and 0.018 um the 18 nm gap above. The
partial composition is still written (`c.gds`, exit 3) and carries no cut
outside the block's own 16, so the curated deck reads it `clean`: the
violation is refused before it exists rather than left for DRC to find. This
is the outcome PR #5399 recorded for the same case ("`routed: true` with 16
`via1.space.1` violations before; after, `unrouted_nets: ["N"]` with a
`via1.space.1` reason").

## 3. This repository's own case at the pin

`layout/analog/hbt-landing/` is the in-repo reproduction: its `plain` mode
routes a planned metal2 leg onto a bare `Q1_E` port, and its 2026-12-05
record at klt 0.9.0 shows the E leg drawn with 8 `via1.space.1` markers.
`layout/analog/hbt-landing/regen.sh` re-ran both modes at the pinned klt into
`layout/analog/hbt-landing/records/2026-12-21-t025315-260b9f1/` (its
`record.md` has the detail); the `plain` block `q.gds` is byte-identical to
the 2026-12-05 one (sha256 `d5722118fa99b948...`).

| | klt 0.9.0, `2026-12-05-f99fd49` | klt 0.10.0, `2026-12-21-t025315-260b9f1` |
|---|---|---|
| `plain` C, B legs | rejected, `metal2.space.1` | rejected, `metal2.space.1` |
| `plain` E leg | **drawn**, via drop inside the array | **rejected**, the same `via1.space.1` via-cut reason at (3.35, 3.325), 0.018 um |
| `plain` `unrouted_nets` | `n_C`, `n_B` | `n_C`, `n_E`, `n_B` |
| `plain` Via1 cuts composed / outside the block's own 8 | 10 / 2 | 8 / 0 |
| `plain` `klt drc --deck sg13g2` | `violations`, 8 x `via1.space.1` | `clean`, 0 |
| `stubs` (ports on drawn stubs and the emitter's own Metal2 bar) | 3 legs drawn, `clean` | 3 legs drawn, `clean` |

So the rejection covers the repository's own defect by plan as well as by
search, and the `stubs` landing -- the recipe the current generators follow
through `layout_common.hbt_terminal_bridges` -- is unaffected.

## 4. What this record does not claim

- No committed DRC report is re-graded: `2026-11-11-6b21302`'s 826 markers
  and `2026-12-05-f99fd49`'s 8 stay the klt 0.9.0 readings they record, and
  `layout/README.md` cites them as such.
- No route plan changes. None of the current plans triggers the rejection
  (the #425 pin record's 12 of 12 accepted) because every HBT terminal net
  leaves from a bridged or stubbed port, never from a bare `Q*_E` pad on
  metal2; the rejection is a guard against a future plan that does, not a
  fix applied to an existing one.
- The check is a route-time own-block heuristic on the via drop's cut layer
  only (upstream `docs/cli/gen-compose.md`: "advisory -- see 'Geometry is
  advisory'"); it does not replace `klt drc`, and PR #5399 notes a metal1
  `C`-`C` route on the same array that the own-block metal check does not
  catch. The 0.10.0 `drc.report.json` here is the proof of cleanliness, not
  the rejection.
- `clean` is within the curated deck's scope only.

## Files

- `via_crowding_probe.py` -- the probe, kept beside the record so the reading
  can be re-run (`python3 -I via_crowding_probe.py <new-or-empty-dir> -- <klt command>`;
  `--summary <record dir>` writes `summary.json`).
- `klt-0.9.0/`, `klt-0.10.0/` -- `commands.txt`, `klt-version.txt`,
  `block.report.json` + `q.gds`, `compose.request.json` +
  `compose.response.json` + `c.gds`, `drc.request.json` + `drc.report.json`
  (+ `drc.report.stderr.txt`, the engine-version warning), an `*.exitcode`
  per klt call, and `provenance.json`.
- `summary.json` -- `--summary`'s digest of both runs, with the Via1
  readback.
