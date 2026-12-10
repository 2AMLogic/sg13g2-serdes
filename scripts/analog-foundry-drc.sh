#!/usr/bin/env bash
# analog-foundry-drc.sh -- run the IHP-Open-PDK foundry rule deck on the routed
# analog cells (issue #359), written INTO the newest generator record of each
# partition, where scripts/analog-lvs-regen.sh writes the curated-deck reports.
#
#   scripts/analog-foundry-drc.sh [rx|tx ...]
#
# `klt drc --deck sg13g2` derives a body tie from pSD on Activ and transcribes
# none of the foundry's implant-enclosure rules, so a substrate strap whose pSD
# was coincident with its Activ was `clean` there and failed pSD.c1 and Cnt.g2
# under the PDK's own deck. For each routed cell (ANALOG_CELLS and
# ANALOG_DRC_CELLS, scripts/analog-cell-evidence-lib.sh) this runs the PDK's
# runner, libs.tech/klayout/tech/drc/run_drc.py, with --run_mode=flat
# --no_density --mp=1 (its main table and the sg13g2_maximal deck) and writes
# <cell>/foundry-drc.report.json beside the curated reports: every marker with
# its rule, deck and geometry, the marker count per rule and deck, and the
# provenance (the GDS and rule decks by sha256, the KLayout version). The raw
# .lyrdb files stay in a scratch directory that is removed: they embed host
# paths, and a record must not.
#
# Exit 1 once a body-tie rule fires (TIE_RULES below: the two rules
# layout_common.draw_tie_strap's pSD is sized for), after every report is
# written; the other foundry-only markers are reported and never gated (out of
# scope of #359). A cell whose record already carries the report is skipped:
# records are append-only. Naming one or more partitions restricts the run to
# them. Single-unit local run: about 15 seconds per cell, one process.
#
# Needs PDK_ROOT (source scripts/env.sh), the repo .venv (its python imports
# klayout.db for the runner) and the KLayout binary on PATH, >= 0.29.11:
# scripts/setup-env.sh installs none of them host-wide, so a missing one is
# reported (exit 3), never installed.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=scripts/klt-lib.sh
. "$ROOT/scripts/klt-lib.sh"
# shellcheck source=scripts/analog-cell-evidence-lib.sh
. "$ROOT/scripts/analog-cell-evidence-lib.sh"
require_tool jq
PY="$ROOT/.venv/bin/python"
[ -x "$PY" ] || { echo "analog-foundry-drc: $PY missing; run scripts/setup-env.sh first" >&2; exit 3; }
require_tool klayout "analog-foundry-drc: klayout missing; the foundry deck runs under the KLayout binary (a worker-spec gap: scripts/setup-env.sh does not install it)"
if [ -z "${PDK_ROOT:-}" ]; then
  PDK_ROOT="$(pdk_default_root "$ROOT")" || exit 3
fi
export PDK_ROOT
DRC="$PDK_ROOT/ihp-sg13g2/libs.tech/klayout/tech/drc"
require_pdk_file "ihp-sg13g2/libs.tech/klayout/tech/drc/run_drc.py"
KAYOUT="$(klayout -v)"
RUN=(--run_mode=flat --no_density --mp=1)
TIE_RULES=(pSD.c1 Cnt.g2)
RULES_JSON="$(printf '%s\n' "${TIE_RULES[@]}" | jq -R . | jq -s .)"

report() {  # report <main-only lyrdb> <full lyrdb> <gds> <gds repo-relative> <cell> <drc dir> <release> <klayout> <out json>
  python3 -I - "$@" <<'PY'
import hashlib
import json
import os
import sys
import xml.etree.ElementTree as ET
from collections import Counter

main_db, full_db, gds, gds_rel, top, drc_dir, release, klayout, out = sys.argv[1:]


def sha256(path):
    with open(path, "rb") as s:
        return "sha256:" + hashlib.sha256(s.read()).hexdigest()


def read(path):
    root = ET.parse(path).getroot()
    cats = {c.findtext("name"): c.findtext("description") for c in root.iter("category")}
    # an item names its rule in quotes; the category list does not
    return cats, [((i.findtext("category") or "").strip("'"), i.findtext("cell"),
                   tuple(v.text or "" for v in i.findall("values/value"))) for i in root.iter("item")]


decks = hashlib.sha256()
for dirpath, _, files in sorted(os.walk(drc_dir)):
    for f in sorted(files):
        if f.endswith((".drc", ".json", ".py")):
            p = os.path.join(dirpath, f)
            with open(p, "rb") as s:
                digest = hashlib.sha256(s.read()).digest()
            decks.update(os.path.relpath(p, drc_dir).encode() + b"\0" + digest)

cats, main = read(main_db)
_, full = read(full_db)
rest = Counter(full)
rest.subtract(Counter(main))     # the sg13g2_maximal deck's own markers
groups = {}
for deck, rows in (("main", main), ("sg13g2_maximal", sorted(rest.elements()))):
    for rule, cell, values in rows:
        groups.setdefault((deck, rule, cell), []).append(" | ".join(values))
violations = [{"deck": d, "rule": r, "cell": c, "description": cats.get(r), "values": v}
              for (d, r, c), v in sorted(groups.items())]


def counts(deck):     # markers per rule
    out = {}
    for v in violations:
        if v["deck"] == deck:
            out[v["rule"]] = out.get(v["rule"], 0) + len(v["values"])
    return dict(sorted(out.items()))


json.dump({
    "schema_version": 1,
    "schema": "sg13g2-serdes.foundry-drc.report/1",
    "deck": {"name": "ihp-sg13g2", "engine": "foundry", "source": "IHP-Open-PDK", "release": release,
             "runner": "$PDK_ROOT/ihp-sg13g2/libs.tech/klayout/tech/drc/run_drc.py",
             "tables": ["main", "sg13g2_maximal"], "content_hash": "sha256:" + decks.hexdigest()},
    "engine": {"klayout": klayout},
    "file": {"path": gds_rel, "scope": "repo"},
    "top": top,
    "run": {"run_mode": "flat", "no_density": True, "mp": 1},
    "status": "violations" if violations else "clean",
    "violation_count": sum(len(v["values"]) for v in violations),
    "rule_counts": {"main": counts("main"), "sg13g2_maximal": counts("sg13g2_maximal")},
    "violations": violations,
    "provenance": {"input": {"path": gds_rel, "scope": "repo", "role": "layout", "content_hash": sha256(gds)}},
}, open(out, "w"), indent=1)
PY
}

