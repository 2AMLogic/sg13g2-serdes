#!/usr/bin/env bash
# analog-lvs-regen.sh -- per-cell DRC + LVS evidence for the routed analog cells
# (issue #199, first split of #127), written INTO the newest generator record
# for each partition (the record dirs are append-only; this script only adds
# files the generator did not write, and refuses to overwrite existing ones).
#
#   scripts/analog-lvs-regen.sh [rx|tx ...]
#
# With no argument both partitions are processed; naming one or more
# partitions restricts the run to them (a new TX record regenerates TX without
# touching RX, and vice versa). A partition whose newest record already carries
# evidence is validated (scripts/analog-cell-evidence-lib.sh) and SKIPPED,
# never rewritten -- a failed validation is an error, so existing evidence
# stays append-only. Freshly written reports get the SAME verdict (issue #281):
# both paths accept only on the shared verifier's DRC/LVS statuses, power rule
# and hash binding to that record's GDS and the reference, so a first write
# and a rerun over the same files cannot disagree.
#
# For each routed cell in the newest layout/analog/{rx,tx}/records/*/<cell>/
# dir -- ANALOG_CELLS (rx lvl_cml2cmos; tx tx_lvl_cml2cmos and, issue #127,
# ffe_en), both lists in scripts/analog-cell-evidence-lib.sh:
#   drc.request.json + drc.report.json   klt drc --deck sg13g2 on the routed GDS
#   lvs.request.json + lvs.report.json   klt lvs, layout extracted inline from
#                                        the same GDS, reference = the cell's
#                                        standalone subckt (reference.form
#                                        subckt-call), anchor_top_level_pins on
# and, under ANALOG_DRC_CELLS (issue #127: the routed HBT cells), the same two
# reports, gated on DRC alone: no engine at the pin extracts npn13G2, so their
# LVS report is a mismatch by construction and is written for information
# (the record cites what it says), never as a verdict.
#
# The TX requests also fold drawn devices (combine_devices: ng>1 fingers, the
# series resistor) and compare the drawn resistor's W and L
# (compare_parameters), which the default request leaves on topology alone:
# tx_lvl_cml2cmos names its rppd; ffe_en names its rsil, whose 8 drawn series
# segments total 285.696 um against the reference 285.7 um (res_array snaps
# each segment to its grid), so it carries a relative parameter_tolerance of
# 0.00002, just above that shortfall's 0.000014 (5.7 nm on this length); on
# every other compared parameter (MOS W/L, the resistor W) the tolerance is
# far below one grid step, so those stay exact compares.
# Single-unit local run (seconds per cell); exit 1 if the shared verifier
# rejects the evidence (DRC not clean, LVS not `match`, power connectivity
# mismatch, or a hash not bound to that record's GDS / the reference) -- the
# reports are still written so a first mismatch is kept for the record.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=scripts/klt-lib.sh
. "$ROOT/scripts/klt-lib.sh"
# shellcheck source=scripts/analog-cell-evidence-lib.sh
. "$ROOT/scripts/analog-cell-evidence-lib.sh"
klt_env

run_cell() {  # run_cell <lvs|drc> <partition> <cell> <reference-netlist> <lvs-options-json>
  # `lvs|drc` names the verdict the fresh write is held to: the full DRC + LVS
  # one (analog_cell_verify), or DRC alone for a cell no engine extracts.
  local gate="$1" part="$2" cell="$3" ref="$4" options="$5"
  local rec dir drcs lvs_s power
  verify() {
    if [ "$gate" = lvs ]; then
      analog_cell_verify "$ROOT" "$rec" "$cell" "$ref" "analog-lvs-regen"
    else
      analog_drc_verify "$ROOT" "$rec" "$cell" "analog-lvs-regen"
    fi
  }
  rec="$(latest_record_dir "$ROOT/layout/analog/$part/records")"
  [ -n "$rec" ] || { echo "analog-lvs-regen: no $part record (run the $part regen script)" >&2; exit 1; }
  dir="$rec/$cell"
  [ -f "$rec/$cell.gds" ] || { echo "analog-lvs-regen: $rec/$cell.gds missing" >&2; exit 1; }
  if [ -f "$dir/lvs.report.json" ]; then
    # completed record: validate it, leave it untouched
    verify \
      || { echo "analog-lvs-regen: $dir has evidence that fails validation (records are append-only; regenerate into a new record)" >&2; return 1; }
    echo "$cell: evidence already recorded and valid (record ${rec#"$ROOT"/}); skipped"
    return 0
  fi
  mkdir -p "$dir"

  cat >"$dir/drc.request.json" <<EOF
{
  "schema": "klt.drc.request/1",
  "deck": "sg13g2",
  "engine": "curated",
  "file": "../$cell.gds",
  "top": "$cell"
}
EOF
  "${KLT[@]}" drc "$dir/drc.request.json" --format json >"$dir/drc.report.json"

  cat >"$dir/lvs.request.json" <<EOF
{
  "schema": "klt.lvs.request/1",
  "engine": "klayout",
  "layout": {"file": "../$cell.gds", "deck": "sg13g2", "top": "$cell"},
  "reference": {"netlist": "../../../../../../$ref", "top": "$cell", "form": "subckt-call", "deck": "sg13g2"},
  "options": $options
}
EOF
  (cd "$dir" && "${KLT[@]}" lvs lvs.request.json --format json >lvs.report.json)

  drcs="$(jq -r .status "$dir/drc.report.json")"
  lvs_s="$(jq -r .status "$dir/lvs.report.json")"
  power="$(jq -r .power_connectivity.status "$dir/lvs.report.json")"
  if [ "$gate" = lvs ]; then
    echo "$cell: drc=$drcs lvs=$lvs_s power=$power (record ${rec#"$ROOT"/})"
  else
    echo "$cell: drc=$drcs (lvs=$lvs_s, informational: no npn13G2 extraction at this pin) power=$power (record ${rec#"$ROOT"/})"
  fi
  verify || { echo "analog-lvs-regen: $cell evidence fails validation; reports kept for the record" >&2; return 1; }
  return 0
}

rc=0
partitions="$(analog_cell_partitions)"
parts=("$@")
[ "${#parts[@]}" -gt 0 ] || read -ra parts <<<"$partitions"
for p in "${parts[@]}"; do
  case " $partitions " in
    *" $p "*) ;;
    *) echo "usage: analog-lvs-regen.sh [${partitions// /|} ...]" >&2; exit 2 ;;
  esac
  for cell_spec in "${ANALOG_CELLS[@]}"; do
    IFS=$'\t' read -r part cell options <<<"$cell_spec"
    [ "$part" = "$p" ] || continue
    run_cell lvs "$part" "$cell" "$(analog_cell_ref "$part" "$cell")" "$options" || rc=1
  done
  for cell_spec in "${ANALOG_DRC_CELLS[@]}"; do
    IFS=$'\t' read -r part cell options <<<"$cell_spec"
    [ "$part" = "$p" ] || continue
    run_cell drc "$part" "$cell" "$(analog_cell_ref "$part" "$cell")" "$options" || rc=1
  done
done
exit "$rc"
