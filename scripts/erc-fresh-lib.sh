# shellcheck shell=bash
# Shared PDK-free ERC checks and input selection (T1 item 11). Needs klt-lib.sh
# for latest_record_dir. Call the checks from the repository root with
# repo-relative paths.
#
#   erc_partition <repo-root> <digital|analog>   sets ERC_SPEC ERC_RECORDS
#                                                 ERC_GDS ERC_TOP
#   erc_check_inputs <report> <gds> <top> [spec] [tag] [gds-description]
#   erc_check_hash <file> <expected> [prefix]
#
# erc_partition: a partition's inputs, each relative to <repo-root>.
#   ERC_SPEC    the canonical supply spec, layout/erc/<partition>.erc.json
#   ERC_RECORDS the append-only record root its runs are written to
#   ERC_GDS     the GDS an ERC run grades
#   ERC_TOP     its top cell
# digital reads the newest place-and-route record (the GDS its report wrote
# under hdl_toplevel). analog reads layout/analog/top/lvs/top.request.json: the
# ERC run grades the layout the analog LVS comparison grades, so both halves of
# item 11 cite one layout hash. The request's layout.file is resolved against
# the request's own directory and normalised to a repo-relative path, the form
# `klt erc` echoes as file.path (scope repo). Returns 1 when the partition's
# record or request cannot be read, 2 for an unknown partition.
erc_partition() {
  local root=$1 req rec top
  # shellcheck disable=SC2034 # ERC_* are consumed by the sourcing callers
  case "$2" in
    digital)
      top="$(jq -r .hdl_toplevel "$root/layout/digital/place-and-route.request.json")" || return 1
      rec="$(latest_record_dir "$root/layout/digital/records")"
      [ -n "$rec" ] || return 1
      ERC_SPEC=layout/erc/digital.erc.json
      ERC_RECORDS=layout/digital/erc-records
      ERC_TOP=$top
      ERC_GDS="${rec#"$root"/}/$top.gds" ;;
    analog)
      req="$root/layout/analog/top/lvs/top.request.json"
      ERC_SPEC=layout/erc/analog.erc.json
      ERC_RECORDS=layout/analog/top/erc-records
      ERC_TOP="$(jq -er '.layout.top | strings | select(length > 0)' "$req")" || return 1
      ERC_GDS="$(python3 -I - "$root" "$(dirname "$req")" "$(jq -r .layout.file "$req")" <<'PY'
import os
import sys

root, base, rel = sys.argv[1:4]
print(os.path.relpath(os.path.normpath(os.path.join(base, rel)), root))
PY
)" || return 1 ;;
    *) echo "erc_partition: unknown partition '$2' (digital or analog)" >&2; return 2 ;;
  esac
}

# erc_check_hash <file> <expected> [prefix] -- sha256 of <file> against the
# sha256: value a report recorded.
erc_check_hash() {
  local file=$1 expected=$2 tag=${3:-} digest pfx
  pfx=${tag:+$tag: }
  if ! digest=$(sha256sum < "$file") || [[ "sha256:${digest%% *}" != "$expected" ]]; then
    echo "${pfx}ERC input drift: $file does not match the recorded hash $expected" >&2
    return 3
  fi
}

# The clean report must grade <top> in <gds> using the canonical <spec>
# (default: the digital supply spec). The GDS, spec and archived spec copy
# must still match the recorded hashes. An optional <tag> prefixes every
# diagnostic; <gds-description> names <gds> in the path diagnostic.
erc_check_inputs() {
  local report=$1 gds=$2 top=$3 spec=${4:-layout/erc/digital.erc.json} tag=${5:-} desc=${6:-the newest routed GDS}
  local pfx=${tag:+$tag: } gds_hash spec_hash
  if ! jq -e '.erc_status == "clean"' "$report" >/dev/null; then
    echo "${pfx}ERC report $report must have erc_status clean" >&2
    return 1
  fi
  if ! jq -e --arg gds "$gds" '.file.scope == "repo" and .file.path == $gds' "$report" >/dev/null; then
    echo "${pfx}ERC input drift: $report must name $desc at $gds" >&2
    return 3
  fi
  if ! jq -e --arg top "$top" '.top == $top' "$report" >/dev/null; then
    echo "${pfx}ERC input drift: $report must name top cell $top" >&2
    return 3
  fi
  if ! jq -e '.spec == "erc.spec.json"' "$report" >/dev/null; then
    echo "${pfx}ERC input drift: $report must name the archived erc.spec.json" >&2
    return 3
  fi
  gds_hash=$(jq -er '.provenance.input.content_hash' "$report") || return 1
  spec_hash=$(jq -er '.provenance.spec.content_hash' "$report") || return 1
  erc_check_hash "$gds" "$gds_hash" "$tag" || return $?
  erc_check_hash "$spec" "$spec_hash" "$tag" || return $?
  erc_check_hash "${report%/*}/erc.spec.json" "$spec_hash" "$tag"
}
