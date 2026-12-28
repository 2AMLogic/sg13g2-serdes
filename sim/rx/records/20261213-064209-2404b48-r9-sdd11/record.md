# RX return loss SDD11 record 20261213-064209-2404b48-r9-sdd11

**Simulated, not measured.** SDD11 of the RX termination, the routed pad and the code-0 CTLE input from a 100 ohm differential port, and the differential impedance of the same network. `spec/target-spec.md` is PROPOSED; R9 is read from it unchanged. Sizing evidence for evidence gate G4 (issue #243), not a spec result.

## Pins and inputs
- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0 (sim/pdk.json), tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`
- Repo pin: klt `klayout-tools==0.9.0` (layout/toolchain.json).
- klt client `0.10.0` (report provenance); fleet runner `0.10.0`; ngspice 47 on the worker. The client is not the repo pin: the fleet runner reports a newer klt and refused the pinned client, so this run submitted from a throwaway install of that version.
- `sim/rx/r9_sdd11.sp` as run, sha256 `8ed93b3238c6b32fe4b3cdcfa8c64efa530050039973b6d77e4cacf7fc5a8a5a`. Request in this checkout: `r9_sdd11.request.json` sha256 `6b120a64e8795a881872c7428182a4b15f45d985738947601e5a73d9c1e925fb`.
- `.include design/rx/netlists/ctle.spice` sha256 `38acd49237c792f3a1df857546548cca05d4ff487048d9a4c2515dd5fa4dcaa8`; `rx_term_pad` inlined from `design/rx/netlists/rx_term_pad.spice` sha256 `ceddb0bcc78445e5c51561c3267d229989b96e643f9084831f2d3e81eba93b10` (working tree).
- Pad model: Cpad_p 26.284768 fF and Cpad_n 26.064676 fF to ground, each pad net's `parasitics.nets[].capacitance_ff` (quasi-static metal to substrate) of `layout/analog/pads/records/2026-12-11-t024451-9d0c761/extract-rx_term_pad.json`. The routed cell has no bondpad. The extraction also lists coupling to VDD and VSS, which the two shunts omit; the clamp diodes are the schematic PDK models (`diodevdd_2kv`, `diodevss_2kv`).
- Resistors: the four `rx_term_pad` resistors are ideal, 50 ohm and 4 ohm, all scaled by `r9_rscale`: -10 % = 0.9, nominal = 1, +10 % = 1.1. One row is one sheet-resistance corner of all four.
- Network per copy: `rx_term_pad` (termination, pad shunts, clamps, 4 ohm series resistors) into the code-0 CTLE with its 80 fF placeholder loads, on vcm = 0.7917 vdd, as `pad_ac.sp`.
- Port copy: 2 x 50 ohm to ground behind 1 mF coupling capacitors, sources +-0.5 V AC, so SDD11 = 2 (v(padp) - v(padn)) - 1 on node `s`. Z copy: a 1 A differential AC current, so the pad differential voltage is |Zdiff| in ohms. AC, 1 MHz to 10 GHz in 1 MHz steps.
- Corner set: 3 HBT/CAP/DIO process legs x 1.08/1.2/1.32 V x -40/27/125 C x 3 resistor rows = 81 corners. Mismatch and Monte Carlo are not run.
- Limit declared in the request: `r9_sdd11_max_to_5g_db` <= -10 dB, the R9 target. The fallback and the stretch are read from the same report in the table below.

## Run
- command: `cd sim/rx && klt sim --backend batch --format json --wait-for-capacity 900 --report-out records/20261213-064209-2404b48-r9-sdd11/r9_sdd11.report.json r9_sdd11.request.json`
- r9_sdd11 exit=0 (3 = the R9 limit failed at a corner; 4 = every corner errored)
- status **pass** (81/81 corners pass, 0 fail, 0 error); backend jobs klt-sim-ce02d9817ba1, klt-sim-5a91d785a991, klt-sim-a3b63f513fe2.

## Result against R9

`max to 5 GHz` is the largest SDD11 from 1 MHz to 5 GHz at a corner; `max to 7.5 GHz` the same to 7.5 GHz. "Worst" is the largest over the corners that ran.

| R9 clause | Limit | Worst | Where | Verdict |
|---|---|---|---|---|
| Termination return loss, target | SDD11 <= -10 dB to 5 GHz | -18.42 dB | hbt_wcs/1.080V/125C, -10 % resistor | met in simulation at 81 of 81 corners |
| Termination return loss, fallback | SDD11 <= -8 dB to 5 GHz | -18.42 dB | hbt_wcs/1.080V/125C, -10 % resistor | met in simulation at 81 of 81 corners |
| Termination return loss, stretch | SDD11 <= -10 dB to 7.5 GHz | -15.29 dB | hbt_wcs/1.080V/125C, +10 % resistor | met in simulation at 81 of 81 corners |
| Termination resistance, target | 100 ohm +-10 % at DC | -10 % 89.927 .. 89.997, nominal 99.910 .. 99.996, +10 % 109.892 .. 109.995 ohm at 1 MHz | all corners | nominal row inside; the +-10 % rows are its edges (below) |
| Termination resistance, fallback | 100 ohm +-15 % at DC | same | all corners | inside at every corner |

Corners that ran: 81 of 81. Every corner carries a value. The request declares the target limit only, so its exit code follows that row. Margin to the target at the worst corner: 8.42 dB.

The resistance clause is read, not graded. The resistors are ideal and the rows are defined as 0.9, 1.0 and 1.1 of 50 ohm, so the -10 % and +10 % rows sit on the target's edges by construction (the hundredths of an ohm away from 90 and 110 are the CTLE input conductance and the pad shunts). Whether a physical termination stays inside the window is a tolerance question (evidence gate G1, issue #240); the PDK sheet-resistance corners are not in this bench.

## By resistor row

Min .. max over the PVT corners of each row, then the typical corner (`hbt_typ/1.200V/27C`).

| Resistor row | SDD11 max to 5 GHz (dB) | SDD11 max to 7.5 GHz (dB) | \|Zdiff\| 1 MHz (ohm) | \|Zdiff\| 0.1 GHz (ohm) | \|Zdiff\| 5 GHz (ohm) | typical: max to 5 GHz (dB) |
|---|---|---|---|---|---|---|
| -10 % | -19.74 .. -18.42 | -17.19 .. -15.63 | 89.927 .. 89.997 | 89.858 .. 89.940 | 86.813 .. 87.536 | -19.18 |
| nominal | -21.04 .. -19.22 | -17.64 .. -15.82 | 99.910 .. 99.996 | 99.824 .. 99.925 | 95.876 .. 96.823 | -20.23 |
| +10 % | -20.01 .. -18.42 | -16.97 .. -15.29 | 109.892 .. 109.995 | 109.787 .. 109.909 | 104.789 .. 105.996 | -19.31 |

## SDD11 by frequency

Min .. max over the PVT corners of each row, in dB.

| Resistor row | 1 MHz | 0.1 GHz | 1 GHz | 2.5 GHz | 5 GHz | 7.5 GHz |
|---|---|---|---|---|---|---|
| -10 % | -25.57 .. -25.51 | -25.51 .. -25.43 | -24.28 .. -23.95 | -22.69 .. -21.98 | -19.74 .. -18.42 | -17.19 .. -15.63 |
| nominal | -88.31 .. -66.95 | -49.45 .. -47.93 | -33.35 .. -31.93 | -26.75 .. -25.00 | -21.04 .. -19.22 | -17.64 .. -15.82 |
| +10 % | -26.53 .. -26.45 | -26.59 .. -26.49 | -26.74 .. -26.41 | -24.21 .. -23.09 | -20.01 .. -18.42 | -16.97 .. -15.29 |

## Why a new deck

`pad_ac.sp` is not extended; it is left as recorded. It drives the pad with an ideal 1 V differential source and reports the current at two frequencies, so it has no port and no reflection coefficient, and giving it one would change a deck that earlier records pin by hash (`20261123-102613-14d2158`, `20261211-053744-d08c0c7-r9-extracted-pad`). `r9_sdd11.sp` carries the same network twice and reads SDD11 and |Zdiff| as node voltages, which a plain `.meas` card can report and grade. The cross-check below is the tie between the two.

## Cross-check with the pad_ac record

`20261211-053744-d08c0c7-r9-extracted-pad/record.md` measured the differential impedance magnitude of the same network as the reciprocal of the reported current under a 1 V differential drive. Here the nominal resistor row reads it as a voltage under a 1 A drive. Largest absolute difference over the 27 corners the two records share:

- 0.1 GHz: largest 0.0005 ohm at `hbt_wcs/1.200V/-40C` over 27 corners.
- 5 GHz: largest 0.0005 ohm at `hbt_wcs/1.200V/125C` over 27 corners.

The pad_ac record's typical values are 99.894 ohm at 0.1 GHz and 96.489 ohm at 5 GHz.

## Per corner

| corner | SDD11 max to 5 GHz (dB) | SDD11 max to 7.5 GHz (dB) | \|Zdiff\| 1 MHz (ohm) | \|Zdiff\| 0.1 GHz (ohm) | \|Zdiff\| 5 GHz (ohm) | status |
|---|---|---|---|---|---|---|
| hbt_bcs/1.080V/-40C/params:r9_rscale=0.9 | -19.33 | -16.66 | 89.997 | 89.940 | 87.484 | pass |
| hbt_bcs/1.080V/-40C/params:r9_rscale=1 | -20.41 | -16.99 | 99.996 | 99.925 | 96.736 | pass |
| hbt_bcs/1.080V/-40C/params:r9_rscale=1.1 | -19.42 | -16.35 | 109.995 | 109.909 | 105.863 | pass |
| hbt_bcs/1.080V/125C/params:r9_rscale=0.9 | -19.03 | -16.31 | 89.983 | 89.928 | 87.302 | pass |
| hbt_bcs/1.080V/125C/params:r9_rscale=1 | -19.99 | -16.58 | 99.979 | 99.911 | 96.497 | pass |
| hbt_bcs/1.080V/125C/params:r9_rscale=1.1 | -19.07 | -15.97 | 109.975 | 109.892 | 105.559 | pass |
| hbt_bcs/1.080V/27C/params:r9_rscale=0.9 | -19.29 | -16.62 | 89.992 | 89.936 | 87.430 | pass |
| hbt_bcs/1.080V/27C/params:r9_rscale=1 | -20.36 | -16.94 | 99.990 | 99.920 | 96.668 | pass |
| hbt_bcs/1.080V/27C/params:r9_rscale=1.1 | -19.39 | -16.31 | 109.988 | 109.903 | 105.781 | pass |
| hbt_bcs/1.200V/-40C/params:r9_rscale=0.9 | -19.64 | -17.05 | 89.995 | 89.938 | 87.534 | pass |
| hbt_bcs/1.200V/-40C/params:r9_rscale=1 | -20.88 | -17.47 | 99.994 | 99.923 | 96.814 | pass |
| hbt_bcs/1.200V/-40C/params:r9_rscale=1.1 | -19.85 | -16.81 | 109.992 | 109.907 | 105.979 | pass |
| hbt_bcs/1.200V/125C/params:r9_rscale=0.9 | -19.09 | -16.40 | 89.980 | 89.926 | 87.301 | pass |
| hbt_bcs/1.200V/125C/params:r9_rscale=1 | -20.09 | -16.69 | 99.975 | 99.908 | 96.500 | pass |
| hbt_bcs/1.200V/125C/params:r9_rscale=1.1 | -19.17 | -16.08 | 109.970 | 109.888 | 105.567 | pass |
| hbt_bcs/1.200V/27C/params:r9_rscale=0.9 | -19.44 | -16.81 | 89.990 | 89.934 | 87.443 | pass |
| hbt_bcs/1.200V/27C/params:r9_rscale=1 | -20.59 | -17.18 | 99.987 | 99.918 | 96.693 | pass |
| hbt_bcs/1.200V/27C/params:r9_rscale=1.1 | -19.60 | -16.54 | 109.984 | 109.900 | 105.821 | pass |
| hbt_bcs/1.320V/-40C/params:r9_rscale=0.9 | -19.74 | -17.19 | 89.994 | 89.937 | 87.536 | pass |
| hbt_bcs/1.320V/-40C/params:r9_rscale=1 | -21.04 | -17.64 | 99.993 | 99.922 | 96.823 | pass |
| hbt_bcs/1.320V/-40C/params:r9_rscale=1.1 | -20.01 | -16.97 | 109.991 | 109.906 | 105.996 | pass |
| hbt_bcs/1.320V/125C/params:r9_rscale=0.9 | -19.07 | -16.37 | 89.977 | 89.923 | 87.269 | pass |
| hbt_bcs/1.320V/125C/params:r9_rscale=1 | -20.06 | -16.67 | 99.971 | 99.905 | 96.459 | pass |
| hbt_bcs/1.320V/125C/params:r9_rscale=1.1 | -19.15 | -16.06 | 109.965 | 109.885 | 105.517 | pass |
| hbt_bcs/1.320V/27C/params:r9_rscale=0.9 | -19.51 | -16.90 | 89.988 | 89.932 | 87.443 | pass |
| hbt_bcs/1.320V/27C/params:r9_rscale=1 | -20.70 | -17.29 | 99.985 | 99.916 | 96.697 | pass |
| hbt_bcs/1.320V/27C/params:r9_rscale=1.1 | -19.71 | -16.65 | 109.982 | 109.898 | 105.831 | pass |
| hbt_typ/1.080V/-40C/params:r9_rscale=0.9 | -19.02 | -16.28 | 89.994 | 89.926 | 87.306 | pass |
| hbt_typ/1.080V/-40C/params:r9_rscale=1 | -19.97 | -16.56 | 99.993 | 99.908 | 96.499 | pass |
| hbt_typ/1.080V/-40C/params:r9_rscale=1.1 | -19.05 | -15.96 | 109.992 | 109.888 | 105.560 | pass |
| hbt_typ/1.080V/125C/params:r9_rscale=0.9 | -18.73 | -15.97 | 89.969 | 89.905 | 87.096 | pass |
| hbt_typ/1.080V/125C/params:r9_rscale=1 | -19.61 | -16.20 | 99.962 | 99.882 | 96.229 | pass |
| hbt_typ/1.080V/125C/params:r9_rscale=1.1 | -18.75 | -15.63 | 109.954 | 109.857 | 105.217 | pass |
| hbt_typ/1.080V/27C/params:r9_rscale=0.9 | -19.00 | -16.28 | 89.985 | 89.918 | 87.262 | pass |
| hbt_typ/1.080V/27C/params:r9_rscale=1 | -19.97 | -16.55 | 99.982 | 99.899 | 96.447 | pass |
| hbt_typ/1.080V/27C/params:r9_rscale=1.1 | -19.06 | -15.96 | 109.978 | 109.877 | 105.497 | pass |
| hbt_typ/1.200V/-40C/params:r9_rscale=0.9 | -19.39 | -16.75 | 89.991 | 89.923 | 87.406 | pass |
| hbt_typ/1.200V/-40C/params:r9_rscale=1 | -20.52 | -17.12 | 99.989 | 99.904 | 96.645 | pass |
| hbt_typ/1.200V/-40C/params:r9_rscale=1.1 | -19.55 | -16.48 | 109.986 | 109.884 | 105.760 | pass |
| hbt_typ/1.200V/125C/params:r9_rscale=0.9 | -18.81 | -16.08 | 89.963 | 89.900 | 87.096 | pass |
| hbt_typ/1.200V/125C/params:r9_rscale=1 | -19.73 | -16.33 | 99.955 | 99.876 | 96.234 | pass |
| hbt_typ/1.200V/125C/params:r9_rscale=1.1 | -18.87 | -15.75 | 109.945 | 109.850 | 105.231 | pass |
| hbt_typ/1.200V/27C/params:r9_rscale=0.9 | -19.18 | -16.51 | 89.981 | 89.915 | 87.288 | pass |
| hbt_typ/1.200V/27C/params:r9_rscale=1 | -20.23 | -16.83 | 99.977 | 99.894 | 96.489 | pass |
| hbt_typ/1.200V/27C/params:r9_rscale=1.1 | -19.31 | -16.22 | 109.972 | 109.872 | 105.561 | pass |
| hbt_typ/1.320V/-40C/params:r9_rscale=0.9 | -19.51 | -16.91 | 89.989 | 89.921 | 87.414 | pass |
| hbt_typ/1.320V/-40C/params:r9_rscale=1 | -20.71 | -17.31 | 99.987 | 99.902 | 96.662 | pass |
| hbt_typ/1.320V/-40C/params:r9_rscale=1.1 | -19.73 | -16.67 | 109.984 | 109.881 | 105.789 | pass |
| hbt_typ/1.320V/125C/params:r9_rscale=0.9 | -18.82 | -16.09 | 89.958 | 89.896 | 87.062 | pass |
| hbt_typ/1.320V/125C/params:r9_rscale=1 | -19.74 | -16.35 | 99.948 | 99.871 | 96.193 | pass |
| hbt_typ/1.320V/125C/params:r9_rscale=1.1 | -18.89 | -15.78 | 109.937 | 109.843 | 105.183 | pass |
| hbt_typ/1.320V/27C/params:r9_rscale=0.9 | -19.26 | -16.61 | 89.978 | 89.912 | 87.287 | pass |
| hbt_typ/1.320V/27C/params:r9_rscale=1 | -20.36 | -16.96 | 99.973 | 99.891 | 96.493 | pass |
| hbt_typ/1.320V/27C/params:r9_rscale=1.1 | -19.42 | -16.34 | 109.967 | 109.868 | 105.572 | pass |
| hbt_wcs/1.080V/-40C/params:r9_rscale=0.9 | -18.68 | -15.90 | 89.991 | 89.910 | 87.082 | pass |
| hbt_wcs/1.080V/-40C/params:r9_rscale=1 | -19.53 | -16.13 | 99.989 | 99.888 | 96.206 | pass |
| hbt_wcs/1.080V/-40C/params:r9_rscale=1.1 | -18.68 | -15.57 | 109.987 | 109.865 | 105.185 | pass |
| hbt_wcs/1.080V/125C/params:r9_rscale=0.9 | -18.42 | -15.63 | 89.948 | 89.874 | 86.841 | pass |
| hbt_wcs/1.080V/125C/params:r9_rscale=1 | -19.22 | -15.82 | 99.935 | 99.845 | 95.898 | pass |
| hbt_wcs/1.080V/125C/params:r9_rscale=1.1 | -18.42 | -15.29 | 109.922 | 109.812 | 104.802 | pass |
| hbt_wcs/1.080V/27C/params:r9_rscale=0.9 | -18.70 | -15.93 | 89.975 | 89.897 | 87.056 | pass |
| hbt_wcs/1.080V/27C/params:r9_rscale=1 | -19.57 | -16.16 | 99.970 | 99.873 | 96.177 | pass |
| hbt_wcs/1.080V/27C/params:r9_rscale=1.1 | -18.72 | -15.59 | 109.963 | 109.846 | 105.153 | pass |
| hbt_wcs/1.200V/-40C/params:r9_rscale=0.9 | -19.13 | -16.45 | 89.984 | 89.904 | 87.254 | pass |
| hbt_wcs/1.200V/-40C/params:r9_rscale=1 | -20.17 | -16.76 | 99.981 | 99.882 | 96.445 | pass |
| hbt_wcs/1.200V/-40C/params:r9_rscale=1.1 | -19.25 | -16.16 | 109.977 | 109.856 | 105.505 | pass |
| hbt_wcs/1.200V/125C/params:r9_rscale=0.9 | -18.53 | -15.77 | 89.937 | 89.865 | 86.841 | pass |
| hbt_wcs/1.200V/125C/params:r9_rscale=1 | -19.38 | -15.99 | 99.922 | 99.834 | 95.907 | pass |
| hbt_wcs/1.200V/125C/params:r9_rscale=1.1 | -18.58 | -15.44 | 109.906 | 109.798 | 104.822 | pass |
| hbt_wcs/1.200V/27C/params:r9_rscale=0.9 | -18.91 | -16.20 | 89.968 | 89.891 | 87.098 | pass |
| hbt_wcs/1.200V/27C/params:r9_rscale=1 | -19.87 | -16.47 | 99.960 | 99.865 | 96.242 | pass |
| hbt_wcs/1.200V/27C/params:r9_rscale=1.1 | -19.01 | -15.89 | 109.952 | 109.836 | 105.248 | pass |
| hbt_wcs/1.320V/-40C/params:r9_rscale=0.9 | -19.27 | -16.62 | 89.981 | 89.902 | 87.269 | pass |
| hbt_wcs/1.320V/-40C/params:r9_rscale=1 | -20.38 | -16.98 | 99.977 | 99.879 | 96.472 | pass |
| hbt_wcs/1.320V/-40C/params:r9_rscale=1.1 | -19.45 | -16.37 | 109.972 | 109.853 | 105.548 | pass |
| hbt_wcs/1.320V/125C/params:r9_rscale=0.9 | -18.57 | -15.83 | 89.927 | 89.858 | 86.813 | pass |
| hbt_wcs/1.320V/125C/params:r9_rscale=1 | -19.45 | -16.06 | 99.910 | 99.824 | 95.876 | pass |
| hbt_wcs/1.320V/125C/params:r9_rscale=1.1 | -18.65 | -15.52 | 109.892 | 109.787 | 104.789 | pass |
| hbt_wcs/1.320V/27C/params:r9_rscale=0.9 | -19.00 | -16.32 | 89.962 | 89.886 | 87.097 | pass |
| hbt_wcs/1.320V/27C/params:r9_rscale=1 | -20.02 | -16.62 | 99.953 | 99.859 | 96.247 | pass |
| hbt_wcs/1.320V/27C/params:r9_rscale=1.1 | -19.15 | -16.04 | 109.944 | 109.829 | 105.262 | pass |

## Failing or erroring corners (kept, not dropped)

- 0 of 81 corners are graded other than `pass`.

27 corners carry an info diagnostic, `dc_homotopy_recovery` (DC operating point recovered via dynamic gmin stepping), at every resistor row of: hbt_bcs/1.080V/125C, hbt_bcs/1.200V/125C, hbt_bcs/1.320V/125C, hbt_typ/1.080V/125C, hbt_typ/1.200V/125C, hbt_typ/1.320V/125C, hbt_wcs/1.080V/125C, hbt_wcs/1.200V/125C, hbt_wcs/1.320V/125C. They still carry a value and are graded.

## What this record does not establish

- A measurement. Every figure is a simulation of schematic devices and a quasi-static extraction.
- The pad as bonded. The model is the routed `rx_term_pad` cell without a bondpad: no bondpad metal, bondwire or package, and the pad-to-rail coupling of the same extraction (11.9 fF and 13.2 fF per leg) is not in the two shunts. The TX pad with its bondpad carries 70.66 fF of metal per leg (DR-012), which is not this cell.
- Any 5 GHz or distributed effect of the pad metal: the shunts are frequency-independent.
- The CTLE input at any peaking code other than 0, or with extracted parasitics.
- A physical termination. The resistors are ideal; the +-10 % rows are the R9 window, not the PDK's sheet-resistance corners (`cornerRES.lib` `res_bcs` and `res_wcs` are -14 % and +14 % on `rsh_rsil`), and mismatch between the two legs is not modelled.
- SDD11 below 1 MHz, and SDC11 / SCD21: only the differential reflection is measured.
- A grade for R9 beyond this model: R9 stays a proposal until the spec is ratified.


## Erratum (2026-12-27, PR #486)

This record describes CTLE SHA-256 `38acd49237c792f3a1df857546548cca05d4ff487048d9a4c2515dd5fa4dcaa8`. The [revised sizing and replay](../20261227-021607-0f02c15-ctle/record.md) cover CTLE `9fea193a9c02793f8bc135c8915b6f1ce672e6378a8690a847739d15165b977a`, including the R9 impedance and return-loss grids, R10 and the combined CH-A response. The results above apply to the earlier circuit.
