#!/usr/bin/env bash
# analog-cell-evidence-lib.sh -- shared by the analog LVS generator and its
# freshness checks. PDK-free: jq + sha256sum.
#
#   analog_cell_verify <repo-root> <record-dir> <cell> <reference-netlist> [tag]
#   analog_drc_verify <repo-root> <record-dir> <cell> [tag]
#   analog_cell_ref <partition> <cell>
#   analog_cell_partitions
#
# ANALOG_CELLS is the routed-cell list, defined once (issue #342) for all three
# callers -- scripts/analog-lvs-regen.sh (the evidence),
# scripts/check-analog-lvs-fresh.sh (the local gate) and scripts/check-ci.sh
# fresh (CI). Each entry is <partition><TAB><cell><TAB><the cell's LVS request
# options>. The list is explicit and never read from the records on disk, so a
# cell whose evidence is missing fails the checks instead of leaving them; every
# reference netlist is design/<partition>/netlists/<cell>.spice (analog_cell_ref).
#
# ANALOG_DRC_CELLS is the same for the routed HBT cells (issue #127: tx bias,
# predriver, driver_ffe, mux2to1_cml; rx ctle, latch_cml, clk_buf_quad): the same
# entry shape, and analog_drc_verify instead of the LVS verdict, because `klt
# lvs` at the pinned engine extracts no npn13G2 (layout/analog/hbt-recognition)
# -- their LVS run is a mismatch by construction. It is still written into the
# record, for information, and the cell moves to ANALOG_CELLS once an engine
# extracts the device.
#
# analog_cell_verify: the caller selects the newest generator record once.
# Check the evidence in that directory, even if a newer record appears during
# generation or checking:
#   - <rec>/<cell>.gds exists (the routed GDS the generator wrote);
#   - <rec>/<cell>/drc.report.json: status clean, and its
#     .provenance.input.content_hash == sha256 of <rec>/<cell>.gds;
#   - <rec>/<cell>/lvs.report.json: status match, .environment.layout_sha256
#     == sha256 of <rec>/<cell>.gds, .environment.reference_sha256 == sha256 of
#     the standalone reference subcircuit netlist, .power_connectivity.status
#     not mismatch (the one verdict for fresh and stored reports alike,
#     issue #281).
# analog_drc_verify: the first two bullets alone.
# Return: 0 verified, 3 stale (no record or missing evidence for the cell),
# 1 evidence present but not clean / not a match / power connectivity
# mismatch / bound to other inputs.
# Errors go to stderr as `::error file=...::<tag>: ...` annotations.