foundry_run() {  # foundry_run <run_dir> <gds> <cell> [runner args...] -> the run's one .lyrdb on stdout
  local run_dir="$1" gds="$2" cell="$3" rc=0
  shift 3
  "$PY" "$DRC/run_drc.py" --path="$gds" --topcell="$cell" "${RUN[@]}" "$@" \
    --run_dir="$run_dir" >"$run_dir.log" 2>&1 || rc=$?
  # 0 = clean, 1 = violations (the runner's own exit for both findings and a
  # failed run; a failed run is told apart by the report it did not write)
  if [ "$rc" -ne 0 ] && [ "$rc" -ne 1 ]; then
    cat "$run_dir.log" >&2
    return 1
  fi
  find "$run_dir" -name '*.lyrdb' 2>/dev/null
}

run_cell() {  # run_cell <partition> <cell>
  local part="$1" cell="$2" rec report scratch main_db full_db main_dbs full_dbs failed=0
  rec="$(latest_record_dir "$ROOT/layout/analog/$part/records")"
  [ -n "$rec" ] || { echo "analog-foundry-drc: no $part record (run the $part regen script)" >&2; return 3; }
  [ -f "$rec/$cell.gds" ] || { echo "analog-foundry-drc: $rec/$cell.gds missing" >&2; return 3; }
  report="$rec/$cell/foundry-drc.report.json"
  if [ -f "$report" ]; then
    echo "$cell: foundry evidence already recorded (record ${rec#"$ROOT"/}); skipped"
    return 0
  fi
  scratch="$(mktemp -d)" || return 1
  # the default run merges both decks into one report, so the main table is
  # also run alone (the runner keeps a single deck's report unmerged)
  main_db="$(foundry_run "$scratch/main" "$rec/$cell.gds" "$cell" --disable_extra_rules)" || failed=1
  [ "$failed" = 0 ] && full_db="$(foundry_run "$scratch/full" "$rec/$cell.gds" "$cell")" || failed=1
  read -r -a main_dbs <<<"$main_db"
  read -r -a full_dbs <<<"$full_db"
  [ "${#main_dbs[@]}" -eq 1 ] && [ "${#full_dbs[@]}" -eq 1 ] || failed=1
  [ -f "${main_dbs[0]:-}" ] && [ -f "${full_dbs[0]:-}" ] || failed=1
  if [ "$failed" = 0 ]; then
    mkdir -p "$rec/$cell"
    report "${main_dbs[0]}" "${full_dbs[0]}" "$rec/$cell.gds" "${rec#"$ROOT"/}/$cell.gds" "$cell" "$DRC" \
      "$(jq -r .release_tag "$ROOT/sim/pdk.json")" "$KAYOUT" "$report" || failed=1
  fi
  if [ "$failed" = 0 ]; then
    rm -rf "$scratch"
    echo "$cell: foundry main $(jq -c '.rule_counts.main' "$report"), sg13g2_maximal $(jq -c '.rule_counts.sg13g2_maximal' "$report") (record ${rec#"$ROOT"/})"
    jq -e --argjson rules "$RULES_JSON" \
      '[.rule_counts.main | to_entries[] | select(.key as $k | $rules | index($k)) | .value] | add // 0 | . == 0' "$report" >/dev/null \
      || { echo "analog-foundry-drc: $cell: a body-tie rule fired (${TIE_RULES[*]}); report kept for the record" >&2; return 1; }
    return 0
  fi
  cat "$scratch/main.log" "$scratch/full.log" >&2 2>/dev/null
  echo "analog-foundry-drc: $cell: the foundry runner failed or wrote no single report per run (logs under $scratch)" >&2
  return 1
}

FAIL=0 GAP=0
partitions="$(analog_cell_partitions)"
parts=("$@")
[ "${#parts[@]}" -gt 0 ] || read -ra parts <<<"$partitions"
for p in "${parts[@]}"; do
  case " $partitions " in
    *" $p "*) ;;
    *) echo "usage: analog-foundry-drc.sh [${partitions// /|} ...]" >&2; exit 2 ;;
  esac
  for cell_spec in "${ANALOG_CELLS[@]}" "${ANALOG_DRC_CELLS[@]}"; do
    IFS=$'\t' read -r part cell _ <<<"$cell_spec"
    [ "$part" = "$p" ] || continue
    run_cell "$part" "$cell"
    case $? in 0) ;; 3) GAP=1 ;; *) FAIL=1 ;; esac
  done
done
[ "$GAP" = 0 ] || { echo "analog-foundry-drc: tool or record gap" >&2; exit 3; }
[ "$FAIL" = 0 ] || exit 1
exit 0
