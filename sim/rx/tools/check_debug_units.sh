#!/usr/bin/env bash
# Regression check: `gen_requests.py --debug` must produce exactly one unit
# (27 C, nominal supply, one window edge, one MC sample) for every request.
# Expands each request with `klt sim --dry-run`; runs no simulation.
set -euo pipefail
repo=$(cd "$(dirname "$0")/../../.." && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
python3 -I "$repo/sim/rx/tools/gen_requests.py" --debug "$tmp" >/dev/null
check_units() {
  local request=$1 expected=$2 actual
  actual=$(cd "$(dirname "$request")" && klt sim --backend batch --dry-run --format json "$(basename "$request")" |
    jq -er '.unit_count')
  if [[ "$actual" != "$expected" ]]; then
    echo "FAIL: $(basename "$request") expands to $actual units (expected $expected)" >&2
    return 1
  fi
}

for request in "$tmp"/*.request.json; do
  check_units "$request" 1
done
# Merging the RES and MOS generators must preserve each family's normal grid.
while read -r name units; do
  check_units "$repo/sim/rx/$name.request.json" "$units"
done <<'CASES'
lvl_cml2cmos 45
pad_ac_rppd 27
pad_ac_rppd_p11win 6
pad_ac_rppd_mm 200
pad_ac_rppd_stat 100
pad_ac_rppd_control 1
CASES
echo "ok: every debug request is one unit and the normal MOS/RES grids are intact"
