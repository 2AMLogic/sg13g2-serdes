#!/usr/bin/env bash
# lvs-verdict-lib.sh -- the one acceptance rule for a digital-partition LVS
# report (issue #313), shared by the regeneration writer and the freshness
# check, so a report the writer exits 0 on is one the checker accepts too.
# PDK-free: jq.
#
#   lvs_report_verify <lvs.report.json> [tag]
#
# Accepts only when BOTH verdict fields of the klt lvs report are `match`:
#   - .status                     the overall layout-vs-reference comparison;
#   - .power_connectivity.status  VDD/VSS against the expected nets the
#     request declares (layout/digital/lvs.request.json). The digital rule is
#     stricter than the analog cells' (analog-cell-evidence-lib.sh tolerates
#     `unchecked`): the nets are declared, so `unchecked` rejects like
#     `mismatch`.
# Return: 0 verified, 1 the report is missing or either field is not match.
# Diagnostics go to stderr as `<tag>: ...`. The caller decides what else to
# check (the freshness checker adds the reference hash and `klt lvs --check`)
# and keeps the report on disk either way: a rejected comparison is evidence
# for the record.

lvs_report_verify() { # lvs_report_verify <lvs.report.json> [tag]
  local report="$1" tag="${2:-lvs}" status power rc=0
  [ -f "$report" ] || { echo "$tag: no LVS report at $report" >&2; return 1; }
  status="$(jq -r .status "$report")"
  [ "$status" = match ] || { echo "$tag: LVS status is '$status', not match" >&2; rc=1; }
  power="$(jq -r .power_connectivity.status "$report")"
  [ "$power" = match ] || { echo "$tag: power_connectivity.status is '$power', not match" >&2; rc=1; }
  return "$rc"
}
