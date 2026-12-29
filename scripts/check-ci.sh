#!/usr/bin/env bash
# The CI gate. .github/workflows/ci.yml and package.json (check:ci, test, lint)
# both run this script, so local and CI checks cannot diverge.
#   scripts/check-ci.sh [json|links|decisions|fresh|sim-decks|harness|signoff|all]   (default: all)
#   scripts/check-ci.sh --regen    re-attest items 1, 9 and 10, refresh their manifest
#                                  content_hash pins, regenerate the committed signoff record
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
# shellcheck source=scripts/erc-fresh-lib.sh
. scripts/erc-fresh-lib.sh
# shellcheck source=scripts/analog-cell-evidence-lib.sh
. scripts/analog-cell-evidence-lib.sh
# shellcheck source=scripts/klt-lib.sh
. scripts/klt-lib.sh
# Existing attestation envelopes and their replays use the generation toolchain.
KLT_VERSION=$(jq -r '.klt_install // empty' layout/toolchain.json)
KLT_VERSION=${KLT_VERSION#klayout-tools==}
[ -n "$KLT_VERSION" ] \
  || { echo "::error file=layout/toolchain.json::klt_install missing or empty" >&2; exit 1; }
SIGNOFF_KLT=$(jq -er '.klt_signoff_install | select(test("^klayout-tools==[0-9]"))' layout/toolchain.json) || exit 1

MANIFEST=manifests/sg13g2-serdes.json
TIERS=manifests/design-evidence-tiers.md
RECORD=manifests/sg13g2-serdes.signoff.json
ITEM10_INVENTORY=manifests/evidence/item10.inventory.json
ITEM10_ENVELOPE=manifests/evidence/item10.json
ITEM9_INVENTORY=verification/testbench-inventory.json
ITEM9_ENVELOPE=manifests/evidence/item9.json
ITEM1_INVENTORY=design/inventory.item1.json
ITEM1_ENVELOPE=manifests/evidence/item1.json

klt_signoff() {
  uvx --from "$SIGNOFF_KLT" klt signoff \
    --manifest "$MANIFEST" --tiers-doc "$TIERS" --format json
}

# refresh_pin <t1-item-id> <envelope> -- rewrite evidence[<id>].content_hash in
# $MANIFEST to the value the grader hash_checks it against.
#
# That value is the envelope's own provenance.input.content_hash, which is NOT
# always the sha256 of the envelope's `source` file: for an inventory that
# declares `sources` (item 1 does), klt 0.9.0 renders a multi-input provenance
# whose content_hash is an aggregate over every declared path. Reading the pin
# back out of the envelope therefore keeps items 1, 9 and 10 on one code path
# and cannot go stale when an inventory gains or loses entries.
refresh_pin() {
  local id=$1 envelope=$2 want tmp
  want=$(jq -er '.provenance.input.content_hash' "$envelope") || {
    echo "::error file=$envelope::no provenance.input.content_hash to pin" >&2; return 1; }
  jq -e --arg id "$id" '(.evidence // {}) | has($id)' "$MANIFEST" >/dev/null || {
    echo "::error file=$MANIFEST::no evidence[\"$id\"] entry to pin" >&2; return 1; }
  tmp=$(mktemp)
  if jq --arg id "$id" --arg h "$want" '.evidence[$id].content_hash = $h' "$MANIFEST" > "$tmp"; then
    mv "$tmp" "$MANIFEST"
  else
    rm -f "$tmp"; echo "::error file=$MANIFEST::could not rewrite evidence[\"$id\"].content_hash" >&2; return 1
  fi
}

check_json() {
  local rc=0 f n=0
  while IFS= read -r f; do
    n=$((n + 1))
    jq empty "$f" 2>/dev/null || { echo "::error file=$f::invalid JSON"; rc=1; }
  done < <(git ls-files 'sim/*.json' 'sim/**/*.json' 'manifests/*.json' 'verification/*.json' \
             reuse.lock.json layout/toolchain.json 2>/dev/null | sort -u)
  echo "json: validated $n file(s)"
  return $rc
}

check_links() {
  local rc=0 file link target list
  for file in "$@"; do
    [ -f "$file" ] || { echo "::error file=$file::missing, its relative links were not checked"; rc=1; continue; }
    while IFS= read -r link; do
      target=${link%%#*}
      [ -z "$target" ] && continue
      [ -e "$(dirname "$file")/$target" ] || { echo "::error file=$file::broken relative link: $link"; rc=1; }
    done < <(grep -oE '\]\([^)]+\)' "$file" | sed -E 's/^\]\((.*)\)$/\1/' \
               | grep -vE '^(https?:|mailto:|#)')
    list="${list:+$list, }$file"
  done
  echo "links: $list relative links checked"
  return $rc
}

# dr_number <record> -- print the DR number a record's basename carries
# (spec/decisions/DR-005-digital-timing-budget.md -> DR-005); exit 1 when the
# basename is not DR-NNN-<slug>.md. The number is the permanent ID a record
# is cited by (spec/decisions/TEMPLATE.md), so a record whose number cannot be
# read fails the gate instead of slipping past the uniqueness check below.
dr_number() {
  local base
  base=$(basename "$1")
  [[ $base =~ ^(DR-[0-9]{3})-.+\.md$ ]] || return 1
  printf '%s\n' "${BASH_REMATCH[1]}"
}

# dr_cap <DR-NNN> -- how many records may carry one number. One, except for
# the two numbers that were already doubled on main before this check existed:
# DR-005 and DR-011, recorded under "Two numbers are each carried by two
# different records" in spec/README.md. An append-only record is never
# renumbered, so each pair stays; the cap is the count today, and a third
# DR-005 or DR-011 fails like any other collision (issue #327).
dr_cap() {
  case $1 in DR-005|DR-011) echo 2 ;; *) echo 1 ;; esac
}

check_decisions() {
  local rc=0 f n=0 num cap u=0 list i
  local -a nums=() paths=() carriers=()
  while IFS= read -r f; do
    n=$((n + 1))
    grep -qF "$(basename "$f")" spec/README.md || {
      echo "::error file=spec/README.md::$f is not listed in the decision index"; rc=1; }
    if num=$(dr_number "$f"); then
      nums+=("$num") paths+=("$f")
    else
      echo "::error file=$f::basename is not DR-NNN-<slug>.md, so the record carries no DR number"; rc=1
    fi
  done < <(git ls-files 'spec/decisions/DR-*.md')
  [ "$n" -gt 0 ] || { echo "::error file=scripts/check-ci.sh::no spec/decisions/DR-*.md records matched - the decision-index gate did not run"; rc=1; }
  # One number, one record: the index row cannot tell two records apart, only
  # the files can. Every record carrying a colliding number is named.
  if [ "${#nums[@]}" -gt 0 ]; then
    while IFS= read -r num; do
      u=$((u + 1))
      carriers=()
      for i in "${!nums[@]}"; do
        [ "${nums[$i]}" = "$num" ] && carriers+=("${paths[$i]}")
      done
      cap=$(dr_cap "$num")
      if [ "${#carriers[@]}" -gt "$cap" ]; then
        list=$(printf '%s, ' "${carriers[@]}"); list=${list%, }
        echo "::error file=${carriers[0]}::$num is carried by ${#carriers[@]} record(s), $cap allowed: $list"
        rc=1
      fi
    done < <(printf '%s\n' "${nums[@]}" | sort -u)
  fi
  echo "decisions: $n record(s) checked against spec/README.md, $u unique DR number(s)"
  return $rc
}

