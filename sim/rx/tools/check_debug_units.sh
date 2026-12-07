#!/usr/bin/env bash
# Regression check: `gen_requests.py --debug` must produce exactly one unit
# (27 C, nominal supply, one window edge, one MC sample) for every request.
# Expands each request with `klt sim --dry-run`; runs no simulation.
set -euo pipefail
repo=$(cd "$(dirname "$0")/../../.." && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
python3 -I "$repo/sim/rx/tools/gen_requests.py" --debug "$tmp" >/dev/null
bad=0
for r in "$tmp"/*.request.json; do
  n=$(cd "$tmp" && klt sim --backend batch --dry-run --format json "$(basename "$r")" \
        | python3 -I -c 'import sys,json;print(json.load(sys.stdin)["unit_count"])')
  [ "$n" = 1 ] || { echo "FAIL: $(basename "$r") debug units=$n (want 1)" >&2; bad=1; }
done
[ "$bad" = 0 ] && echo "ok: every debug request is one unit"
