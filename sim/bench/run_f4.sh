#!/usr/bin/env bash
# run_f4.sh -- run the F4 benches (issue #460, EE finding F4 on PR #47) through `klt sim`
# and reserve an append-only record directory for their reports.
#
#   source scripts/env.sh && sim/bench/run_f4.sh
#   uv run --no-project --with "numpy==2.3.4" -- \
#     python -I sim/bench/make_record_f4.py sim/bench/records/<id>   # grade + render record.md
#
# Four requests, submitted to the batch fleet as one `klt sim --batch-set` (all four in
# flight together, one capacity-wait budget per pass, one re-submit pass after a refusal):
#   f4_ffe_pulse_{typ,bcs,wcs}   the loaded TX driver's single-bit response, four FFE codes each
#   f4_ctle_ac_dense             sim/rx/ctle_ac.sp (verbatim copy) at a dense frequency list
# The record preserves reports and the aggregate batch exit. Paths in the saved batch envelope
# are relative to its record directory. Records under sim/bench/records/ are append-only evidence.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "${HERE}/../.." && pwd)"
# shellcheck source=../tools/record-dir.sh
. "${REPO_DIR}/sim/tools/record-dir.sh"
command -v klt >/dev/null 2>&1 || { echo "run_f4.sh: klt not on PATH" >&2; exit 3; }
[[ -n "${PDK_ROOT:-}" ]] || { echo "run_f4.sh: PDK_ROOT unset -- 'source scripts/env.sh'" >&2; exit 3; }
"${REPO_DIR}/design/check-netlists.sh" >/dev/null || { echo "run_f4.sh: netlists are stale or missing; run design/check-netlists.sh" >&2; exit 3; }
"${REPO_DIR}/scripts/check-ci.sh" sim-decks || { echo "run_f4.sh: generated simulation decks or requests are stale" >&2; exit 3; }
REQS=(f4_ffe_pulse_typ f4_ffe_pulse_bcs f4_ffe_pulse_wcs f4_ctle_ac_dense)

# Exclusive reservation: a same-second relaunch refuses instead of overwriting
# the saved record (issue #202).
OUT="$(reserve_sim_record_dir "${HERE}/records" "-f4-ffe-ctle")" || exit 3
echo "run_f4.sh: record ${OUT}"
ARGS=()
for req in "${REQS[@]}"; do ARGS+=("${req}.request.json"); done
batch_rc=0
( cd "${HERE}" && klt sim --batch-set "${ARGS[@]}" --max-in-flight 4 \
      --wait-for-capacity 600 --capacity-retries 1 --format json -o "${OUT}/members" \
      >"${OUT}/batch-set.json" 2>"${OUT}/batch-set.stderr.txt" ) || batch_rc=$?
printf 'batch-set exit=%s\n' "$batch_rc" | tee "${OUT}/exit-codes.txt"
collected=()
member_rc=0
for req in "${REQS[@]}"; do
  report="${OUT}/members/${req}/report.json"
  if [[ ! -f "$report" ]]; then
    printf '%s NO REPORT\n' "$req" | tee -a "${OUT}/exit-codes.txt"
    member_rc=1
    continue
  fi
  status=$(jq -er '.status | strings | select(length > 0)' "$report") || {
    echo "run_f4.sh: cannot read report status for $req, keeping members" >&2; exit 1;
  }
  cp "$report" "${OUT}/${req}.report.json"
  collected+=("${req}.request.json")
  printf '%s %s\n' "$req" "$status" | tee -a "${OUT}/exit-codes.txt"
  [[ "$status" == pass ]] || member_rc=1
done

# Keep the original envelope and member directory until every copy and the
# portable envelope are in place. The renderer reads the flat report names.
jq -e '
  .requests |= map(
    .request as $request
    | ($request | sub("\\.request\\.json$"; ".report.json")) as $archive
    | if ($ARGS.positional | index($request)) != null then .report = $archive
      elif .report != null then error("could not collect report for " + $request)
      else . end
    | if has("expected_report") then .expected_report = $archive else . end
  )
' --args "${collected[@]}" <"${OUT}/batch-set.json" >"${OUT}/batch-set.relative.json" || {
  echo "run_f4.sh: cannot archive batch envelope, keeping original files" >&2
  (( batch_rc == 0 )) && exit 1
  exit "$batch_rc"
}
mv "${OUT}/batch-set.relative.json" "${OUT}/batch-set.json"
if [[ -d "${OUT}/members" ]]; then
  rm -r "${OUT}/members"
fi
if (( batch_rc != 0 )); then
  exit "$batch_rc"
fi
exit "$member_rc"