check_harness() {
  local bench_install
  bench_install=$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["bench_install"])' \
                    layout/toolchain.json) || {
    echo "::error file=layout/toolchain.json::cannot read bench_install" >&2; return 1; }
  [[ -n "${bench_install}" ]] || {
    echo "::error file=layout/toolchain.json::bench_install is empty" >&2; return 1; }
  echo "harness: sim/bench/test_link_bench.py under ${bench_install}"
  uv run --no-project --with "${bench_install}" -- \
    python -I sim/bench/test_link_bench.py || {
    echo "::error file=sim/bench/test_link_bench.py::bench self-test failed" >&2; return 1; }
  echo "harness: sim/bench/test_make_record_f4.py under ${bench_install}"
  uv run --no-project --with "${bench_install}" -- \
    python -I sim/bench/test_make_record_f4.py || {
    echo "::error file=sim/bench/test_make_record_f4.py::F4 record rendering failed" >&2; return 1; }
  echo "harness: sim/bench/test_run_f4.py"
  uv run --no-project --with "${bench_install}" --with "klayout-tools==${KLT_VERSION}" -- \
    python -I sim/bench/test_run_f4.py || {
    echo "::error file=sim/bench/test_run_f4.py::F4 report collection failed" >&2; return 1; }
  echo "harness: sim/bench/test_compose_f4.py"
  uv run --no-project --with "${bench_install}" -- \
    python -I sim/bench/test_compose_f4.py || {
    echo "::error file=sim/bench/test_compose_f4.py::F4 composition failed" >&2; return 1; }
  echo "harness: sim/bench/test_extract_ctle.py"
  python3 -I sim/bench/test_extract_ctle.py || {
    echo "::error file=sim/bench/test_extract_ctle.py::CTLE extraction adapter failed" >&2; return 1; }
  echo "harness: sim/bench/test_compare_f4_extracted.py under ${bench_install}"
  uv run --no-project --with "${bench_install}" -- \
    python -I sim/bench/test_compare_f4_extracted.py || {
    echo "::error file=sim/bench/test_compare_f4_extracted.py::extracted CTLE comparison failed" >&2; return 1; }
  echo "harness: sim/bench/test_gen_inventory.py"
  python3 -I sim/bench/test_gen_inventory.py || {
    echo "::error file=sim/bench/test_gen_inventory.py::inventory self-test failed" >&2; return 1; }
  echo "harness: verification/test_gen_evidence_map.py"
  python3 -I verification/test_gen_evidence_map.py || {
    echo "::error file=verification/test_gen_evidence_map.py::item 8 evidence-map self-test failed" >&2; return 1; }
  python3 -I verification/gen_evidence_map.py --check || {
    echo "::error file=verification/evidence-map.md::item 8 evidence map differs from verification/evidence-map.json, or a pinned report is missing or incompatible (regenerate: python3 -I verification/gen_evidence_map.py)" >&2; return 1; }
  echo "harness: sim/rx/tools/test_make_record.py"
  python3 -I sim/rx/tools/test_make_record.py || {
    echo "::error file=sim/rx/tools/test_make_record.py::RX HBT record rendering failed" >&2; return 1; }
  echo "harness: sim/rx/tools/test_make_record_mos.py"
  python3 -I sim/rx/tools/test_make_record_mos.py || {
    echo "::error file=sim/rx/tools/test_make_record_mos.py::RX record rendering failed" >&2; return 1; }
  echo "harness: sim/rx/tools/test_make_record_r9.py"
  python3 -I sim/rx/tools/test_make_record_r9.py || {
    echo "::error file=sim/rx/tools/test_make_record_r9.py::R9 record rendering failed" >&2; return 1; }
  echo "harness: sim/rx/tools/test_make_record_mc.py"
  python3 -I sim/rx/tools/test_make_record_mc.py || {
    echo "::error file=sim/rx/tools/test_make_record_mc.py::RX Monte Carlo record rendering failed" >&2; return 1; }
  echo "harness: sim/rx/tools/test_rppd_checks.py"
  python3 -I sim/rx/tools/test_rppd_checks.py || return 1
  echo "harness: sim/rx/tools/test_make_record_offset.py"
  python3 -I sim/rx/tools/test_make_record_offset.py >/dev/null || {
    echo "::error file=sim/rx/tools/test_make_record_offset.py::latch offset record rendering failed" >&2; return 1; }
  echo "harness: sim/tx/test_make_record_muxpvt.py"
  python3 -I sim/tx/test_make_record_muxpvt.py >/dev/null || {
    echo "::error file=sim/tx/test_make_record_muxpvt.py::mux 45-corner comparison record rendering failed" >&2; return 1; }
  echo "harness: sim/tx/test_make_record_vcbound.py"
  python3 -I sim/tx/test_make_record_vcbound.py || return 1
  echo "harness: sim/tools/test-record-dir.sh"
  bash sim/tools/test-record-dir.sh || {
    echo "::error file=sim/tools/test-record-dir.sh::record-dir reservation self-test failed" >&2; return 1; }
  echo "harness: sim/tools/test-osdi-missing-dpkg-deb.sh"
  bash sim/tools/test-osdi-missing-dpkg-deb.sh || {
    echo "::error file=sim/tools/test-osdi-missing-dpkg-deb.sh::osdi missing-dpkg-deb diagnostic self-test failed" >&2; return 1; }
  echo "harness: scripts/test-reserve-record-dir.sh"
  bash scripts/test-reserve-record-dir.sh || {
    echo "::error file=scripts/test-reserve-record-dir.sh::record-dir reservation self-test failed" >&2; return 1; }
  echo "harness: scripts/test-pnr-fresh-liberty.sh"
  bash scripts/test-pnr-fresh-liberty.sh || {
    echo "::error file=scripts/test-pnr-fresh-liberty.sh::P&R freshness Liberty-corner self-test failed" >&2; return 1; }
  echo "harness: scripts/test-synth-missing-yosys.sh"
  bash scripts/test-synth-missing-yosys.sh || {
    echo "::error file=scripts/test-synth-missing-yosys.sh::synth tool-gap exit-3 self-test failed" >&2; return 1; }
  echo "harness: scripts/test-synth-fresh-liberty.sh"
  bash scripts/test-synth-fresh-liberty.sh || {
    echo "::error file=scripts/test-synth-fresh-liberty.sh::synth freshness Liberty-corner self-test failed" >&2; return 1; }
  echo "harness: scripts/test-sta-paths-liberty.sh"
  bash scripts/test-sta-paths-liberty.sh || {
    echo "::error file=scripts/test-sta-paths-liberty.sh::sta-paths Liberty-corner self-test failed" >&2; return 1; }
  echo "harness: scripts/test-analog-lvs-verdict.sh"
  bash scripts/test-analog-lvs-verdict.sh || {
    echo "::error file=scripts/test-analog-lvs-verdict.sh::analog evidence one-verdict self-test failed" >&2; return 1; }
  echo "harness: scripts/test-analog-top-layout-fresh.sh"
  bash scripts/test-analog-top-layout-fresh.sh || {
    echo "::error file=scripts/test-analog-top-layout-fresh.sh::analog layout freshness control failed" >&2; return 1; }
  echo "harness: scripts/test-digital-lvs-verdict.sh"
  bash scripts/test-digital-lvs-verdict.sh || {
    echo "::error file=scripts/test-digital-lvs-verdict.sh::digital LVS one-verdict self-test failed" >&2; return 1; }
  echo "harness: scripts/test-decisions-unique-number.sh"
  bash scripts/test-decisions-unique-number.sh || {
    echo "::error file=scripts/test-decisions-unique-number.sh::decision-number uniqueness self-test failed" >&2; return 1; }
  echo "harness: scripts/test-analog-top-drc-fresh.sh"
  bash scripts/test-analog-top-drc-fresh.sh || {
    echo "::error file=scripts/test-analog-top-drc-fresh.sh::analog DRC freshness control failed" >&2; return 1; }
  echo "harness: scripts/test-analog-erc-fresh.sh"
  bash scripts/test-analog-erc-fresh.sh || {
    echo "::error file=scripts/test-analog-erc-fresh.sh::analog ERC freshness control failed" >&2; return 1; }
  echo "harness: scripts/test-roadmap-t1-fresh.sh"
  bash scripts/test-roadmap-t1-fresh.sh || {
    echo "::error file=scripts/test-roadmap-t1-fresh.sh::roadmap T1 freshness control failed" >&2; return 1; }
  echo "harness: layout/analog/test_layout_common.py"
  python3 -I layout/analog/test_layout_common.py || {
    echo "::error file=layout/analog/test_layout_common.py::analog record host-path rewrite self-test failed" >&2; return 1; }
  python3 -I layout/analog/rx/test_resistor_sizing.py || return 1
  python3 -I layout/analog/pads/test_gen_pad_cells.py || return 1
}

