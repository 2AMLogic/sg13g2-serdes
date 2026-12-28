# RX return loss SDD11 record 20261213-063645-2404b48-r9-sdd11

**Simulated, not measured.** SDD11 of the RX termination, the routed pad and the code-0 CTLE input from a 100 ohm differential port, and the differential impedance of the same network. `spec/target-spec.md` is PROPOSED; R9 is read from it unchanged. Sizing evidence for evidence gate G4 (issue #243), not a spec result.

## Pins and inputs
- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0 (sim/pdk.json), tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`
- Repo pin: klt `klayout-tools==0.9.0` (layout/toolchain.json).
- klt client `0.9.0` (report provenance); fleet runner `0.10.0`; ngspice version not recorded on the worker.
- `sim/rx/r9_sdd11.sp` as run, sha256 `8ed93b3238c6b32fe4b3cdcfa8c64efa530050039973b6d77e4cacf7fc5a8a5a`. Request in this checkout: `r9_sdd11.request.json` sha256 `6b120a64e8795a881872c7428182a4b15f45d985738947601e5a73d9c1e925fb`.
- `.include design/rx/netlists/ctle.spice` sha256 `38acd49237c792f3a1df857546548cca05d4ff487048d9a4c2515dd5fa4dcaa8`; `rx_term_pad` inlined from `design/rx/netlists/rx_term_pad.spice` sha256 `ceddb0bcc78445e5c51561c3267d229989b96e643f9084831f2d3e81eba93b10` (working tree).
- Pad model: Cpad_p 26.284768 fF and Cpad_n 26.064676 fF to ground, each pad net's `parasitics.nets[].capacitance_ff` (quasi-static metal to substrate) of `layout/analog/pads/records/2026-12-11-t024451-9d0c761/extract-rx_term_pad.json`. The routed cell has no bondpad. The extraction also lists coupling to VDD and VSS, which the two shunts omit; the clamp diodes are the schematic PDK models (`diodevdd_2kv`, `diodevss_2kv`).
- Resistors: the four `rx_term_pad` resistors are ideal, 50 ohm and 4 ohm, all scaled by `r9_rscale`: -10 % = 0.9, nominal = 1, +10 % = 1.1. One row is one sheet-resistance corner of all four.
- Network per copy: `rx_term_pad` (termination, pad shunts, clamps, 4 ohm series resistors) into the code-0 CTLE with its 80 fF placeholder loads, on vcm = 0.7917 vdd, as `pad_ac.sp`.
- Port copy: 2 x 50 ohm to ground behind 1 mF coupling capacitors, sources +-0.5 V AC, so SDD11 = 2 (v(padp) - v(padn)) - 1 on node `s`. Z copy: a 1 A differential AC current, so the pad differential voltage is |Zdiff| in ohms. AC, 1 MHz to 10 GHz in 1 MHz steps.
- Corner set: 3 HBT/CAP/DIO process legs x 1.08/1.2/1.32 V x -40/27/125 C x 3 resistor rows = 81 corners. Mismatch and Monte Carlo are not run.
- Limit declared in the request: `r9_sdd11_max_to_5g_db` <= -10 dB, the R9 target. The fallback and the stretch are read from the same report in the table below.

## Run
- command: `cd sim/rx && klt sim --backend batch --format json --wait-for-capacity 900 --report-out records/20261213-063645-2404b48-r9-sdd11/r9_sdd11.report.json r9_sdd11.request.json`
- r9_sdd11 exit=4 (3 = the R9 limit failed at a corner; 4 = every corner errored)
- status **error** (0/81 corners pass, 0 fail, 81 error); backend jobs klt-sim-01ce644cb475, klt-sim-d503776df7ef, klt-sim-f3195b457523.

## No corner ran

The report carries no measurement value. The cause klt reported, once per batch job:

- hbt_bcs/1.080V/-40C/params:r9_rscale=0.9: `batch_job_failed` batch job klt-sim-d503776df7ef finished 'failed' (job command exited 87): the job's klt reported: the fleet runner runs klt 0.10.0 but the submitting client is 0.9.0 -- the request was not run (update the runner image or use a compatible client) [engine log unavailable: no ngspice.log/xyce.log in the collected outputs (engine logs are retrieved only when artifacts are kept)]
- hbt_typ/1.080V/-40C/params:r9_rscale=0.9: `batch_job_failed` batch job klt-sim-01ce644cb475 finished 'failed' (job command exited 87): the job's klt reported: the fleet runner runs klt 0.10.0 but the submitting client is 0.9.0 -- the request was not run (update the runner image or use a compatible client) [engine log unavailable: no ngspice.log/xyce.log in the collected outputs (engine logs are retrieved only when artifacts are kept)]
- hbt_wcs/1.080V/-40C/params:r9_rscale=0.9: `batch_job_failed` batch job klt-sim-f3195b457523 finished 'failed' (job command exited 87): the job's klt reported: the fleet runner runs klt 0.10.0 but the submitting client is 0.9.0 -- the request was not run (update the runner image or use a compatible client) [engine log unavailable: no ngspice.log/xyce.log in the collected outputs (engine logs are retrieved only when artifacts are kept)]

Nothing is graded. The bench is unchanged; the rerun is the next record directory.

