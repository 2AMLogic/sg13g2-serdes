#!/usr/bin/env bash
# run_sizing.sh -- run the RX sizing grids through `klt sim` and write a record.
#
#   source scripts/env.sh && sim/rx/run_sizing.sh [vce]    # the five HBT grids
#   source scripts/env.sh && sim/rx/run_sizing.sh mos      # lvl_cml2cmos (MOS set)
#   source scripts/env.sh && sim/rx/run_sizing.sh r9       # the R9 return loss grid (issue #243)
#   source scripts/env.sh && sim/rx/run_sizing.sh mc       # resistor Monte Carlo pair (uvx, klt 0.10.0)
#   source scripts/env.sh && sim/rx/run_sizing.sh offset   # the latch input-offset population (issue #457)
#
# Each request runs on the batch fleet via `klt sim --backend batch`.
# A failed submission is recorded as-is. Records under sim/rx/records/<id>/ are
# append-only evidence -- never edit or delete an earlier record directory.
# The requests and bench bodies are generated: sim/rx/tools/gen_requests.py.
# `vce`: record id suffixed -vce (the R3 per-device Vce pass of issue #242); the
#        same five HBT requests run.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "${HERE}/../.." && pwd)"
# shellcheck source=../tools/record-dir.sh
. "${REPO_DIR}/sim/tools/record-dir.sh"
command -v klt >/dev/null 2>&1 || { echo "run_sizing.sh: klt not on PATH" >&2; exit 3; }
[[ -n "${PDK_ROOT:-}" ]] || { echo "run_sizing.sh: PDK_ROOT unset -- 'source scripts/env.sh'" >&2; exit 3; }
"${REPO_DIR}/design/check-netlists.sh" >/dev/null || { echo "run_sizing.sh: netlists are stale or missing; run design/check-netlists.sh" >&2; exit 3; }

# `mos`: the lvl_cml2cmos bench (PSP103 via osdi_preload, 45-corner MOS set,
# record id suffixed -mos), issue #241. `r9`: the r9_sdd11 bench (27 PVT points
# x 3 resistor rows, record id suffixed -r9-sdd11), issue #243. `mc`: the
# physical-resistor Monte Carlo pair latch_regen_mc (27 points x 100 samples) and
# ctle_tran_mc (the 1.320 V row x 100 samples), record id suffixed -mc, issue #349.
# `offset`: the latch input-offset population `latch_offset` (4 corners x 32 mismatch draws,
# two threshold searches per draw), its nominal, known-answer and reversed-order controls and
# the HBT mismatch independence probe (record id suffixed -latch-offset), issue
# #457. No argument: the five HBT grids.
SET="${1:-hbt}"
SIM_CLIENT=(klt)
case "${SET}" in
  hbt|vce)
    REQS=(ctle_ac ctle_op ctle_tran pad_ac latch_regen)
    SUFFIX=""
    [[ "${SET}" == "vce" ]] && SUFFIX="-vce"
    RECORD=make_record.py ;;
  mos) REQS=(lvl_cml2cmos); SUFFIX="-mos"; RECORD=make_record_mos.py ;;
  r9) REQS=(r9_sdd11); SUFFIX="-r9-sdd11"; RECORD=make_record_r9.py ;;
  mc)
    command -v uvx >/dev/null || { echo "run_sizing.sh: mc requires uvx to run the pinned batch client" >&2; exit 3; }
    SIM_CLIENT=(uvx --isolated --from klayout-tools==0.10.0 klt)
    REQS=(latch_regen_mc ctle_tran_mc); SUFFIX="-mc"; RECORD=make_record_mc.py ;;
  offset) REQS=(latch_offset latch_offset_nom latch_offset_ka latch_offset_rev latch_offset_nom_rev hbt_mismatch_indep); SUFFIX="-latch-offset"; RECORD=make_record_offset.py ;;
  *) echo "run_sizing.sh: unknown set '${SET}' (hbt|vce|mos|r9|mc|offset)" >&2; exit 2 ;;
esac

# Exclusive reservation: a same-second relaunch refuses instead of overwriting
# the saved record (issue #202).
OUT="$(reserve_sim_record_dir "${HERE}/records" "${SUFFIX}")" || exit 3
# Submit the archived inputs. A later render must describe the same latch,
# decks and search requests even when the checkout has moved on.
request_dir="${HERE}"
if [[ "${SET}" == offset ]]; then
  request_dir="${OUT}/inputs"
  python3 -I "${HERE}/tools/gen_requests.py" --stage-offset "${request_dir}" || exit 3
fi
rc=0
for req in "${REQS[@]}"; do
  echo "run_sizing.sh: ${SIM_CLIENT[*]} sim ${req}.request.json"
  run_sim_request "${request_dir}" "${OUT}" "${req}" \
    "${SIM_CLIENT[@]}" sim --backend batch --format json --wait-for-capacity 900
  r=$?
  [[ ${r} -eq 0 ]] || rc=1
done
python3 -I "${HERE}/tools/${RECORD}" "${OUT}" || rc=1
exit ${rc}