# check_fresh -- the committed evidence records still describe the committed
# artifacts they name, on fourteen axes that need only jq, sha256sum, cmp and
# python3 (no klt, no openroad, no yosys, nothing under PDK_ROOT):
#   1. rtl/synth/<top>.synth.json .netlist_sha256 == sha256sum of the committed
#      gate-level netlist (the want/got block check-synth-fresh.sh runs behind
#      klt_env).
#   2. newest layout/digital/records/*/report.json
#      .provenance.input.content_hash (sha256: prefix stripped) == that same
#      .netlist_sha256. This is the seam issue #151 slipped through: klt
#      signoff grades each envelope against its own cited artifact, so a
#      record built from a superseded netlist still graded met.
#   3. newest layout/digital/lvs-records/*/lvs.report.json
#      .environment.reference_sha256 == sha256sum of the newest P&R record's
#      post-route netlist -- mirrors check-lvs-fresh.sh, which compares
#      against the newest place-and-route record, not the path the LVS
#      report's own reference field names (a newer P&R record makes LVS stale).
#   4. same report's .environment.layout_sha256 == sha256sum of
#      <top>.gate.spice committed in that same lvs-record dir.
#   5. every committed sim deck and `klt sim` request under the sim/rx and
#      sim/bench r6_*/r20_*/f4_* patterns is byte-identical to what its generator
#      emits (fresh_sim_decks below). A parsed JSON compare is not enough:
#      record manifests pin *.request.json by sha256, so key order and
#      indentation are part of the contract.
#   6. item 11.digital cites the newest clean ERC report. Its GDS path and
#      hash match the newest P&R record, and its spec hash matches both the
#      canonical supply spec and the archived copy that signoff reads.
#   7. the newest RX and TX routed analog cells' LVS records (lvl_cml2cmos,
#      tx_lvl_cml2cmos, ffe_en) each report a match with power connectivity
#      not mismatch, and the routed HBT cells' (ANALOG_DRC_CELLS: tx bias,
#      predriver, driver_ffe, mux2to1_cml; rx ctle, latch_cml, clk_buf_quad -- no
#      engine at the pin extracts npn13G2, so no LVS verdict) DRC records are clean.
#   8. each routed cell's LVS report identifies the GDS in its record and
#      the standalone reference subcircuit in design/ by their hashes (each
#      HBT cell's DRC report, its GDS).
#   9. no Git-tracked JSON file embeds an absolute worktree path
#      (`(/home|/Users)/.../.loom/worktrees/`) outside the seven historical
#      occurrences frozen by issue #290, each pinned by tracked filename, JSON
#      field (including array index) and SHA-256 of its original string value.
#  10. the analog top LVS reference matches its TX/RX generator, and the
#      cited comparison uses that reference, the newest assembly and the
#      recorded request. A fresh comparison can legitimately report mismatch.
#  11. 3.analog cites the drc.json of the newest analog top record, and that
#      report binds to the record's GDS by path and sha256. A report that
#      lists violations still binds: the grade is klt's, not this axis's.
#  12. the ROADMAP T1 table matches the committed signoff record.
#  13. the tracked 2.analog layout attestation identifies the newest analog
#      top GDS by path and SHA-256, and the manifest pins that same hash.
#  14. 11.analog cites the newest clean analog ERC report. Its top cell, GDS
#      path and hash match the layout the analog LVS request names (the newest
#      analog top record, per axis 10), so both halves of item 11 grade one layout, and
#      its spec hash matches both layout/erc/analog.erc.json and the archived
#      copy that signoff reads.
# This is the PDK-free subset of check-pnr-fresh.sh / check-lvs-fresh.sh /
# check-erc-fresh.sh; they stay the full local gates (the liberty/deck axis
# hashes a file under PDK_ROOT and remains local-only; the ERC local gate
# additionally re-runs klt erc --check over the pinned klt).
# A missing record or artifact fails rather than passes: records are
# committed, so their absence is a repo defect -- exit 0 means verified,
# never skipped (.loom/docs/ci-principles.md rule 6).
# Newest-record selection uses git ls-files (committed state, not worktree
# residue) rather than klt-lib.sh's latest_record_dir, which reads the
# worktree.
# CHECK_FRESH_PNR_RECORD / CHECK_FRESH_LVS_RECORD / CHECK_FRESH_ERC_RECORD /
# CHECK_FRESH_ANALOG_ERC_RECORD override the newest-record selection for
# negative testing only; CI never sets them.
#
# fresh_sim_decks -- axis 5 of check_fresh (issue #204): the committed sim
# decks and `klt sim` requests are generated artifacts -- sim/rx/{ctle_ac,
# ctle_op,pad_ac,latch_regen} and sim/bench/{r6,r20,f4}_* from
# sim/rx/tools/gen_requests.py, sim/bench/gen_r6_r20.py and sim/bench/gen_f4.py -- and nothing
# else in CI re-derives them, so a generator edit could land green with the
# committed decks stale. Stage working-tree copies of the generators, the
# sim/tools Python support modules and both exported netlist directories in a
# scratch tree at repository-relative paths (the generators locate their
# inputs relative to their own script), leave the generated outputs absent,
# run each default entry point with python3 -I (sim/rx's --debug changes the
# grid), and compare the generated and checked-in path sets, then each
# matching pair, with cmp. The whole body runs in a subshell so the EXIT trap
# removes the scratch tree on success and failure alike; the checkout itself
# is only ever read, so locally edited generated files survive the check. The
# latch offset decks (issue #457) size their rsil stripes with
# layout/analog/rx_resistors.py, so that module is staged as well.
fresh_sim_decks() (
  local scratch gen f rc=0 committed generated
  scratch=$(mktemp -d) \
    || { echo "::error::fresh axis 5 (sim decks): cannot create scratch tree"; return 1; }
  trap 'rm -rf "$scratch"' EXIT
  mkdir -p "$scratch/sim/rx/tools" "$scratch/sim/bench" "$scratch/sim/tools" \
           "$scratch/design/rx/netlists" "$scratch/design/tx/netlists" "$scratch/layout/analog" \
    || { echo "::error::fresh axis 5 (sim decks): cannot populate scratch tree"; return 1; }
  cp sim/rx/tools/gen_requests.py "$scratch/sim/rx/tools/" \
    && cp sim/bench/gen_r6_r20.py sim/bench/gen_f4.py "$scratch/sim/bench/" \
    && cp design/rx/netlists/*.spice "$scratch/design/rx/netlists/" \
    && cp design/tx/netlists/*.spice "$scratch/design/tx/netlists/" \
    && cp layout/analog/rx_resistors.py "$scratch/layout/analog/" \
    || { echo "::error::fresh axis 5 (sim decks): cannot stage generator inputs"; return 1; }
  for f in sim/tools/*.py; do          # shared support modules; none is fine
    [ -f "$f" ] && cp "$f" "$scratch/sim/tools/"
  done
  # F4 copies the RX CTLE deck produced by the first generator.
  for gen in sim/rx/tools/gen_requests.py sim/bench/gen_r6_r20.py sim/bench/gen_f4.py; do
    (cd "$scratch" && python3 -I "$gen") \
      || { echo "::error file=$gen::fresh axis 5 (sim decks): generator failed (run it from the repo root for the traceback)"; rc=1; }
  done
  committed=$(git ls-files -- ':(glob)sim/rx/*.sp' ':(glob)sim/rx/*.request.json' \
                          ':(glob)sim/bench/r6_*.sp' ':(glob)sim/bench/r6_*.request.json' \
                          ':(glob)sim/bench/r20_*.sp' ':(glob)sim/bench/r20_*.request.json' \
                          ':(glob)sim/bench/f4_*.sp' ':(glob)sim/bench/f4_*.request.json' | sort)
  generated=$(cd "$scratch" && shopt -s nullglob && for f in sim/rx/*.sp sim/rx/*.request.json \
      sim/bench/r6_*.sp sim/bench/r6_*.request.json \
      sim/bench/r20_*.sp sim/bench/r20_*.request.json \
      sim/bench/f4_*.sp sim/bench/f4_*.request.json; do echo "$f"; done | sort)
  while IFS= read -r f; do
    [ -n "$f" ] || continue
    echo "::error file=$f::fresh axis 5 (sim decks): generator emitted nothing for committed $f"
    rc=1
  done < <(comm -23 <(printf '%s\n' "$committed") <(printf '%s\n' "$generated"))
  while IFS= read -r f; do
    [ -n "$f" ] || continue
    echo "::error file=$f::fresh axis 5 (sim decks): generator output $f has no committed counterpart"
    rc=1
  done < <(comm -13 <(printf '%s\n' "$committed") <(printf '%s\n' "$generated"))
  while IFS= read -r f; do
    [ -n "$f" ] || continue
    if [ ! -f "$f" ]; then
      echo "::error file=$f::fresh axis 5 (sim decks): committed $f missing from the checkout"
      rc=1
    elif ! cmp -s "$f" "$scratch/$f"; then
      echo "::error file=$f::fresh axis 5 (sim decks): $f differs from its generator output (regenerate: python3 -I <generator> from the repo root)"
      rc=1
    fi
  done < <(comm -12 <(printf '%s\n' "$committed") <(printf '%s\n' "$generated"))
  return "$rc"
)

# fresh_worktree_paths -- axis 9 of check_fresh (issue #290): reject any new or
# changed absolute worktree path in Git-tracked JSON while preserving the seven
# historical append-only occurrences identified by (file, JSON field, sha256).
fresh_worktree_paths() {
  python3 -I - <<'PY'
import hashlib
import json
import os
import re
import subprocess
import sys

WORKTREE_RE = re.compile(
    r'(?:^|(?<=[\s"\'(=:])|(?<=file://))(?:/home|/Users)/[^\n]*/\.loom/worktrees(?:/|$|\s)'
)
IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

