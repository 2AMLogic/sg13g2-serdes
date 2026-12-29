# R9 RX termination impedance with routed pad capacitance

Across 27 simulated PVT corners, replacing the 50 fF pad shunts increased
the 5 GHz differential impedance by 0.66–0.78 Ω at matched corners. At
0.1 GHz the largest change was 0.001 Ω at the precision of the reported currents.

| Differential impedance magnitude (Ω) | 50 fF on both legs | Extracted RX shunts |
|---|---:|---:|
| 0.1 GHz, min–max | 99.823–99.925 | 99.824–99.925 |
| 0.1 GHz, typical | 99.894 | 99.894 |
| 5 GHz, min–max | 95.113–96.159 | 95.876–96.823 |
| 5 GHz, typical | 95.774 | 96.489 |

Typical is `hbt_typ`, 1.20 V, 27 °C. Both columns use a 1 V differential
AC drive and take the reciprocal of the reported current magnitude. The
50 fF deck rerun reproduced all 54 currents in the prior record. With unequal
shunts the bench uses the half-difference of the two source currents. As a
control, restoring both shunts to 50 fF with this current sense also reproduced
all 54 prior values. [50 fF report](../20261123-102613-14d2158/pad_ac.report.json)
and [extracted-shunt report](pad_ac.report.json).

## Model and limits

`Cpad_p` is 26.284768 fF and `Cpad_n` is 26.064676 fF. Each shunt uses its
own RX net's `parasitics.nets[].capacitance_ff`, the quasi-static metal
capacitance to substrate. The routed RX cell has no bondpads. The bench keeps
the schematic clamp diodes, 50 Ω terminations, 4 Ω series resistors and
code-0 CTLE. The extraction lists coupling to VDD and VSS separately, which
the two substrate shunts omit. The model also omits distributed routing and
package parasitics. [Routed RX extraction](../../../../layout/analog/pads/records/2026-12-11-t024451-9d0c761/extract-rx_term_pad.json).

Both resistors on each leg are ideal, so resistor corners are absent. The
request declares no measurement limits. The two impedance magnitudes leave
the R9 DC and SDD11 requirements ungraded. [R9 limits](../../../../spec/target-spec.md).

## Reproduction

From a provisioned checkout at `d08c0c7`, this command prints the report.

```sh
source scripts/env.sh
cd sim/rx
klt sim --backend local --format json pad_ac.request.json
```

The run used klt 0.9.0, ngspice 47 and the SHA-256-verified IHP Open PDK
v0.3.0 archive. The three ganged HBT/CAP/DIO process corners ran at 1.08,
1.20 and 1.32 V and −40, 27 and 125 °C. All 27 corners completed with zero
errors or diagnostics, exit 0. This host used worktree scratch for temporary
files because its system temporary filesystem was full. The report records the
as-run model-library paths and hashes. [PDK pin](../../../pdk.json) and
[corner request](../../pad_ac.request.json).

## Deck provenance (2026-12-11, issue #143)

The comparison baseline pins `pad_ac.sp` SHA-256
`2ff9f6d608a46fe2726f16d010624de08194b3f018a7dc9e18eb222af152252f`.
Earlier records retain their as-run deck hashes and describe the 50 fF
model. The new report pins the deck at `d08c0c7` to
`220faa1079fa06e0425d5ad78bb216370217a8a9120552826a7f2a44cb2544eb`.

## Erratum (2026-12-27, PR #486)

This record describes CTLE SHA-256 `38acd49237c792f3a1df857546548cca05d4ff487048d9a4c2515dd5fa4dcaa8`. The [revised sizing and replay](../20261227-021607-0f02c15-ctle/record.md) cover CTLE `9fea193a9c02793f8bc135c8915b6f1ce672e6378a8690a847739d15165b977a`, including the R9 impedance and return-loss grids, R10 and the combined CH-A response. The results above apply to the earlier circuit.
