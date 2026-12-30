# Analog supply connectivity with the merged TX mux

`scripts/erc-regen.sh analog` ran the [specification](erc.spec.json) on
the [routed assembly](../../records/2026-12-29-t234107-b3c69323/record.md) named by
the strict LVS request. The [report](erc.report.json) gives `erc_status: clean`,
zero findings, one island each for vdd and vss and two tie checks.
The command exited 4 with four undeclared layers. The spec declares no
net roles. The check covers structural supply connectivity. IR drop,
electromigration and the December 22 ERC negative controls were not run
on this assembly.