# Historical append-only baseline frozen under issue #290:
# (tracked_file, json_field) -> sha256(original_value)
BASELINE = {
    (
        "layout/analog/hbt-recognition/records/2026-11-20-9f98e1e/bare.extract.report.json",
        ".netlist_path",
    ): "f04a449c2352fc2301e421e45719e9a27dd68079c2100432a3e1d1e7e9578617",
    (
        "layout/analog/hbt-recognition/records/2026-11-20-9f98e1e/clip-npn13g2.report.json",
        ".file",
    ): "629bdf0d05ea86033c2cd07b247607bda9ed30fb226ec3bb99b15ba01b886965",
    (
        "layout/analog/hbt-recognition/records/2026-11-20-9f98e1e/placed.extract.report.json",
        ".netlist_path",
    ): "5f3baad0f55035cfef423b8031cc922b5eb57d5cffbeba61c58b7757276f8374",
    (
        "layout/digital/lvs-records/2026-11-12-7fd70b1/lvs.report.json",
        ".provenance.pin_order_sources[0].path",
    ): "b67e98592852c53bbf0fcbe96400cfe571195322755d98e0088fd6cb84910912",
    (
        "layout/digital/lvs-records/2026-11-14-d19ba10/lvs.report.json",
        ".provenance.pin_order_sources[0].path",
    ): "7f49106f7539e57233ae46aeff9f711e5c00d48f811a08864d9529a0715f6522",
    (
        "layout/digital/lvs-records/2026-11-21-eec180f/lvs.report.json",
        ".provenance.pin_order_sources[0].path",
    ): "483cf35267b048e742133838ffbd162cfb126f27cac5278c8d576cf120e7524e",
    (
        "manifests/evidence/item4.json",
        ".provenance.pin_order_sources[0].path",
    ): "483cf35267b048e742133838ffbd162cfb126f27cac5278c8d576cf120e7524e",
}


class _Obj(list):
    pass


def walk(node, path=""):
    if isinstance(node, _Obj):
        for k, v in node:
            p = f"{path}.{k}" if IDENT_RE.fullmatch(k) else f"{path}[{json.dumps(k)}]"
            yield from walk(v, p)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk(v, f"{path}[{i}]")
    elif isinstance(node, str) and WORKTREE_RE.search(node):
        yield path or ".", node


raw = subprocess.check_output(["git", "ls-files", "-z", "--", "*.json"])
files = [f for f in raw.decode("utf-8").split("\0") if f]
if not files:
    print("::error file=scripts/check-ci.sh::fresh axis 9 (worktree paths): no tracked JSON files matched")
    sys.exit(1)

rc = 0
seen = set()
for f in files:
    if not os.path.isfile(f):
        print(f"::error file={f}::fresh axis 9 (worktree paths): tracked JSON missing from checkout")
        rc = 1
        continue
    try:
        with open(f, encoding="utf-8") as fh:
            data = json.load(fh, object_pairs_hook=_Obj)
    except json.JSONDecodeError as exc:
        print(f"::error file={f}::fresh axis 9 (worktree paths): invalid JSON ({exc})")
        rc = 1
        continue
    for field, val in walk(data):
        key = (f, field)
        digest = hashlib.sha256(val.encode("utf-8")).hexdigest()
        want = BASELINE.get(key)
        if want is None:
            print(
                f"::error file={f}::fresh axis 9 (worktree paths): {f} {field} embeds an absolute worktree path"
            )
            rc = 1
        elif key in seen:
            print(
                f"::error file={f}::fresh axis 9 (worktree paths): {f} {field} has a duplicate worktree path entry"
            )
            rc = 1
        elif digest != want:
            print(
                f"::error file={f}::fresh axis 9 (worktree paths): {f} {field} changed from its historical baseline value (got sha256:{digest}, expected sha256:{want})"
            )
            rc = 1
        else:
            seen.add(key)

