# Fleet probe for the klt_install pin bump 0.9.0 -> 0.10.0 (2026-12-15, base 4d8b847)

Part of #425. Three `klt sim` submissions of one one-corner request to the
batch fleet, forced with `--backend batch --wait-for-capacity 600`, that decide
the `klt_install` bump in `layout/toolchain.json`. Toolchain bring-up only
(issue #3): the device is a placeholder, not a design value.

## Request

`hbt_gummel_1corner.request.json` is `sim/smoke/hbt_gummel.request.json` with
`corners.process` cut to the single `hbt_typ` section and `netlist` repointed
to the same committed deck (`../../hbt_gummel.sp`). One simulation unit per
job. Submitted from `sim/smoke/` after `source scripts/env.sh`
(`PDK_ROOT` = the pinned IHP-Open-PDK v0.3.0 install of `scripts/setup-env.sh`)
with `KLT_SIM_CLIENT` unset:

```
klt sim --format json --backend batch --wait-for-capacity 600 \
  -o <scratch> --report-out records/20261215-183200-4d8b847-klt-pin/<name>.report.json \
  records/20261215-183200-4d8b847-klt-pin/hbt_gummel_1corner.request.json
```

## Submissions

| Reading | Client | Command | Job | Runner | `runner_compatibility` | Job state | Report status | Corner |
|---|---|---|---|---|---|---|---|---|
| `pinned-client-0.9.0` (before the bump: `.venv/bin/klt` selected by `scripts/env.sh`) | 0.9.0 | `klt sim ...` | `klt-sim-1805e9f53c14` | 0.10.0 | `mismatch` | `failed` (exit 87) | `error` | `error`, `batch_job_failed` / `runner_code` `batch_runner_version_mismatch` |
| `candidate-client-0.10.0` (throwaway `uvx --from klayout-tools==0.10.0`, before the bump) | 0.10.0 | `uvx --quiet --from klayout-tools==0.10.0 klt sim ...` | `klt-sim-7198df26c844` | 0.10.0 | `match` | `done` | `pass` | `pass`, 0.176 s |
| `repo-local-client-0.10.0` (after the bump: `.venv/bin/klt` selected by `scripts/env.sh`) | 0.10.0 | `klt sim ...` | `klt-sim-50a631b974bc` | 0.10.0 | `match` | `done` | `pass` | `pass`, 0.118 s |

The 0.9.0 client's runner message: "the fleet runner runs klt 0.10.0 but the
submitting client is 0.9.0 -- the request was not run (update the runner image
or use a compatible client)". This is the live re-read of the defect #425
reports; the last record that showed runner 0.9.0 is
`sim/tx/records/20261201-005047-addc0c5-mux-vc-bound/`.

Both 0.10.0 readings measure `ic_at_0p8v` 0.000139916 A and `ib_at_0p8v`
-1.75409e-07 A on `hbt_typ`, the values the #80 record
(`sim/smoke/records/20261110-222416-506b37e/`) measured for the same corner
under client and runner 0.9.0 with ngspice-46; the fleet now reports
ngspice-47. `provenance.klt_git_commit` is `9152898a2cde84ba0ec2d95b1053ba3274053108`
(tag `v0.10.0`) in both 0.10.0 reports, which is the commit
`klt_last_verified_commit` now records.

## Decision

The runner reports 0.10.0 and the published release that matches it installs
from PyPI (`klayout_tools-0.10.0-py3-none-any.whl`, uploaded 2026-12-05, tag
`v0.10.0` -> commit `9152898a2cde`). `klt_install` moves to
`klayout-tools==0.10.0`; `klt_signoff_install` already read 0.10.0 and is
unchanged. The full three-grid smoke under the repo-local 0.10.0 client,
which `scripts/setup-env.sh` installed from the bumped pin, is the next
record, `sim/smoke/records/20261215-183751-4d8b847/` (3/3 grids pass, runner
0.10.0, `match`). The layout-side re-verification is
`layout/pin-records/2026-12-15-t184800-4d8b847/`.

## Files

- `hbt_gummel_1corner.request.json`: the request.
- `<name>.report.json`: the `klt sim` report (`environment.backend.resolved`
  `batch`, `environment.remote.job_id`, `runner_klt_version`,
  `client_klt_version`, `runner_compatibility`).
- `<name>.stderr.txt`, `<name>.exit`: the client's stderr and exit status.