analog_drc_verify() {
  local root="$1" rec="$2" cell="$3" tag="${4:-analog}"
  local drc gds want got rc=0
  [ -n "$rec" ] || { echo "::error::$tag: no generator record for $cell" >&2; return 3; }
  rec=${rec#"$root"/}
  gds="$root/$rec/$cell.gds"
  drc="$root/$rec/$cell/drc.report.json"
  [ -f "$gds" ] || { echo "::error file=$rec::$tag: record has no $cell.gds" >&2; return 3; }
  [ -f "$drc" ] || { echo "::error file=$rec::$tag: STALE -- record has no $cell DRC evidence (run scripts/analog-lvs-regen.sh)" >&2; return 3; }
  want=$(sha256sum "$gds" | awk '{print $1}')
  [ "$(jq -r .status "$drc")" = clean ] \
    || { echo "::error file=$rec/$cell/drc.report.json::$tag: DRC status is not clean" >&2; rc=1; }
  got=$(jq -r '.provenance.input.content_hash // empty' "$drc")
  [ "${got#sha256:}" = "$want" ] \
    || { echo "::error file=$rec/$cell/drc.report.json::$tag: DRC input hash '${got}' is not $rec/$cell.gds (sha256:$want)" >&2; rc=1; }
  return "$rc"
}

analog_cell_verify() {
  local root="$1" rec="$2" cell="$3" ref="$4" tag="${5:-analog}"
  local lvs gds want got rc=0
  analog_drc_verify "$root" "$rec" "$cell" "$tag" || rc=$?
  [ "$rc" -ne 3 ] || return 3
  rec=${rec#"$root"/}
  gds="$root/$rec/$cell.gds"
  lvs="$root/$rec/$cell/lvs.report.json"
  [ -f "$lvs" ] || { echo "::error file=$rec::$tag: STALE -- record has no $cell LVS evidence (run scripts/analog-lvs-regen.sh)" >&2; return 3; }
  [ "$(jq -r .status "$lvs")" = match ] \
    || { echo "::error file=$rec/$cell/lvs.report.json::$tag: LVS status is not match" >&2; rc=1; }
  [ "$(jq -r '.power_connectivity.status // empty' "$lvs")" != mismatch ] \
    || { echo "::error file=$rec/$cell/lvs.report.json::$tag: power connectivity status is mismatch" >&2; rc=1; }
  got=$(jq -r '.environment.layout_sha256 // empty' "$lvs")
  want=$(sha256sum "$gds" | awk '{print $1}')
  [ "$got" = "$want" ] \
    || { echo "::error file=$rec/$cell/lvs.report.json::$tag: LVS layout hash '${got}' is not $rec/$cell.gds ($want)" >&2; rc=1; }
  want=$(sha256sum "$root/$ref" 2>/dev/null | awk '{print $1}')
  got=$(jq -r '.environment.reference_sha256 // empty' "$lvs")
  { [ -n "$want" ] && [ "$got" = "$want" ]; } \
    || { echo "::error file=$rec/$cell/lvs.report.json::$tag: LVS reference hash '${got}' is not $ref ($want)" >&2; rc=1; }
  return "$rc"
}

ANALOG_CELLS=(
  $'rx\tlvl_cml2cmos\t{"anchor_top_level_pins": true, "combine_devices": false}'
  $'tx\ttx_lvl_cml2cmos\t{"anchor_top_level_pins": true, "combine_devices": true, "compare_parameters": {"rppd": ["W", "L"]}}'
  # Eight 35.715 um sections total 285.720 um against the 285.700 um reference.
  $'tx\tffe_en\t{"anchor_top_level_pins": true, "combine_devices": true, "compare_parameters": {"rsil": ["W", "L"]}, "parameter_tolerance": 0.000071}'
)

ANALOG_DRC_CELLS=(
  $'tx\tbias\t{"anchor_top_level_pins": true, "combine_devices": true, "compare_parameters": {"rsil": ["W", "L"]}}'
  $'tx\tpredriver\t{"anchor_top_level_pins": true, "combine_devices": true, "compare_parameters": {"rsil": ["W", "L"]}}'
  $'tx\tdriver_ffe\t{"anchor_top_level_pins": true, "combine_devices": true, "compare_parameters": {"rsil": ["W", "L"]}}'
  $'tx\tmux2to1_cml\t{"anchor_top_level_pins": true, "combine_devices": true, "compare_parameters": {"rsil": ["W", "L"]}}'
  $'rx\tctle\t{"anchor_top_level_pins": true, "combine_devices": true}'
  $'rx\tlatch_cml\t{"anchor_top_level_pins": true, "combine_devices": true}'
  $'rx\tclk_buf_quad\t{"anchor_top_level_pins": true, "combine_devices": true}'
)

analog_cell_ref() {  # analog_cell_ref <partition> <cell> -- the standalone reference netlist, repo-relative
  echo "design/$1/netlists/$2.spice"
}

analog_cell_partitions() {  # analog_cell_partitions -- the partitions holding routed cells, each once, in list order
  local spec part out=""
  for spec in "${ANALOG_CELLS[@]}" "${ANALOG_DRC_CELLS[@]}"; do
    part=${spec%%$'\t'*}
    case " $out " in *" $part "*) ;; *) out="${out:+$out }$part" ;; esac
  done
  echo "$out"
}
