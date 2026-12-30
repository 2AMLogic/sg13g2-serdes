#!/usr/bin/env bash
# run_rppd_corners.sh -- RX termination rppd resistor-corner run (issue #240,
# R9 gate G1 of #238) through `klt sim`, written as an append-only record.
#
#   source scripts/env.sh && sim/rx/run_rppd_corners.sh
#
# Five requests, one record: the 27-point grid over the RES library corners
# (ganged with the same-index HBT/CAP/DIO sections) and the two p.11 window
# members (sheet AND contact term moved with the width limit, see
# spec/sources/rppd-tolerance-window.md), plus two Monte Carlo requests: local
# mismatch on both window edges and the global res_typ_stat sheet sigma.
# A deterministic high-impedance fault controls both populations. All run on the batch fleet
# (KLT_SIM_BACKEND=batch). This script never falls back to a local grid: a
# failed submit is recorded as-is. Records under sim/rx/records/<id>/ are
# append-only evidence -- never edit or delete an earlier record directory.
# The requests and bench bodies are generated: sim/rx/tools/gen_requests.py.
#
# `run_rppd_corners.sh window` submits only the six p.11 window cases into
# records/<id>-rppd-window/ (issue #345). It does not render: once the source
# note the record hashes is final, run tools/make_record_rppd_window.py <dir>.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "${HERE}/../.." && pwd)"
# shellcheck source=../tools/record-dir.sh
. "${REPO_DIR}/sim/tools/record-dir.sh"
command -v klt >/dev/null 2>&1 || { echo "run_rppd_corners.sh: klt not on PATH" >&2; exit 3; }
[[ -n "${PDK_ROOT:-}" ]] || { echo "run_rppd_corners.sh: PDK_ROOT unset -- 'source scripts/env.sh'" >&2; exit 3; }
"${REPO_DIR}/design/check-netlists.sh" >/dev/null || { echo "run_rppd_corners.sh: netlists are stale or missing; run design/check-netlists.sh" >&2; exit 3; }

suffix=-rppd-corners
wait_s=900
requests=(pad_ac_rppd pad_ac_rppd_p11win pad_ac_rppd_control pad_ac_rppd_mm pad_ac_rppd_stat)
case "${1:-}" in
  "") ;;
  window) suffix=-rppd-window; wait_s=600; requests=(pad_ac_rppd_p11win) ;;
  *) echo "usage: run_rppd_corners.sh [window]" >&2; exit 2 ;;
esac

# Exclusive reservation: a same-second relaunch refuses instead of overwriting
# the saved record (issue #202). The suffix names this run family.
OUT="$(reserve_sim_record_dir "${HERE}/records" "${suffix}")" || exit 3
python3 -I "${HERE}/tools/gen_requests.py" --stage-rppd "${OUT}" || exit 3
if [[ "${suffix}" == -rppd-window ]]; then
  # Keep only the request this run submits in the fresh record directory.
  rm "${OUT}"/pad_ac_rppd{,_control,_mm,_stat}.request.json
fi
rc=0
for req in "${requests[@]}"; do
  echo "run_rppd_corners.sh: klt sim ${req}.request.json"
  # Each job needs its own klt receipt, even when the grade fails (exit 3).
  run_sim_request "${OUT}" "${OUT}" "${req}" \
    klt sim --backend batch --hosts 1 --outdir "${OUT}/${req}" \
    --portable-paths --format json --wait-for-capacity "${wait_s}"
  r=$?
  report="${OUT}/${req}.report.json"
  if [[ -f "${report}" ]]; then
    jq -f "${HERE}/tools/rppd-report-paths.jq" "${report}" > "${report}.tmp" &&
      mv "${report}.tmp" "${report}" || rc=1
  fi
  if [[ "${req}" == pad_ac_rppd_control ]]; then
    # The renderer checks that exit 3 was the seeded 100 MHz failure.
    [[ ${r} -eq 3 ]] || rc=1
  else
    # A completed sweep may contain real out-of-window cases. Keep the grade
    # in the exit log and let the renderer verify and enumerate those cases.
    [[ ${r} -eq 0 || ${r} -eq 3 ]] || rc=1
  fi
done
if [[ "${suffix}" == -rppd-corners ]]; then
  python3 -I "${HERE}/tools/make_record_rppd.py" "${OUT}" || rc=1
fi
exit ${rc}
