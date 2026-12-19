#!/usr/bin/env bash
# Re-run the RX core analog layout generator into a new dated, append-only record.
#   . scripts/env.sh; export PDK_ROOT PDK; layout/analog/rx/regen.sh [<sha>]
# Default name: records/<date>-t<HHMMSS>-<short sha>/ (refuses to overwrite). The
# UTC time infix keeps generation order == name order, which is how
# latest_record_dir picks the newest record (a bare <date>-<sha> can sort below
# an older same-day record, and "t" sorts above any hex sha).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
py="$repo/.venv/bin/python"
[ -x "$py" ] || { echo "regen.sh: $py missing; run scripts/setup-env.sh first" >&2; exit 3; }
sha="${1:-$(git -C "$here" rev-parse --short HEAD)}"
out="$here/records/$(date -u +%F-t%H%M%S)-$sha"
# shellcheck source=scripts/klt-lib.sh
. "$repo/scripts/klt-lib.sh"
reserve_record_dir "$out" "regen.sh" 2
exec "$py" -I "$here/gen_rx_cells.py" "$out"
