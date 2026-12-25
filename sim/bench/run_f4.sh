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
# A refused or failed member is recorded as-is (NO REPORT in exit-codes.txt, the set envelope
# in batch-set.json). Records under sim/bench/records/ are append-only evidence -- never edit
# or delete an earlier record directory.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "${HERE}/../.." && pwd)"
# shellcheck source=../tools/record-dir.sh
. "${REPO_DIR}/sim/tools/record-dir.sh"
command -v klt >/dev/null 2>&1 || { echo "run_f4.sh: klt not on PATH" >&2; exit 3; }
[[ -n "${PDK_ROOT:-}" ]] || { echo "run_f4.sh: PDK_ROOT unset -- 'source scripts/env.sh'" >&2; exit 3; }
"${REPO_DIR}/design/check-netlists.sh" >/dev/null || { echo "run_f4.sh: netlists are stale or missing; run design/check-netlists.sh" >&2; exit 3; }
REQS=(f4_ffe_pulse_typ f4_ffe_pulse_bcs f4_ffe_pulse_wcs f4_ctle_ac_dense)

# Exclusive reservation: a same-second relaunch refuses instead of overwriting
# the saved record (issue #202).
OUT="$(reserve_sim_record_dir "${HERE}/records" "-f4-ffe-ctle")" || exit 3
echo "run_f4.sh: record ${OUT}"
ARGS=()
for req in "${REQS[@]}"; do ARGS+=("${req}.request.json"); done
( cd "${HERE}" && klt sim --batch-set "${ARGS[@]}" --max-in-flight 4 \
      --wait-for-capacity 600 --capacity-retries 1 --format json -o "${OUT}/members" \
      >"${OUT}/batch-set.json" 2>"${OUT}/batch-set.stderr.txt" )
echo "batch-set exit=$?" | tee -a "${OUT}/exit-codes.txt"
for req in "${REQS[@]}"; do
  if [[ -f "${OUT}/members/${req}/report.json" ]]; then
    cp "${OUT}/members/${req}/report.json" "${OUT}/${req}.report.json"
    echo "${req} $(jq -r '.status' "${OUT}/${req}.report.json")" | tee -a "${OUT}/exit-codes.txt"
  else
    echo "${req} NO REPORT" | tee -a "${OUT}/exit-codes.txt"
  fi
done
rm -r "${OUT}/members"
grep -q "NO REPORT" "${OUT}/exit-codes.txt" && exit 1
exit 0