sys.exit(rc)
PY
}

# The newest Git-tracked analog top record directory, selected once for axes
# 10, 11 and 13. The directory is chosen first, so a newer incomplete record
# fails every binding even when older records are complete.
newest_analog_top_record() {
  git -C layout/analog/top/records ls-files '*/*' | cut -d/ -f1 | LC_ALL=C sort -u | tail -1
}

# analog_top_gds_hash <gds> -- the one SHA-256 behind axes 10, 11 and 13:
# printed only for a GDS that is both on disk and Git-tracked, so an unreadable
# or untracked one fails instead of hashing worktree residue.
analog_top_gds_hash() {
  local gds=$1
  [ -f "$gds" ] && git --literal-pathspecs ls-files --error-unmatch -- "$gds" >/dev/null 2>&1 &&
    sha256sum "$gds" | awk '{print $1}'
}

# Axis 10, self-contained half: needs no GDS record, so it runs even when the
# newest record is unreadable and its diagnostics are never hidden.
fresh_analog_top_lvs_inputs() {
  local lvs=layout/analog/top/lvs ref=serdes_analog_top.cir request=top.request.json
  if ! python3 -I "$lvs/gen_reference.py" | cmp - "$lvs/$ref"; then
    echo "::error file=$lvs/$ref::fresh axis 10: regenerate the analog LVS reference from the TX/RX schematics"
    return 1
  fi
  if ! (cd "$lvs" && sha256sum "$request" | cmp - top.request.sha256); then
    echo "::error file=$lvs/$request::fresh axis 10: analog LVS request differs from the recorded run"
    return 1
  fi
}

# Axis 10, binding half: ties the LVS report/request and manifest to the GDS.
fresh_analog_top_lvs() {
  local top=layout/analog/top report=manifests/evidence/item4.analog.json
  local lvs="$top/lvs" ref=serdes_analog_top.cir request=top.request.json
  local gds=$1 layout_hash=$2 ref_hash
  local layout="../${gds#"$top/"}"

  ref_hash=$(sha256sum "$lvs/$ref" | awk '{print $1}') || return 1
  if ! jq -e --arg layout "$layout" --arg path "$gds" --arg gds "$layout_hash" \
      --arg ref "$ref" --arg hash "$ref_hash" --arg pin "$SIGNOFF_KLT" \
      --slurpfile request "$lvs/$request" '
        .engine == "klayout-runset" and .provenance.klt_reinstall_spec == $pin and
        .layout == {path: $path, scope: "repo"} and $request[0].layout.file == $layout and
        .environment.layout_sha256 == $gds and .provenance.input.content_hash == ("sha256:" + $gds) and
        .reference == $ref and $request[0].reference.netlist == $ref and .environment.reference_sha256 == $hash
      ' "$report" >/dev/null; then
    echo "::error file=$report::fresh axis 10: analog LVS report must use the pinned foundry engine and identify $gds and $lvs/$ref with current report hashes"
    return 1
  fi
  if ! jq -e --arg file "$report" --arg hash "sha256:$layout_hash" \
      '.evidence["4.analog"] | .file == $file and .content_hash == $hash' "$MANIFEST" >/dev/null; then
    echo "::error file=$MANIFEST::fresh axis 10: 4.analog must cite $report with the newest analog top GDS hash"
    return 1
  fi
}

fresh_analog_top_layout() {
  local gds=$1 hash="sha256:$2" envelope
  if ! envelope=$(jq -er '.evidence["2.analog"].file' "$MANIFEST") ||
      [ ! -f "$envelope" ] || ! git --literal-pathspecs ls-files --error-unmatch -- "$envelope" >/dev/null 2>&1; then
    echo "::error file=$MANIFEST::fresh axis 13: 2.analog requires a tracked attestation for $gds"
    return 1
  fi
  if ! jq -se --arg gds "$gds" --arg hash "$hash" '
      length == 1 and (.[0] | .t1_item == 2 and .attestation.producer == "klt signoff --attest" and
        .source == $gds and .provenance.input.path.path == $gds and .provenance.input.content_hash == $hash and
        ([.attestation.checks[] | select(.check == "stream_readable") | .content_hash] == [$hash]))
    ' "$envelope" >/dev/null; then
    echo "::error file=$envelope::fresh axis 13: 2.analog attestation must identify $gds with $hash"
    return 1
  fi
  if ! jq -e --arg hash "$hash" '.evidence["2.analog"].content_hash == $hash' "$MANIFEST" >/dev/null; then
    echo "::error file=$MANIFEST::fresh axis 13: 2.analog manifest hash must match $gds ($hash)"
    return 1
  fi
}

# Axis 11: the analog DRC counterpart of axis 10. 3.analog must cite the drc.json
# of the newest committed analog top record (selected by directory, so a newer
# record without a tracked report fails), and that report must bind to the
# record's GDS by path and sha256. Takes the record and the GDS path and digest
# check_fresh selected and hashed once for axes 10, 11 and 13. It runs with no
# digest too -- a GDS that is unreadable or untracked must not hide a missing
# tracked report. PDK-free: jq and sha256sum only.
fresh_analog_top_drc() {
  local record=$1 gds=$2 gds_hash=$3 top=layout/analog/top/records
  local drc="$top/$record/drc.json"
  if [ -z "$record" ] || ! git ls-files --error-unmatch -- "$drc" >/dev/null 2>&1; then
    echo "::error file=$top::fresh axis 11: newest analog top record ${record:-<none>} has no tracked drc.json (run klt drc --deck sg13g2 on its GDS)"
    return 1
  fi
  if [ -z "$gds_hash" ]; then
    echo "::error file=$top::fresh axis 11: newest analog top record $record has no readable, tracked serdes_analog_top.gds"
    return 1
  fi
  if ! jq -e --arg gds "$gds" --arg hash "sha256:$gds_hash" \
      '.file.path == $gds and .provenance.input.content_hash == $hash' "$drc" >/dev/null; then
    echo "::error file=$drc::fresh axis 11: analog DRC report must identify $gds with sha256:$gds_hash"
    return 1
  fi
  if ! jq -e --arg file "$drc" --arg hash "sha256:$gds_hash" \
      '.evidence["3.analog"] | .file == $file and .content_hash == $hash' "$MANIFEST" >/dev/null; then
    echo "::error file=$MANIFEST::fresh axis 11: 3.analog must cite $drc with the newest analog top GDS hash"
    return 1
  fi
  fresh_analog_coverage_readme "$drc"
}

