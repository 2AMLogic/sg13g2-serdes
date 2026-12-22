#!/usr/bin/env bash
# check-erc-fresh.sh -- fail when a committed ERC record is stale (T1 item 11).
#
#   scripts/check-erc-fresh.sh [digital|analog] [--rerun]   (default: digital)
#
# digital: the newest layout/digital/erc-records/*/erc.report.json against the
#          newest place-and-route record's GDS.
# analog:  the newest layout/analog/top/erc-records/*/erc.report.json against
#          the GDS layout/analog/top/lvs/top.request.json names, so the ERC
#          record grades the layout the analog LVS comparison grades.
# Exit 0: the report has erc_status clean, it names that GDS and the canonical
#         supply spec, and `klt erc --check` verifies its archived inputs and
#         deck.
# Exit 3: the GDS, supply spec or deck has drifted since the run.
# Exit 1: the record is missing or not clean.
# Cheap mode (default) re-hashes only; --rerun re-runs the ERC and diffs the
# verdict-bearing fields (same flags as erc-regen.sh).
# Like erc-regen.sh this checks nothing under PDK_ROOT: `klt erc` needs no
# PDK file and no openroad.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=scripts/klt-lib.sh
. "$ROOT/scripts/klt-lib.sh"
# shellcheck source=scripts/erc-fresh-lib.sh
. "$ROOT/scripts/erc-fresh-lib.sh"
klt_env

PART=digital RERUN=0
for a in "$@"; do
  case "$a" in
    digital|analog) PART=$a ;;
    --rerun) RERUN=1 ;;
    *) echo "usage: $0 [digital|analog] [--rerun]" >&2; exit 2 ;;
  esac
done
erc_partition "$ROOT" "$PART" || { echo "check-erc-fresh: cannot select the $PART inputs (no record, or an unreadable request)" >&2; exit 1; }
case "$PART" in
  digital) REGEN=scripts/erc-regen.sh DESC="the newest routed GDS" ;;
  analog) REGEN="scripts/erc-regen.sh analog" DESC="the GDS the analog LVS request names" ;;
esac
cd "$ROOT" || exit 1

EREC="$(latest_record_dir "$ERC_RECORDS")"
[ -n "$EREC" ] && [ -f "$EREC/erc.report.json" ] || { echo "check-erc-fresh: no committed $PART record (run $REGEN)" >&2; exit 1; }
erc_check_inputs "$EREC/erc.report.json" "$ERC_GDS" "$ERC_SPEC" "" "$DESC" || exit $?

# Run from the record dir: `klt erc --check` resolves the report's spec path
# against the report, while the GDS is echoed repo-scoped.
args=(--check erc.report.json)
[ "$RERUN" = 1 ] && args+=(--rerun)
(cd "$EREC" && "${KLT[@]}" erc "${args[@]}")
rc=$?
case $rc in
  0) echo "check-erc-fresh: OK -- $EREC matches its inputs" ;;
  3) echo "check-erc-fresh: STALE -- run $REGEN and commit" >&2 ;;
  *) echo "check-erc-fresh: klt erc --check failed (exit $rc)" >&2 ;;
esac
exit $rc
