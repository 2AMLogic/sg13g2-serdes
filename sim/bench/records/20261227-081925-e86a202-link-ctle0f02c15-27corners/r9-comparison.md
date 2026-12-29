# R9 pad benches across the CTLE re-size: pre-#475 records against the revised circuit

**Simulated, never measured.** Same decks, same corners, same PDK; only the included `design/rx/netlists/ctle.spice` differs between the two columns. |Zdiff| is the reciprocal of the reported differential current under the 1 V AC drive (`pad_ac`); SDD11 is from the 100 ohm differential port with the four ideal pad resistors scaled by the row (`r9_sdd11`). The R9 target of -10 dB through 5 GHz is the PROPOSED row, not ratified.

- Decks: `sim/rx/pad_ac.sp` sha256 `220faa1079fa06e0425d5ad78bb216370217a8a9120552826a7f2a44cb2544eb`; `sim/rx/r9_sdd11.sp` sha256 `8ed93b3238c6b32fe4b3cdcfa8c64efa530050039973b6d77e4cacf7fc5a8a5a`.
- CTLE include sha256: 38acd49237c792f3a1df857546548cca05d4ff487048d9a4c2515dd5fa4dcaa8 (pre-#475 records) -> 9fea193a9c02793f8bc135c8915b6f1ce672e6378a8690a847739d15165b977a (revised).
- `pad_ac`, |Zdiff| at 5 GHz over 27 corners: 95.876-96.823 ohm -> 93.906-94.742 ohm; the revised minimum is hbt_wcs/1.320V/27C and the revised maximum hbt_bcs/1.080V/-40C.
- `r9_sdd11`, cases inside the -10 dB target through 5 GHz: 81/81 -> 81/81; worst -18.424 dB (hbt_wcs/1.080V/125C/params:r9_rscale=0.9) -> -18.089 dB (hbt_wcs/1.080V/125C/params:r9_rscale=0.9).

## pad_ac: |Zdiff| in ohm, pre-#475 -> revised

| corner | 0.1 GHz | 5 GHz |
|---|---|---|
| hbt_bcs/1.080V/-40C | 99.925 -> 99.989 | 96.735 -> 94.742 |
| hbt_bcs/1.080V/125C | 99.911 -> 99.976 | 96.497 -> 94.557 |
| hbt_bcs/1.080V/27C | 99.920 -> 99.984 | 96.668 -> 94.558 |
| hbt_bcs/1.200V/-40C | 99.923 -> 99.987 | 96.815 -> 94.464 |
| hbt_bcs/1.200V/125C | 99.908 -> 99.974 | 96.500 -> 94.530 |
| hbt_bcs/1.200V/27C | 99.918 -> 99.982 | 96.693 -> 94.438 |
| hbt_bcs/1.320V/-40C | 99.922 -> 99.986 | 96.823 -> 94.382 |
| hbt_bcs/1.320V/125C | 99.905 -> 99.972 | 96.459 -> 94.555 |
| hbt_bcs/1.320V/27C | 99.916 -> 99.981 | 96.697 -> 94.396 |
| hbt_typ/1.080V/-40C | 99.908 -> 99.984 | 96.500 -> 94.532 |
| hbt_typ/1.080V/125C | 99.882 -> 99.962 | 96.229 -> 94.315 |
| hbt_typ/1.080V/27C | 99.899 -> 99.976 | 96.447 -> 94.336 |
| hbt_typ/1.200V/-40C | 99.904 -> 99.982 | 96.645 -> 94.239 |
| hbt_typ/1.200V/125C | 99.876 -> 99.957 | 96.233 -> 94.275 |
| hbt_typ/1.200V/27C | 99.894 -> 99.973 | 96.489 -> 94.200 |
| hbt_typ/1.320V/-40C | 99.902 -> 99.980 | 96.661 -> 94.144 |
| hbt_typ/1.320V/125C | 99.871 -> 99.954 | 96.194 -> 94.283 |
| hbt_typ/1.320V/27C | 99.891 -> 99.970 | 96.493 -> 94.149 |
| hbt_wcs/1.080V/-40C | 99.888 -> 99.979 | 96.207 -> 94.325 |
| hbt_wcs/1.080V/125C | 99.844 -> 99.940 | 95.898 -> 94.060 |
| hbt_wcs/1.080V/27C | 99.873 -> 99.964 | 96.177 -> 94.122 |
| hbt_wcs/1.200V/-40C | 99.882 -> 99.974 | 96.445 -> 94.033 |
| hbt_wcs/1.200V/125C | 99.833 -> 99.932 | 95.907 -> 94.004 |
| hbt_wcs/1.200V/27C | 99.865 -> 99.958 | 96.242 -> 93.970 |
| hbt_wcs/1.320V/-40C | 99.878 -> 99.971 | 96.472 -> 93.926 |
| hbt_wcs/1.320V/125C | 99.824 -> 99.925 | 95.876 -> 93.987 |
| hbt_wcs/1.320V/27C | 99.859 -> 99.954 | 96.247 -> 93.906 |

## r9_sdd11: worst SDD11 through 5 GHz in dB, pre-#475 -> revised

| corner and resistor row | max SDD11 to 5 GHz | SDD11 at 5 GHz |
|---|---|---|
| hbt_bcs/1.080V/-40C/params:r9_rscale=0.9 | -19.334 -> -18.763 | -19.334 -> -18.763 |
| hbt_bcs/1.080V/-40C/params:r9_rscale=1 | -20.406 -> -20.047 | -20.406 -> -20.047 |
| hbt_bcs/1.080V/-40C/params:r9_rscale=1.1 | -19.422 -> -19.486 | -19.422 -> -19.486 |
| hbt_bcs/1.080V/125C/params:r9_rscale=0.9 | -19.026 -> -18.506 | -19.026 -> -18.506 |
| hbt_bcs/1.080V/125C/params:r9_rscale=1 | -19.990 -> -19.673 | -19.990 -> -19.673 |
| hbt_bcs/1.080V/125C/params:r9_rscale=1.1 | -19.070 -> -19.131 | -19.070 -> -19.131 |
| hbt_bcs/1.080V/27C/params:r9_rscale=0.9 | -19.291 -> -18.662 | -19.291 -> -18.662 |
| hbt_bcs/1.080V/27C/params:r9_rscale=1 | -20.358 -> -19.929 | -20.358 -> -19.929 |
| hbt_bcs/1.080V/27C/params:r9_rscale=1.1 | -19.390 -> -19.401 | -19.390 -> -19.401 |
| hbt_bcs/1.200V/-40C/params:r9_rscale=0.9 | -19.641 -> -18.836 | -19.641 -> -18.836 |
| hbt_bcs/1.200V/-40C/params:r9_rscale=1 | -20.881 -> -20.250 | -20.881 -> -20.250 |
| hbt_bcs/1.200V/-40C/params:r9_rscale=1.1 | -19.855 -> -19.762 | -19.855 -> -19.762 |
| hbt_bcs/1.200V/125C/params:r9_rscale=0.9 | -19.091 -> -18.537 | -19.091 -> -18.537 |
| hbt_bcs/1.200V/125C/params:r9_rscale=1 | -20.090 -> -19.731 | -20.090 -> -19.731 |
| hbt_bcs/1.200V/125C/params:r9_rscale=1.1 | -19.166 -> -19.198 | -19.166 -> -19.198 |
| hbt_bcs/1.200V/27C/params:r9_rscale=0.9 | -19.439 -> -18.706 | -19.439 -> -18.706 |
| hbt_bcs/1.200V/27C/params:r9_rscale=1 | -20.588 -> -20.037 | -20.588 -> -20.037 |
| hbt_bcs/1.200V/27C/params:r9_rscale=1.1 | -19.604 -> -19.541 | -19.604 -> -19.541 |
| hbt_bcs/1.320V/-40C/params:r9_rscale=0.9 | -19.741 -> -18.865 | -19.741 -> -18.865 |
| hbt_bcs/1.320V/-40C/params:r9_rscale=1 | -21.044 -> -20.323 | -21.044 -> -20.323 |
| hbt_bcs/1.320V/-40C/params:r9_rscale=1.1 | -20.006 -> -19.860 | -20.006 -> -19.860 |
| hbt_bcs/1.320V/125C/params:r9_rscale=0.9 | -19.067 -> -18.535 | -19.067 -> -18.535 |
| hbt_bcs/1.320V/125C/params:r9_rscale=1 | -20.063 -> -19.721 | -20.063 -> -19.721 |
| hbt_bcs/1.320V/125C/params:r9_rscale=1.1 | -19.148 -> -19.182 | -19.148 -> -19.182 |
| hbt_bcs/1.320V/27C/params:r9_rscale=0.9 | -19.506 -> -18.733 | -19.506 -> -18.733 |
| hbt_bcs/1.320V/27C/params:r9_rscale=1 | -20.697 -> -20.094 | -20.697 -> -20.094 |
| hbt_bcs/1.320V/27C/params:r9_rscale=1.1 | -19.707 -> -19.612 | -19.707 -> -19.612 |
| hbt_typ/1.080V/-40C/params:r9_rscale=0.9 | -19.017 -> -18.553 | -19.017 -> -18.553 |
| hbt_typ/1.080V/-40C/params:r9_rscale=1 | -19.974 -> -19.756 | -19.974 -> -19.756 |
| hbt_typ/1.080V/-40C/params:r9_rscale=1.1 | -19.054 -> -19.224 | -19.054 -> -19.224 |
| hbt_typ/1.080V/125C/params:r9_rscale=0.9 | -18.731 -> -18.302 | -18.731 -> -18.302 |
| hbt_typ/1.080V/125C/params:r9_rscale=1 | -19.606 -> -19.405 | -19.606 -> -19.405 |
| hbt_typ/1.080V/125C/params:r9_rscale=1.1 | -18.746 -> -18.895 | -18.746 -> -18.895 |
| hbt_typ/1.080V/27C/params:r9_rscale=0.9 | -19.002 -> -18.470 | -19.002 -> -18.470 |
| hbt_typ/1.080V/27C/params:r9_rscale=1 | -19.966 -> -19.671 | -19.966 -> -19.671 |
| hbt_typ/1.080V/27C/params:r9_rscale=1.1 | -19.057 -> -19.174 | -19.057 -> -19.174 |
| hbt_typ/1.200V/-40C/params:r9_rscale=0.9 | -19.391 -> -18.666 | -19.391 -> -18.666 |
| hbt_typ/1.200V/-40C/params:r9_rscale=1 | -20.525 -> -20.023 | -20.525 -> -20.023 |
| hbt_typ/1.200V/-40C/params:r9_rscale=1.1 | -19.555 -> -19.571 | -19.555 -> -19.571 |
| hbt_typ/1.200V/125C/params:r9_rscale=0.9 | -18.814 -> -18.337 | -18.814 -> -18.337 |
| hbt_typ/1.200V/125C/params:r9_rscale=1 | -19.730 -> -19.470 | -19.730 -> -19.470 |
| hbt_typ/1.200V/125C/params:r9_rscale=1.1 | -18.867 -> -18.972 | -18.867 -> -18.972 |
| hbt_typ/1.200V/27C/params:r9_rscale=0.9 | -19.179 -> -18.528 | -19.179 -> -18.528 |
| hbt_typ/1.200V/27C/params:r9_rscale=1 | -20.232 -> -19.803 | -20.232 -> -19.803 |
| hbt_typ/1.200V/27C/params:r9_rscale=1.1 | -19.305 -> -19.343 | -19.305 -> -19.343 |
| hbt_typ/1.320V/-40C/params:r9_rscale=0.9 | -19.508 -> -18.702 | -19.508 -> -18.702 |
| hbt_typ/1.320V/-40C/params:r9_rscale=1 | -20.711 -> -20.111 | -20.711 -> -20.111 |
| hbt_typ/1.320V/-40C/params:r9_rscale=1.1 | -19.728 -> -19.687 | -19.728 -> -19.687 |
| hbt_typ/1.320V/125C/params:r9_rscale=0.9 | -18.816 -> -18.330 | -18.816 -> -18.330 |
| hbt_typ/1.320V/125C/params:r9_rscale=1 | -19.745 -> -19.457 | -19.745 -> -19.457 |
| hbt_typ/1.320V/125C/params:r9_rscale=1.1 | -18.889 -> -18.957 | -18.889 -> -18.957 |
| hbt_typ/1.320V/27C/params:r9_rscale=0.9 | -19.258 -> -18.558 | -19.258 -> -18.558 |
| hbt_typ/1.320V/27C/params:r9_rscale=1 | -20.355 -> -19.867 | -20.355 -> -19.867 |
| hbt_typ/1.320V/27C/params:r9_rscale=1.1 | -19.424 -> -19.423 | -19.424 -> -19.423 |
| hbt_wcs/1.080V/-40C/params:r9_rscale=0.9 | -18.678 -> -18.329 | -18.678 -> -18.329 |
| hbt_wcs/1.080V/-40C/params:r9_rscale=1 | -19.531 -> -19.445 | -19.531 -> -19.445 |
| hbt_wcs/1.080V/-40C/params:r9_rscale=1.1 | -18.677 -> -18.937 | -18.677 -> -18.937 |
| hbt_wcs/1.080V/125C/params:r9_rscale=0.9 | -18.424 -> -18.089 | -18.424 -> -18.089 |
| hbt_wcs/1.080V/125C/params:r9_rscale=1 | -19.222 -> -19.126 | -19.222 -> -19.126 |
| hbt_wcs/1.080V/125C/params:r9_rscale=1.1 | -18.425 -> -18.645 | -18.425 -> -18.645 |
| hbt_wcs/1.080V/27C/params:r9_rscale=0.9 | -18.697 -> -18.269 | -18.697 -> -18.269 |
| hbt_wcs/1.080V/27C/params:r9_rscale=1 | -19.565 -> -19.398 | -19.565 -> -19.398 |
| hbt_wcs/1.080V/27C/params:r9_rscale=1.1 | -18.716 -> -18.925 | -18.716 -> -18.925 |
| hbt_wcs/1.200V/-40C/params:r9_rscale=0.9 | -19.130 -> -18.493 | -19.130 -> -18.493 |
| hbt_wcs/1.200V/-40C/params:r9_rscale=1 | -20.167 -> -19.788 | -20.167 -> -19.788 |
| hbt_wcs/1.200V/-40C/params:r9_rscale=1.1 | -19.252 -> -19.362 | -19.252 -> -19.362 |
| hbt_wcs/1.200V/125C/params:r9_rscale=0.9 | -18.530 -> -18.128 | -18.530 -> -18.128 |
| hbt_wcs/1.200V/125C/params:r9_rscale=1 | -19.378 -> -19.201 | -19.378 -> -19.201 |
| hbt_wcs/1.200V/125C/params:r9_rscale=1.1 | -18.578 -> -18.737 | -18.578 -> -18.737 |
| hbt_wcs/1.200V/27C/params:r9_rscale=0.9 | -18.909 -> -18.345 | -18.909 -> -18.345 |
| hbt_wcs/1.200V/27C/params:r9_rscale=1 | -19.875 -> -19.559 | -19.875 -> -19.559 |
| hbt_wcs/1.200V/27C/params:r9_rscale=1.1 | -19.007 -> -19.128 | -19.007 -> -19.128 |
| hbt_wcs/1.320V/-40C/params:r9_rscale=0.9 | -19.269 -> -18.539 | -19.269 -> -18.539 |
| hbt_wcs/1.320V/-40C/params:r9_rscale=1 | -20.380 -> -19.894 | -20.380 -> -19.894 |
| hbt_wcs/1.320V/-40C/params:r9_rscale=1.1 | -19.452 -> -19.500 | -19.452 -> -19.500 |
| hbt_wcs/1.320V/125C/params:r9_rscale=0.9 | -18.572 -> -18.125 | -18.572 -> -18.125 |
| hbt_wcs/1.320V/125C/params:r9_rscale=1 | -19.449 -> -19.200 | -19.449 -> -19.200 |
| hbt_wcs/1.320V/125C/params:r9_rscale=1.1 | -18.654 -> -18.738 | -18.654 -> -18.738 |
| hbt_wcs/1.320V/27C/params:r9_rscale=0.9 | -19.002 -> -18.380 | -19.002 -> -18.380 |
| hbt_wcs/1.320V/27C/params:r9_rscale=1 | -20.019 -> -19.632 | -20.019 -> -19.632 |
| hbt_wcs/1.320V/27C/params:r9_rscale=1.1 | -19.148 -> -19.220 | -19.148 -> -19.220 |
| **all cases inside -10 dB** | **81/81 -> 81/81** | |