# Axis 11 (cont.): the three coverage.* lists the **analog** block of
# layout/README.md quotes must equal the pinned report's, element by element.
# Fails closed: a missing, duplicated or malformed field, or a missing analog
# block, is a failure; the digital block is never read for analog values.
# PDK-free: python3 only.
fresh_analog_coverage_readme() {
  python3 -I - layout/README.md "$1" <<'PY'
import json, re, sys
readme, rep = sys.argv[1], sys.argv[2]
rc = 0
def err(msg):
    global rc
    print(f"::error file={readme}::fresh axis 11: {msg}")
    rc = 1
try:
    cov = json.load(open(rep, encoding="utf-8"))["coverage"]
    lines = open(readme, encoding="utf-8").read().splitlines()
except (OSError, ValueError, KeyError) as exc:
    print(f"::error file={readme}::fresh axis 11: cannot read README or {rep} coverage ({exc})")
    sys.exit(1)
sec = [i for i, l in enumerate(lines) if l.strip() == "### Coverage, quoted verbatim from each report"]
if len(sec) != 1:
    err(f"expected exactly one 'Coverage, quoted verbatim from each report' section, found {len(sec)}")
    sys.exit(1)
body = []
for l in lines[sec[0] + 1:]:
    if l.startswith("#"):
        break
    body.append(l)
heads = [i for i, l in enumerate(body) if l.strip() == "**analog**"]
if len(heads) != 1:
    err(f"expected exactly one '**analog**' block in the coverage section, found {len(heads)}")
    sys.exit(1)
block = []
for l in body[heads[0] + 1:]:
    if re.match(r"\*\*[^*]+\*\*\s*$", l.strip()):
        break
    block.append(l)
for f in ("layers_in_stream_without_rules", "rules_skipped", "deck_scope"):
    pat = re.compile(r"^\s*[-*]\s+`coverage\." + f + r"`:\s*`(.*)`\s*$")
    hits = [m.group(1) for m in map(pat.match, block) if m]
    if len(hits) != 1:
        err(f"analog coverage.{f} must appear exactly once in the analog block, found {len(hits)}")
        continue
    try:
        got = json.loads(hits[0])
    except ValueError:
        err(f"analog coverage.{f} is not valid JSON")
        continue
    if not isinstance(got, list) or got != cov.get(f):
        err(f"analog coverage.{f} does not match {rep}")
sys.exit(rc)
PY
}

# Axis 12: ROADMAP.md's T1 headline and per-item table must transcribe the
# signoff record (t1_met_count / t1_item_count, and each item's status per
# partition). Fails closed: an unparseable table row, a row with no signoff
# item, or an item with no row is a failure. It reports disagreement and never
# decides which side is right. Limit: only the headline and the table cells are
# bound; the qualification bullets below the table are prose and are not
# checked, so a green axis does not mean the prose is current. PDK-free:
# python3 only.
fresh_roadmap_t1() {
  python3 -I - ROADMAP.md manifests/sg13g2-serdes.signoff.json <<'PY'
import json, re, sys
road, rec = sys.argv[1], sys.argv[2]
rc = 0
def err(f, msg):
    global rc
    print(f"::error file={f}::fresh axis 12 (roadmap T1): {msg}")
    rc = 1
try:
    data = json.load(open(rec, encoding="utf-8"))
    text = open(road, encoding="utf-8").read()
except (OSError, ValueError) as exc:
    print(f"::error file={rec}::fresh axis 12 (roadmap T1): cannot read inputs ({exc})")
    sys.exit(1)
want = {}
for it in data.get("items", []):
    if it.get("tier") == "T1" and isinstance(it.get("id"), int):
        want[(it["id"], it.get("partition"))] = it.get("status")
met, total = data.get("t1_met_count"), data.get("t1_item_count")
heads = re.findall(r"\*\*(\d+) of (\d+) items met\*\*", text)
if len(heads) != 1:
    err(road, f"expected exactly one '**N of M items met**' headline, found {len(heads)}")
elif (int(heads[0][0]), int(heads[0][1])) != (met, total):
    err(road, f"headline says {heads[0][0]} of {heads[0][1]} items met; {rec} says {met} of {total}")
lines = text.splitlines()
start = next((i for i, l in enumerate(lines) if re.match(r"\|\s*Item\s*\|\s*Analog\s*\|\s*Digital\s*\|", l)), None)
if start is None:
    err(road, "T1 table (header '| Item | Analog | Digital |') not found")
    sys.exit(1)
got = {}
for l in lines[start + 2:]:
    if not l.startswith("|"):
        break
    cells = [c.strip() for c in l.strip().strip("|").split("|")]
    m = re.match(r"(\d+)\b", cells[0]) if cells else None
    if not m or len(cells) < 3 or cells[1] not in ("met", "unmet") or cells[2] not in ("met", "unmet"):
        err(road, f"cannot parse T1 table row: {l[:80]}")
        continue
    n = int(m.group(1))
    for part, cell in (("analog", cells[1]), ("digital", cells[2])):
        if (n, part) in got:
            err(road, f"duplicate row for item {n}")
        got[(n, part)] = cell
for key in sorted(set(got) | set(want)):
    if key not in want:
        err(road, f"item {key[0]} {key[1]} has a row but no T1 item in {rec}")
    elif key not in got:
        err(road, f"item {key[0]} {key[1]} is in {rec} but has no row")
    elif got[key] != want[key]:
        err(road, f"item {key[0]} {key[1]} reads {got[key]} but {rec} says {want[key]}")
sys.exit(rc)
PY
}

