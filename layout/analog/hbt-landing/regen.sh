#!/usr/bin/env bash
# Re-run the npn13G2 terminal-landing probe into a new dated, append-only record.
#   source scripts/env.sh; layout/analog/hbt-landing/regen.sh [<sha>]
# Needs the repo-local .venv (scripts/setup-env.sh): its python (klayout.db)
# and its pinned klt, the version the record's reports then name.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
# shellcheck source=scripts/klt-lib.sh
. "$repo/scripts/klt-lib.sh"
py="$repo/.venv/bin/python"
klt="$repo/.venv/bin/klt"
if [ ! -x "$py" ] || [ ! -x "$klt" ]; then
  echo "regen.sh: $klt missing; run scripts/setup-env.sh first" >&2
  exit 3
fi
[ -n "${PDK_ROOT:-}" ] || { echo "regen.sh: PDK_ROOT unset; source scripts/env.sh first" >&2; exit 3; }
sha="${1:-$(git -C "$here" rev-parse --short HEAD)}"
out="$here/records/$(date -u +%F-t%H%M%S)-$sha"
reserve_record_dir "$out" "regen.sh" 2
klt_dir="$(dirname "$klt")"
export PATH="$klt_dir:$PATH"
for mode in plain stubs; do
  "$py" -I "$here/probe_hbt_landing.py" "$out/$mode" "$mode"
  # klt drc exits 3 on a layout with violations; the report is the record either way
  rc=0
  (cd "$out/$mode" && klt drc drc.request.json --format json > drc.report.json) || rc=$?
  [ "$rc" -le 3 ] || exit "$rc"
done
"$py" -I "$here/probe_hbt_landing.py" --summary "$out" > /dev/null
"$py" -I "$repo/layout/analog/layout_common.py" "$out" "$PDK_ROOT"
echo "wrote $out"
