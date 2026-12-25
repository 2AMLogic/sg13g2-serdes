#!/usr/bin/env bash
# run_f4.sh -- run the F4 benches (issue #460, EE finding F4 on PR #47) through `klt sim`
# and reserve an append-only record directory for their reports.
#
#   source scripts/env.sh && sim/bench/run_f4.sh
#   python3 -I sim/bench/make_record_f4.py sim/bench/records/<id>     # grade + render record.md
#
# Four requests, each on the batch fleet via `klt sim --backend batch`:
#   f4_ffe_pulse_{typ,bcs,wcs}   the loaded TX driver's single-bit response, four FFE codes each
#   f4_ctle_ac_dense             sim/rx/ctle_ac.sp (verbatim copy) at a dense frequency list
# A failed submission is recorded as-is. Records under sim/bench/records/ are append-only
# evidence -- never edit or delete an earlier record directory.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "${HERE}/../.." && pwd)"
# shellcheck source=../tools/record-dir.sh
. "${REPO_DIR}/sim/tools/record-dir.sh"
command -v klt >/dev/null 2>&1 || { echo "run_f4.sh: klt not on PATH" >&2; exit 3; }
[[ -n "${PDK_ROOT:-}" ]] || { echo "run_f4.sh: PDK_ROOT unset -- 'source scripts/env.sh'" >&2; exit 3; }
"${REPO_DIR}/design/check-netlists.sh" >/dev/null || { echo "run_f4.sh: netlists are stale or missing; run design/check-netlists.sh" >&2; exit 3; }

# Exclusive reservation: a same-second relaunch refuses instead of overwriting
# the saved record (issue #202).
OUT="$(reserve_sim_record_dir "${HERE}/records" "-f4-ffe-ctle")" || exit 3
echo "run_f4.sh: record ${OUT}"
rc=0
for req in f4_ffe_pulse_typ f4_ffe_pulse_bcs f4_ffe_pulse_wcs f4_ctle_ac_dense; do
  echo "run_f4.sh: klt sim ${req}.request.json"
  ( cd "${HERE}" && klt sim --backend batch --format json --wait-for-capacity 600 \
      --report-out "${OUT}/${req}.report.json" "${req}.request.json" \
      >/dev/null 2>"${OUT}/${req}.stderr.txt" )
  r=$?
  echo "${req} exit=${r}" | tee -a "${OUT}/exit-codes.txt"
  [[ ${r} -eq 0 ]] || rc=1
done
exit ${rc}