check_fresh() {
  local rc=0 top ok synth_report synth_netlist want got
  local prec prec_report rec_hash lrec lvs_report postroute layout_netlist ref_hash
  local erec erc_report aerec aerc_report
  [ -f rtl/synth/request.json ] || { echo "::error file=rtl/synth/request.json::missing"; return 1; }
  top=$(jq -er '.hdl_toplevel' rtl/synth/request.json 2>/dev/null) \
    || { echo "::error file=rtl/synth/request.json::cannot read .hdl_toplevel"; return 1; }

  # Axis 1: the synthesized netlist is the one its own report describes.
  synth_report="rtl/synth/${top}.synth.json"
  synth_netlist="rtl/synth/${top}_synth.v"
  [ -f "$synth_report" ] || { echo "::error file=$synth_report::missing (run scripts/synth-regen.sh)"; return 1; }
  [ -f "$synth_netlist" ] || { echo "::error file=$synth_netlist::missing (run scripts/synth-regen.sh)"; return 1; }
  want=$(jq -er '.netlist_sha256' "$synth_report" 2>/dev/null) \
    || { echo "::error file=$synth_report::cannot read .netlist_sha256"; return 1; }
  got=$(sha256sum "$synth_netlist" | awk '{print $1}')
  if [ "$want" != "$got" ]; then
    echo "::error file=$synth_netlist::fresh axis 1 (synth): ${top}_synth.v hash $got != $synth_report .netlist_sha256 $want"
    rc=1
  fi

  # Axis 2: the newest place-and-route record was built from that netlist.
  if [ -n "${CHECK_FRESH_PNR_RECORD:-}" ]; then
    prec=$(CDPATH='' cd -- "$CHECK_FRESH_PNR_RECORD" && pwd) || return 1
    prec=${prec#"$PWD"/}
  else
    prec=$(git ls-files 'layout/digital/records/*/report.json' | sed 's:/report\.json$::' | sort | tail -1)
  fi
  prec_report="$prec/report.json"
  [ -n "$prec" ] && [ -f "$prec_report" ] \
    || { echo "::error file=$prec_report::no committed place-and-route record (run scripts/pnr-regen.sh)"; return 1; }
  ok=1
  if rec_hash=$(jq -er '.provenance.input.content_hash' "$prec_report" 2>/dev/null); then
    case $rec_hash in
      sha256:*) rec_hash=${rec_hash#sha256:} ;;
      *)
        echo "::error file=$prec_report::fresh axis 2 (pnr): .provenance.input.content_hash '$rec_hash' has no sha256: prefix"
        ok=0 ;;
    esac
  else
    echo "::error file=$prec_report::fresh axis 2 (pnr): cannot read .provenance.input.content_hash"
    ok=0
  fi
  if [ "$ok" = 1 ] && [ "$rec_hash" != "$want" ]; then
    echo "::error file=$prec_report::fresh axis 2 (pnr): .provenance.input.content_hash $rec_hash != $synth_report .netlist_sha256 $want"
    ok=0
  fi
  [ "$ok" = 1 ] || rc=1

  # Axes 3-4: the newest LVS record against that P&R record and its own
  # committed extraction.
  if [ -n "${CHECK_FRESH_LVS_RECORD:-}" ]; then
    lrec=$CHECK_FRESH_LVS_RECORD
  else
    lrec=$(git ls-files 'layout/digital/lvs-records/*/lvs.report.json' | sed 's:/lvs\.report\.json$::' | sort | tail -1)
  fi
  lvs_report="$lrec/lvs.report.json"
  [ -n "$lrec" ] && [ -f "$lvs_report" ] \
    || { echo "::error file=$lvs_report::no committed LVS record (run scripts/lvs-regen.sh)"; return 1; }

  # Axis 3: the LVS record compared the newest P&R record's post-route netlist.
  postroute="$prec/${top}_postroute.v"
  ok=1
  if ref_hash=$(jq -er '.environment.reference_sha256' "$lvs_report" 2>/dev/null); then
    if [ -f "$postroute" ]; then
      got=$(sha256sum "$postroute" | awk '{print $1}')
      if [ "$ref_hash" != "$got" ]; then
        echo "::error file=$lvs_report::fresh axis 3 (lvs): newest place-and-route record's ${top}_postroute.v hash $got != $lvs_report .environment.reference_sha256 $ref_hash"
        ok=0
      fi
    else
      echo "::error file=$postroute::fresh axis 3 (lvs): newest place-and-route record's post-route netlist missing"
      ok=0
    fi
  else
    echo "::error file=$lvs_report::fresh axis 3 (lvs): cannot read .environment.reference_sha256"
    ok=0
  fi
  [ "$ok" = 1 ] || rc=1

  # Axis 4: the LVS extraction is of the netlist committed beside it.
  layout_netlist="$lrec/${top}.gate.spice"
  ok=1
  if ref_hash=$(jq -er '.environment.layout_sha256' "$lvs_report" 2>/dev/null); then
    if [ -f "$layout_netlist" ]; then
      got=$(sha256sum "$layout_netlist" | awk '{print $1}')
      if [ "$ref_hash" != "$got" ]; then
        echo "::error file=$lvs_report::fresh axis 4 (lvs): $layout_netlist hash $got != $lvs_report .environment.layout_sha256 $ref_hash"
        ok=0
      fi
    else
      echo "::error file=$layout_netlist::fresh axis 4 (lvs): extracted netlist missing from the LVS record dir"
      ok=0
    fi
  else
    echo "::error file=$lvs_report::fresh axis 4 (lvs): cannot read .environment.layout_sha256"
    ok=0
  fi
  [ "$ok" = 1 ] || rc=1

  # Axis 5: the committed sim decks and requests match their generators.
  fresh_sim_decks || rc=1

  # Axis 6: the ERC evidence cited by signoff is clean and current.
  if [ -n "${CHECK_FRESH_ERC_RECORD:-}" ]; then
    erec=$(CDPATH='' cd -- "$CHECK_FRESH_ERC_RECORD" && pwd) || return 1
    erec=${erec#"$PWD"/}
  else
    erec=$(git ls-files 'layout/digital/erc-records/*/erc.report.json' | sed 's:/erc\.report\.json$::' | sort | tail -1)
  fi
  erc_report="$erec/erc.report.json"
  [ -n "$erec" ] && [ -f "$erc_report" ] \
    || { echo "::error file=$erc_report::no committed ERC record (run scripts/erc-regen.sh)"; return 1; }
  erc_check_inputs "$erc_report" "$prec/$top.gds" "$top" || rc=1
  if ! jq -e --arg file "$erc_report" --slurpfile report "$erc_report" '
      .evidence["11.digital"] | map(select(.file | startswith("layout/digital/erc-records/"))) |
      length == 1 and .[0].file == $file and
      .[0].content_hash == $report[0].provenance.input.content_hash
    ' "$MANIFEST" >/dev/null; then
    echo "::error file=$MANIFEST::fresh axis 6 (erc): 11.digital must cite $erc_report with its recorded input hash"
    rc=1
  fi

  # Axes 7-8: the newest generator record of each routed analog partition
  # carries DRC-clean + LVS-match evidence bound to that record's own GDS and
  # the standalone subckt reference (scripts/analog-cell-evidence-lib.sh; the
  # local gate scripts/check-analog-lvs-fresh.sh adds the klt-powered --check).
  # The routed HBT cells (ANALOG_DRC_CELLS, issue #127) are bound the same way
  # on DRC alone: no engine at the pin extracts npn13G2.
  local cell_spec cell_part cell cell_rec
  for cell_spec in "${ANALOG_CELLS[@]}"; do
    IFS=$'\t' read -r cell_part cell _ <<<"$cell_spec"
    cell_rec="$(latest_record_dir "layout/analog/$cell_part/records")"
    analog_cell_verify "$PWD" "$cell_rec" "$cell" "$(analog_cell_ref "$cell_part" "$cell")" "fresh axis 7-8 (analog $cell)" || rc=1
  done
  for cell_spec in "${ANALOG_DRC_CELLS[@]}"; do
    IFS=$'\t' read -r cell_part cell _ <<<"$cell_spec"
    cell_rec="$(latest_record_dir "layout/analog/$cell_part/records")"
    analog_drc_verify "$PWD" "$cell_rec" "$cell" "fresh axis 7-8 (analog $cell)" || rc=1
  done

  # Axis 9: no new or changed absolute worktree paths in Git-tracked JSON.
  fresh_worktree_paths || rc=1
  local record gds gds_hash
  record=$(newest_analog_top_record)
  gds="layout/analog/top/records/$record/serdes_analog_top.gds"
  gds_hash=$(analog_top_gds_hash "$gds")
  fresh_analog_top_drc "$record" "$gds" "$gds_hash" || rc=1
  fresh_analog_top_lvs_inputs || rc=1
  if [ -n "$gds_hash" ]; then
    fresh_analog_top_lvs "$gds" "$gds_hash" || rc=1
    fresh_analog_top_layout "$gds" "$gds_hash" || rc=1
  else
    echo "::error file=layout/analog/top/records::fresh axes 10 and 13: 4.analog and 2.analog require a readable tracked serdes_analog_top.gds in the newest record"
    rc=1
  fi

  # Axis 14: the analog ERC evidence cited by signoff is clean and current,
  # and grades the same GDS and top cell as the analog LVS request.
  if [ -n "${CHECK_FRESH_ANALOG_ERC_RECORD:-}" ]; then
    aerec=$(CDPATH='' cd -- "$CHECK_FRESH_ANALOG_ERC_RECORD" && pwd) || return 1
    aerec=${aerec#"$PWD"/}
  else
    aerec=$(git ls-files 'layout/analog/top/erc-records/*/erc.report.json' | sed 's:/erc\.report\.json$::' | sort | tail -1)
  fi
  aerc_report="$aerec/erc.report.json"
  if [ -z "$aerec" ] || [ ! -f "$aerc_report" ]; then
    echo "::error file=layout/analog/top/erc-records::no committed analog ERC record (run scripts/erc-regen.sh analog)"
    return 1
  fi
  if ! erc_partition "$PWD" analog; then
    echo "::error file=layout/analog/top/lvs/top.request.json::fresh axis 14: cannot read the analog LVS request that names the ERC layout"
    rc=1
  else
    erc_check_inputs "$aerc_report" "$ERC_GDS" "$ERC_TOP" "$ERC_SPEC" "fresh axis 14" "the GDS the analog LVS request names" || rc=1
  fi
  if ! jq -e --arg file "$aerc_report" --slurpfile report "$aerc_report" '
      .evidence["11.analog"] | map(select(.file | startswith("layout/analog/top/erc-records/"))) |
      length == 1 and .[0].file == $file and
      .[0].content_hash == $report[0].provenance.input.content_hash
    ' "$MANIFEST" >/dev/null; then
    echo "::error file=$MANIFEST::fresh axis 14: 11.analog must cite $aerc_report with its recorded input hash"
    rc=1
  fi
  fresh_roadmap_t1 || rc=1

  if [ "$rc" = 0 ]; then
    echo "fresh: 14 axis(es) verified (pnr=$prec lvs=$lrec erc=$erec analog-erc=$aerec; sim decks match generators; analog cells, top LVS/DRC and layout attestation bound to newest records; analog ERC bound to the LVS layout; ROADMAP T1 table matches signoff; worktree-path baseline verified)"
  else
    echo "fresh: FAILED (pnr=$prec lvs=$lrec erc=$erec analog-erc=$aerec)" >&2
  fi
  return $rc
}

check_signoff() {
  local fresh rc=0
  fresh=$(mktemp)
  uvx --from "$SIGNOFF_KLT" klt --version || return 1
  klt_signoff > "$fresh" || rc=$?
  # 0 = all T1 items met; 3 = grader ran clean with unmet items. Anything else is a hard error.
  if [ "$rc" -ne 0 ] && [ "$rc" -ne 3 ]; then
    echo "::error::klt signoff exited $rc: manifest or vendored tiers doc is broken"
    return 1
  fi
  if ! cmp -s "$fresh" "$RECORD"; then
    echo "::error::fresh klt signoff differs from $RECORD ($SIGNOFF_KLT in layout/toolchain.json)"
    echo "Regenerate in the same PR: scripts/check-ci.sh --regen"
    diff <(python3 -m json.tool "$fresh") <(python3 -m json.tool "$RECORD") || true
    return 1
  fi
  echo "signoff: committed record matches $SIGNOFF_KLT"
  # Item 10 re-attests the hygiene inventory, which lists this script. Its checks
  # must therefore not call `signoff` or `all` (that would recurse).
  uvx --from "klayout-tools==${KLT_VERSION}" klt signoff \
    --attest 10 --inventory "$ITEM10_INVENTORY" --check "$ITEM10_ENVELOPE" --format json >/dev/null \
    || { echo "::error::item 10 attestation drifted or failed: re-attest with scripts/check-ci.sh --regen"; return 1; }
  echo "signoff: item 10 attestation holds"
  # Item 9: the inventory is generated from sim/bench/benches.json, and its cold starts
  # are local_only (need klt/jq/iverilog/cocotb), so --check re-hashes and carries them.
  python3 -I sim/bench/gen_inventory.py --check \
    || { echo "::error::$ITEM9_INVENTORY differs from sim/bench/benches.json: python3 -I sim/bench/gen_inventory.py"; return 1; }
  uvx --from "klayout-tools==${KLT_VERSION}" klt signoff \
    --attest 9 --inventory "$ITEM9_INVENTORY" --check "$ITEM9_ENVELOPE" --format json >/dev/null \
    || { echo "::error::item 9 attestation drifted or failed: re-attest with scripts/check-ci.sh --regen"; return 1; }
  echo "signoff: item 9 attestation holds"
  # Item 1: the inventory's netlist/synth freshness commands are local_only
  # (they need PDK_ROOT and xschem), so --check re-hashes the sources and
  # carries those command results instead of re-running them.
  uvx --from "klayout-tools==${KLT_VERSION}" klt signoff \
    --attest 1 --inventory "$ITEM1_INVENTORY" --check "$ITEM1_ENVELOPE" --format json >/dev/null \
    || { echo "::error::item 1 attestation drifted or failed: re-attest with scripts/check-ci.sh --regen"; return 1; }
  echo "signoff: item 1 attestation holds"
}

case "${1:-all}" in
  --regen)
    # Item 10 first: its hygiene inventory lists this script, so re-attesting it
    # last would miss an edit made in the same change.
    uvx --from "klayout-tools==${KLT_VERSION}" klt signoff \
      --attest 10 --inventory "$ITEM10_INVENTORY" -o "$ITEM10_ENVELOPE" --format json >/dev/null \
      || { echo "item 10 attestation failed" >&2; exit 1; }
    python3 -I sim/bench/gen_inventory.py
    uvx --from "klayout-tools==${KLT_VERSION}" klt signoff \
      --attest 9 --inventory "$ITEM9_INVENTORY" -o "$ITEM9_ENVELOPE" --format json >/dev/null \
      || { echo "item 9 attestation failed" >&2; exit 1; }
    # Item 1 runs the netlist/synth freshness commands its inventory declares,
    # so this step needs a provisioned local tree (source scripts/env.sh).
    uvx --from "klayout-tools==${KLT_VERSION}" klt signoff \
      --attest 1 --inventory "$ITEM1_INVENTORY" -o "$ITEM1_ENVELOPE" --format json >/dev/null \
      || { echo "item 1 attestation failed (provisioned tree needed: source scripts/env.sh)" >&2; exit 1; }
    # Pins BEFORE the record: the grader reads evidence[*].content_hash, so
    # regenerating the verdict first and pinning second commits a record that
    # still grades the items just re-attested stale_evidence.
    refresh_pin 10 "$ITEM10_ENVELOPE" || exit 1
    refresh_pin 9 "$ITEM9_ENVELOPE" || exit 1
    refresh_pin 1 "$ITEM1_ENVELOPE" || exit 1
    out=$(mktemp); rc=0; klt_signoff > "$out" || rc=$?
    [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ] || { echo "klt signoff exited $rc" >&2; exit 1; }
    mv "$out" "$RECORD" ;;
  json) check_json ;;
  links) check_links README.md spec/README.md ;;
  decisions) check_decisions ;;
  fresh) check_fresh ;;
  sim-decks) fresh_sim_decks ;;
  harness) check_harness ;;
  signoff) check_signoff ;;
  all)
    rc=0
    check_json || rc=1
    check_links README.md spec/README.md || rc=1
    check_decisions || rc=1
    check_fresh || rc=1
    check_harness || rc=1
    check_signoff || rc=1
    exit $rc ;;
  *) echo "usage: $0 [json|links|decisions|fresh|sim-decks|harness|signoff|all|--regen]" >&2; exit 2 ;;
esac
