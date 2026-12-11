# RX MOS-cell sizing record 20261211-034217-523dae8-mos

**Sizing evidence, not a spec result and not a measurement.** Simulated with schematic netlists, ideal clock and data sources,
and an assumed lumped output load. No `spec/` row is graded here. The limits in the request are
first-look bounds that grade this record only. DR-008 item 3 leaves the requirement open.

## Pins and inputs
- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0 (sim/pdk.json), tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`
- klt: `5dbbad05ff42265c92a6f3d2f20d1bbcd2957d49` (layout/toolchain.json)
- `sim/rx/lvl_cml2cmos.sp` deck sha256 `f3f42be897411843b862c2f304d1064151069d99239a6f8c69ecfa31cddf6769`. Request in this checkout: `lvl_cml2cmos.request.json` sha256 `ebdba186bc30f197e35b136e53ff29166d123d247216356dc690daf84ef7104a`
- netlists, via `.include`: `design/rx/netlists/latch_cml.spice` sha256 `f829d16d83c2bc026d5aff9b7edc14206956a1c73b31df5d29fc2ca1b368166a`, `design/rx/netlists/clk_buf_quad.spice` sha256 `95f3356809f3bff3f6d1c25738b3faa73182ce099689abf19f7417e2018ed148`, `design/rx/netlists/lvl_cml2cmos.spice` sha256 `b5b0683cc7226ce986d4d7b8a151f6ad5dd8de0767b31f7f0fde9f4ea4a9f4d3`
- Circuit: the `latch_regen` deck (clock buffer + `latch_cml`) with one `lvl_cml2cmos` on `qp`/`qn`, as `Xlvl_d0` sits on `Xlat_d0` in `design/rx/netlists/rx_top.spice`. At lock, `d180` samples the alternate eye centre. The Alexander edge samplers `e90/e270` close near zero differential on a transition. Under equal loading the settled `d0` input gives an optimistic upper bound on decision swing and settling margin at the crossings. Only `d0` was simulated.
- Input stimulus: ideal 5 GHz quadrature clock, ±150 mV per phase about 0.8333 vdd, 50 % duty. The data legs swing ±10 mV in opposition (±20 mV differential). The 5 Gb/s half-rate input alternates every 200 ps during hold, leaving settled data throughout the next sample aperture. The receiver sees a 100 ps line UI and, for alternating data, about 50 ps from crossing to eye-centre decision. The table gives the half-rate differential swing and single-ended `qp` midpoint.
- Load: 20 fF on `d0` to ground, an assumption (the CMOS deserializer behind the converter does not exist yet); the same lumped load as the TX clock-converter bench.
- Corner set: 5 MOS process corners (tt/ff/ss/fs/sf) x 1.08/1.2/1.32 V x -40/27/125 C = 45 corners. Each MOS corner is ganged with an HBT / CAP / RES section as in `sim/tx/make_tb.py` (tt_typ, ff_bcs, ss_wcs, fs_typ, sf_typ), a 45-point subset of the 135-point mixed-stage PVT-full grid. Mismatch and Monte Carlo are not run.
- Models: MOS is PSP103 through `osdi_preload` (psp103, psp103_nqs, r3_cmc, mosvar); the HBT is `npn13G2` from the PDK's HBT section; schematic resistors are ideal `res` elements of `design/rx` (the CAP / RES sections are ganged for the TX pairing and act on nothing here).
- Parasitics source: none. Schematic netlists, lumped load, no extracted or estimated interconnect.
- Applicable requirement: none is defined for this cell (DR-008 item 3; R2 leaves the level conversion open, issue #241). First-look bounds used instead: the output reaches 90 % of vdd high and 10 % of vdd low, within 100 ps of the hold edge that regenerates the bit (half the 5 GHz clock period, the `latch_regen` limit: the time to the next sample phase).

## Run
- command: `cd sim/rx && klt sim --backend batch --format json --wait-for-capacity 900 --report-out records/20261211-034217-523dae8-mos/lvl_cml2cmos.report.json lvl_cml2cmos.request.json`
- lvl_cml2cmos exit=1
- NO REPORT: batch backend failed: aws s3 cp (netlist input) failed (exit 255): The config profile (batch-runner-submit) could not be found


**Erratum (2026-12-11, commit 3e290fe).** This record pins `design/rx/netlists/lvl_cml2cmos.spice` at SHA-256 `b5b0683cc7226ce986d4d7b8a151f6ad5dd8de0767b31f7f0fde9f4ea4a9f4d3`. The revised converter at `3e290fe` has SHA-256 `bf35af1ab41c1963d609a56333486401e582b6fdbfc6b15d0d7bd05072ebed35`. The run above used the 33 Ω collector-supply resistor. See [the 68 Ω sizing record](../20261211-035025-3e290fe-mos-local/record.md) for the revised schematic.
