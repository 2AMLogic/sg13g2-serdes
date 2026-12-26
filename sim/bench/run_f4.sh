#!/usr/bin/env bash
# run_f4.sh -- run the F4 benches (issue #460, EE finding F4 on PR #47) through `klt sim`
# and reserve an append-only record directory for their reports.
#
#   source scripts/env.sh && sim/bench/run_f4.sh
#   uv run --no-project --with "numpy==2.3.4" -- \
#     python -I sim/bench/make_record_f4.py sim/bench/records/<id>   # grade + render record.md
#
# Four requests, submitted to the batch fleet as one `klt sim --batch-set` (all four in
# flight together, one 600 s capacity-wait budget per pass, finished members kept, and the
# refused members re-submitted in up to F4_CAPACITY_RETRIES further passes; default 1):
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
CAPACITY_RETRIES="${F4_CAPACITY_RETRIES:-1}"
[[ "${CAPACITY_RETRIES}" =~ ^[0-9]+$ ]] || { echo "run_f4.sh: F4_CAPACITY_RETRIES must be a whole number (got '${CAPACITY_RETRIES}')" >&2; exit 3; }
"${REPO_DIR}/design/check-netlists.sh" >/dev/null || { echo "run_f4.sh: netlists are stale or missing; run design/check-netlists.sh" >&2; exit 3; }
"${REPO_DIR}/scripts/check-ci.sh" sim-decks || { echo "run_f4.sh: generated simulation decks or requests are stale" >&2; exit 3; }
REQS=(f4_ffe_pulse_typ f4_ffe_pulse_bcs f4_ffe_pulse_wcs f4_ctle_ac_dense)

# Exclusive reservation: a same-second relaunch refuses instead of overwriting
# the saved record (issue #202).
OUT="$(reserve_sim_record_dir "${HERE}/records" "-f4-ffe-ctle")" || exit 3
echo "run_f4.sh: record ${OUT}"
ARGS=()
for req in "${REQS[@]}"; do ARGS+=("${req}.request.json"); done
# klt reopens each request on a capacity retry. Run every attempt from the
# archived inputs, preserving request-relative decks and the CTLE .include.
inputs="${OUT}/inputs"
mkdir -p "${inputs}/sim/bench" "${inputs}/design/rx/netlists"
for req in "${ARGS[@]}"; do cp "${HERE}/${req}" "${inputs}/sim/bench/"; done
cp "${HERE}"/f4_ffe_pulse_{typ,bcs,wcs}.sp "${HERE}/f4_ctle_ac.sp" "${inputs}/sim/bench/"
cp "${REPO_DIR}/design/rx/netlists/ctle.spice" "${inputs}/design/rx/netlists/"

batch_rc=0
( cd "${inputs}/sim/bench" && klt sim --batch-set "${ARGS[@]}" --max-in-flight 4 \
      --wait-for-capacity 600 --capacity-retries "${CAPACITY_RETRIES}" --format json -o ../../../members \
      >"${OUT}/batch-set.json" 2>"${OUT}/batch-set.stderr.txt" ) || batch_rc=$?
printf 'batch-set exit=%s\n' "$batch_rc" | tee "${OUT}/exit-codes.txt"
# Keep klt's member reports at their original paths. Canonicalize only the
# path fields in the envelope; a timed-out member can have a late report on
# disk while its original batch outcome still has report: null.
jq -e --arg out "$OUT" --arg base "records/${OUT##*/}" '
  def portable($path; $archive):
    if [$archive, ("../../../" + $archive), ($out + "/" + $archive), ($base + "/" + $archive),
        ("sim/bench/" + $base + "/" + $archive)] | index($path) != null
    then $archive
    else error("unexpected member report path: " + $path)
    end;
  if ([.requests[].request] | sort) != ($ARGS.positional | sort)
  then error("incomplete batch envelope")
  else
    .requests |= map(
      ("members/" + (.request | sub("\\.request\\.json$"; "")) + "/report.json") as $archive
      | if .report != null then .report = portable(.report; $archive) else . end
      | if has("expected_report") then .expected_report = portable(.expected_report; $archive) else . end
    )
  end
' --args "${ARGS[@]}" <"${OUT}/batch-set.json" >"${OUT}/batch-set.relative.json" || {
  echo "run_f4.sh: cannot archive batch envelope, keeping original files" >&2
  (( batch_rc == 0 )) && exit 1
  exit "$batch_rc"
}
mv "${OUT}/batch-set.relative.json" "${OUT}/batch-set.json" || {
  echo "run_f4.sh: cannot publish portable batch envelope, keeping member reports" >&2
  (( batch_rc == 0 )) && exit 1
  exit "$batch_rc"
}

member_rc=0
for req in "${REQS[@]}"; do
  report="${OUT}/members/${req}/report.json"
  if [[ ! -f "$report" ]]; then
    printf '%s NO REPORT\n' "$req" | tee -a "${OUT}/exit-codes.txt"
    member_rc=1
    continue
  fi
  status=$(jq -er '.status | strings | select(length > 0)' "$report") || {
    echo "run_f4.sh: cannot read report status for $req, keeping members" >&2
    member_rc=1
    continue
  }
  entry=$(jq -c --arg req "${req}.request.json" '.requests[] | select(.request == $req)' "${OUT}/batch-set.json")
  if [[ $(jq -r '.report' <<<"$entry") == null ]]; then
    printf '%s LATE REPORT (%s, pending job identity check)\n' "$req" "$status" | tee -a "${OUT}/exit-codes.txt"
    member_rc=1
  elif [[ $(jq -r '.status' <<<"$entry") != "$status" ]]; then
    printf '%s REPORT STATUS DISAGREES (%s)\n' "$req" "$status" | tee -a "${OUT}/exit-codes.txt"
    member_rc=1
  else
    printf '%s %s\n' "$req" "$status" | tee -a "${OUT}/exit-codes.txt"
    [[ "$status" == pass ]] || member_rc=1
  fi
done
if (( batch_rc != 0 )); then
  exit "$batch_rc"
fi
exit "$member_rc"
