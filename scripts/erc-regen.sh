#!/usr/bin/env bash
# erc-regen.sh -- klt erc supply-spec run and a NEW dated, append-only record
# (T1 item 11). Earlier records are never edited or removed.
#
#   scripts/erc-regen.sh [digital|analog]      (default: digital)
#
# Input:  digital -- the newest layout/digital/records/*/ place-and-route
#           record (routed GDS) and layout/erc/digital.erc.json (the supply
#           spec); records go to layout/digital/erc-records/ (11.digital).
#         analog -- the GDS and top cell that layout/analog/top/lvs/
#           top.request.json names, so the ERC run grades the same layout as
#           the analog LVS comparison, and layout/erc/analog.erc.json; records
#           go to layout/analog/top/erc-records/ (11.analog).
#         The selection is scripts/erc-fresh-lib.sh (erc_partition), shared
#         with the freshness gates.
# Steps:  klt erc --validate-spec on the spec, then klt erc --findings-only
#         --omit-antenna-tables --deck sg13g2 run from the new record dir, so
#         the spec copy committed beside the report is the document klt
#         signoff re-reads (the report records "erc.spec.json", resolved
#         relative to the report, per docs/cli/signoff.md item 11).
# Output: <records>/<date>-t<HHMMSS>-<sha>/{erc.report.json,erc.spec.json};
#         write record.md alongside. The antenna half is skipped on purpose
#         (findings-only): item 11 grades the connectivity rules, not the
#         antenna ratios, and the per-gate accumulation dominates runtime on a
#         dense layout (docs/cli/erc.md, #2219); --omit-antenna-tables keeps
#         the committed report small. Exit 1 if erc_status is not clean; the
#         report is still written so a first failure is kept. Single-unit
#         local run: about one minute measured on the digital partition, a
#         few seconds on the analog top (one process, never fanned out as a
#         grid). No PDK install and no openroad are needed: like every
#         klt-lib.sh caller this checks only the tools it actually runs, and
#         `klt erc` runs neither.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=scripts/klt-lib.sh
. "$ROOT/scripts/klt-lib.sh"
klt_env
# shellcheck source=scripts/erc-fresh-lib.sh
. "$ROOT/scripts/erc-fresh-lib.sh"

PART="${1:-digital}"
case "$PART" in
  digital) MISSING="no place-and-route record (run scripts/pnr-regen.sh)" ;;
  analog) MISSING="cannot read layout/analog/top/lvs/top.request.json" ;;
  *) echo "usage: $0 [digital|analog]" >&2; exit 2 ;;
esac
erc_partition "$ROOT" "$PART" || { echo "erc-regen: $MISSING" >&2; exit 1; }
[ -f "$ROOT/$ERC_GDS" ] || { echo "erc-regen: $ERC_GDS missing" >&2; exit 1; }
[ -f "$ROOT/$ERC_SPEC" ] || { echo "erc-regen: $ERC_SPEC missing" >&2; exit 1; }

"${KLT[@]}" erc --validate-spec "$ROOT/$ERC_SPEC" --format json >/dev/null

SHA="$(git -C "$ROOT" rev-parse --short=7 HEAD)"
DEST="$ROOT/$ERC_RECORDS/$(date -u +%Y-%m-%d-t%H%M%S)-$SHA"
reserve_record_dir "$DEST" "erc-regen" || exit 1
cp -p "$ROOT/$ERC_SPEC" "$DEST/erc.spec.json"

rc=0
(cd "$DEST" && "${KLT[@]}" erc "$ROOT/$ERC_GDS" erc.spec.json --top "$ERC_TOP" \
    --deck sg13g2 --findings-only --omit-antenna-tables --format json \
    > erc.report.json) || rc=$?
jq . "$DEST/erc.report.json" >"$DEST/erc.report.json.tmp" && mv "$DEST/erc.report.json.tmp" "$DEST/erc.report.json"
echo "wrote ${DEST#"$ROOT"/} (klt erc exit $rc)"
jq -r '"  erc_status \(.erc_status)  findings \(.erc_findings | length)  islands \([.nets[] | "\(.name)=\(.matched_islands)"] | join(" "))  ties checked \(.erc_coverage.checked | map(select(startswith("erc.missing_tie"))) | length) skipped \(.erc_coverage.skipped | length) inapplicable \(.erc_coverage.inapplicable | length)  undeclared_layers \(.erc_coverage.layers_in_stream_without_declaration | length)"' "$DEST/erc.report.json"
[ "$(jq -r .erc_status "$DEST/erc.report.json")" = clean ] || exit 1
case "$PART" in
  digital) echo "next: write record.md, then scripts/check-erc-fresh.sh" ;;
  analog) echo "next: write record.md, then scripts/check-erc-fresh.sh analog" ;;
esac
