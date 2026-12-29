# RX latch mismatch-disabled control, 2026-12-19

One simulated point at the latch R3 binding corner, `hbt_bcs/1.320 V/125 °C`.
The [Monte Carlo campaign](../20261215-165326-365d48c-mc/record.md) recorded
3 of 100 samples above 1.320 V, with a maximum of 1.32030 V and a mean of 1.318415 V.

| Measurement | Mismatch-disabled control |
| --- | ---: |
| `qn` peak (`latch_xl_qs1_vc_max`) | 1.31841 V |
| `qp` peak (`latch_xl_qs2_vc_max`) | 1.31672 V |
| Latch input common mode at 2 ns | 0.682117 V |

The control's `qn` peak is 1.59 mV below the R3 ceiling and agrees with the
campaign mean to the control's reported precision. Compared with the previously
recorded ideal-resistor peak of 1.31076 V, the physical-resistor control raises
the peak by about 7.65 mV even with local resistor mismatch disabled. The
control uses ngspice defaults and the campaign's 0.1 ps maximum timestep.
The mismatch-enabled campaign's recorded R3 FAIL still applies.

## Reproduce

Use ngspice 47, the [pinned IHP PDK v0.3.0](../../../pdk.json) and its
`r3_cmc.osdi` model (SHA-256
`4fead17bc2e9cbfe3df6f106e9dbd6f2cdcd48c002af9c56c2ca0b0712fce350`).
The control keeps the physical devices, the HBT, capacitor and diode sections,
and the original stimuli and measurements from `latch_regen_mc`.
The plain `res_bcs` section keeps the same corner parameters and includes
`resistors_mod.lib`, which disables local mismatch with `sw_mman=0`.

From the repository root with `PDK_ROOT` set, run:

```bash
control_dir=$(mktemp -d)
tar xzf sim/rx/records/20261215-165326-365d48c-mc/inputs.tar.gz \
  -C "$control_dir" --strip-components=2 sim/rx/latch_regen_mc.{sp,request.json}
jq '
  del(.monte_carlo, .batch)
  | .corners.process |= map(select(.name == "hbt_bcs"))
  | (.corners.process[].sections[] | select(.section == "res_bcs_mismatch") | .section) = "res_bcs"
  | .corners.temperature_c = [125]
  | .corners.supply_v.vdd = [1.32]
' "$control_dir/latch_regen_mc.request.json" >"$control_dir/latch_regen_control.request.json"
(
  cd "$control_dir"
  PDK=ihp-sg13g2 uvx --from klayout-tools==0.10.0 klt sim --backend local --format json \
    --report-out latch_regen_control.report.json latch_regen_control.request.json
)
```

The [raw report](latch_regen_control.report.json.gz) records one completed corner
and a DC operating point recovered by dynamic gmin stepping.

## Erratum (2026-12-29, issue #349, PR #424)

The command above uses the archived latch deck. Its SHA-256 is
`6d4b1f346797f970a4826a3d93c9c6c35862f910ef774dd47de2f180e27d94de`, as in the raw control report.
At `a4743560` the live `sim/rx/latch_regen_mc.sp` has SHA-256
`d6df130362d489c31346972f139e280b479ab3cde5ed677dc9b4ffbed84130a2` and a revised CTLE input network.
The +7.65 mV comparison describes the original decks’ whole-run maxima.
