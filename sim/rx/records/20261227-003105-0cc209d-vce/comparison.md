# R3 comparison: 20261227-003105-0cc209d-vce against 20261123-202156-f5860fa-vce

Simulated, never measured. Every `_vc_max` / `_vce_max` / `_vbe_rev_max` measurement of `ctle_op`,
`ctle_tran` and `latch_regen`, matched by request, corner and name. Limits (DR-003): collector 1.32 V,
Vce 1.4 V, reverse Vbe 1.0 V.

- Measurements: 42768 new, 43902 previous, 42768 compared.
- Present in only one record: 1134.
- New measurements with no value: 0.
- Over a limit: 0 new, 0 previous; **new violations (over now, not before): 0**.

| request | quantity | limit (V) | previous max (V) | new max (V) @ corner | margin (V) | largest per-measurement increase (V) |
|---|---|---|---|---|---|---|
| ctle_op | vc | 1.32 | 1.0447 | 1.0447 (hbt_wcs/1.080V/-40C, `ctle_c0_xd0_q1_vc_max`) | 0.2753 | +0.0060 (`ctle_c0_xd0_q1_vc_max`, hbt_bcs/1.320V/-40C) |
| ctle_op | vce | 1.4 | 1.0285 | 1.0325 (hbt_wcs/1.080V/-40C, `ctle_c0_xd0_q1_vce_max`) | 0.3675 | +0.0195 (`ctle_c0_xd0_q1_vce_max`, hbt_bcs/1.320V/-40C) |
| ctle_op | vbe_rev | 1.0 | -0.4720 | -0.4696 (hbt_bcs/1.080V/125C, `ctle_c0_xd0_spa2_vbe_rev_max`) | 1.4696 | +0.0033 (`ctle_c0_xd0_qa0_vbe_rev_max`, hbt_bcs/1.320V/27C) |
| ctle_tran | vc | 1.32 | 1.3145 | 1.2967 (hbt_wcs/1.320V/-40C, `ctle_hi_c7_xdh7_q1_vc_max`) | 0.0233 | +0.0421 (`ctle_hi_c0_xdh0_q1_vc_max`, hbt_typ/1.320V/-40C) |
| ctle_tran | vce | 1.4 | 1.3089 | 1.2867 (hbt_wcs/1.320V/-40C, `ctle_hi_c7_xdh7_q1_vce_max`) | 0.1133 | +0.0460 (`ctle_hi_c0_xdh0_q1_vce_max`, hbt_typ/1.320V/-40C) |
| ctle_tran | vbe_rev | 1.0 | -0.3335 | -0.3586 (hbt_bcs/1.080V/125C, `ctle_hi_c5_xdh5_sna2_vbe_rev_max`) | 1.3586 | +0.0222 (`ctle_hi_c7_xdh7_qfa_vbe_rev_max`, hbt_wcs/1.080V/-40C) |
