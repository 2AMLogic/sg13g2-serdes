#!/usr/bin/env bash
# Re-run the TX core cell generator into a new dated, append-only record.
#   source scripts/env.sh && layout/analog/tx/scripts/tx-core-regen.sh [outdir]
# Default outdir: layout/analog/tx/records/<date>-t<HHMMSS>-<short sha>/ (refuses to
# overwrite). The UTC time infix keeps generation order == name order, which is how
# latest_record_dir picks the newest record (a bare <date>-<sha> can sort below an
# older same-day record, and "t" sorts above any hex sha).
set -euo pipefail
R="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"
# shellcheck source=scripts/klt-lib.sh
. "${R}/scripts/klt-lib.sh"
OUT="${1:-${R}/layout/analog/tx/records/$(date -u +%F-t%H%M%S)-$(git -C "${R}" rev-parse --short HEAD)}"
reserve_record_dir "${OUT}" "tx-core-regen" 2
"${R}/.venv/bin/python" -I "${R}/layout/analog/tx/gen_tx_core.py" "${R}/design/tx/netlists/tx_top.spice" "${OUT}" --klt "${R}/.venv/bin/klt"
echo "wrote ${OUT}"
