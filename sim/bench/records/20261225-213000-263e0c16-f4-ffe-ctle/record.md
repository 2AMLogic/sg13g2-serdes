# F4 record 20261225-213000-263e0c16-f4-ffe-ctle: CTLE and FFE settings across PVT and their combined CH-A pulse response (issue #460)

**Simulated, never measured; not a signoff.** R5 and R10 are PROPOSED rows of `spec/target-spec.md` (issue #2, not ratified) and are graded here against the first-look rules stated in each section. The operator ruling of 2026-12-25 on PR #47 holds ratification until EE findings F1 to F4 are simulated; this record is F4.

## Corner set against the spec

Every run in this record uses the **27-point HBT-family grid**: `hbt_typ/bcs/wcs` x 1.08/1.2/1.32 V x -40/27/125 C, with CAP and DIO sections ganged to the same typ/bcs/wcs index. It is **not PVT-full** (the spec's 135 points). Left out, and why:

- the five MOS sections (`mos_tt/ff/ss/fs/sf`): no MOS device is in either deck. The TX deck drives `vbp0..2` from ideal sources at `en*vbn`, so the `ffe_en` CMOS cell (its own bench: `tx_mos_ffe_en`) is not exercised here.
- resistor corners on the RX side: every resistor in `design/rx/netlists/ctle.spice` is an ideal `res`, so `res_typ/bcs/wcs` cannot act on the CTLE result. The TX deck's `rsil` stand-in carries the ganged `rsh` corner (`res_bcs/typ/wcs`, as `sim/tx/tx_sizing_*`).
- Monte Carlo (mismatch): none.

## Pins

- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0, tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc` (sim/pdk.json)
- klt: `None` (`None`)

## Runs

- command: `cd sim/bench && klt sim --batch-set f4_ffe_pulse_{typ,bcs,wcs} f4_ctle_ac_dense (.request.json) --max-in-flight 4 --wait-for-capacity 600 --capacity-retries 1 --format json -o records/20261225-213000-263e0c16-f4-ffe-ctle/members` (`sim/bench/run_f4.sh`; the set envelope is `batch-set.json`)
- f4_ffe_pulse_typ: NO REPORT: no report written
- f4_ffe_pulse_bcs: NO REPORT: no report written
- f4_ffe_pulse_wcs: NO REPORT: no report written
- f4_ctle_ac_dense: NO REPORT: no report written

## Result: no graded corner

None of the four requests produced a report, so this record carries **no transistor-level result**: R5, R10 and the combined response are not graded here. The batch-set envelope beside this file (`batch-set.json`, its `expected_report` paths made repository-relative) holds the per-request error and the fleet job ids; `batch-set.stderr.txt` is the client's log. Simulated: nothing.

| request | status | code | job ids |
|---|---|---|---|
| f4_ffe_pulse_typ.request.json | error | not_launched | klt-sim-79333666cda2, klt-sim-f2a36cb711ba |
| f4_ffe_pulse_bcs.request.json | error | not_launched | klt-sim-87e39533651a, klt-sim-b925fd9ddc96 |
| f4_ffe_pulse_wcs.request.json | error | not_launched | klt-sim-41dd7196988f, klt-sim-55871e760a5a |
| f4_ctle_ac_dense.request.json | error | not_launched | klt-sim-632d0f21c0ac, klt-sim-239f5db5d56c |

The fleet refused every launch with `batch_no_capacity` (shared Spot vCPU budget exceeded; stale launch reservations held more than the whole budget) through two 600 s capacity-wait passes per request. The pending jobs were cancelled afterwards. Re-run `sim/bench/run_f4.sh` on a worker with fleet capacity, then this script on the new record directory.

## Erratum (2026-12-25, PR #465)

The `## Pins` line ``klt: `None` (`None`)`` states no version. No request returned a report, so no
report provenance exists and no run klt version is recorded here. The repository pin at the time was
`klayout-tools==0.10.0`, commit `9152898a2cde84ba0ec2d95b1053ba3274053108` (`layout/toolchain.json`);
that is the pin, not a version read from a run. The renderer (`sim/bench/make_record_f4.py`) now
prints the pin when no report exists, in the commit of PR #465 that appends this paragraph.
