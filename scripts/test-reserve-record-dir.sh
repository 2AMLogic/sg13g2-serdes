#!/usr/bin/env bash
# test-reserve-record-dir.sh -- prove the record-directory reservation contract
# of the three digital layout writers (issue #219; the pnr/lvs half landed in
# #208, the erc half is the bug this closes) and of the five analog wrappers
# (issue #228: layout/analog/{pads,top,rx}/regen.sh and the TX core wrapper,
# which kept the check-then-mkdir pattern #219 removed; hbt-landing/regen.sh,
# issue #361): every record write goes through the exclusive reservation in
# scripts/klt-lib.sh, so a duplicate or racing launch cannot touch a saved
# record. The analog wrappers refuse an occupied destination with their
# historical exit 2 -- the third reserve_record_dir argument -- while the
# digital writers keep exit 1. Every writer names its record
# <date>-t<HHMMSS>-<sha> (issue #361): the UTC time infix keeps generation
# order equal to name order, which is how latest_record_dir picks the newest
# record (a bare <date>-<sha> can sort below an older same-day record).
#
# Script layer, per writer (pnr-regen.sh, lvs-regen.sh, erc-regen.sh), in a
# disposable git repo with a fixed clock (a PATH `date` shim prints one UTC
# day at a settable time of day, so every launch names the same record) and a
# mocked `uvx` standing in for klt (no EDA tool, no network, no PDK install):
#   naming: the first launch reserves
#           <records-root>/<date>-t<HHMMSS>-<short-sha> and writes its
#           complete record there;
#   retry:  a relaunch against the saved record exits 1 with the script's own
#           diagnostic and changes no byte of it (append-only holds);
#   race:   two concurrent launches -- exactly one reserves the record and,
#           for lvs/erc (whose reservation precedes the tool run), exactly one
#           reaches the tool at all. pnr-regen.sh runs its tool before the
#           reservation, so both launches are expected to reach it; a start
#   barrier keeps the race at the reservation, never in the shared .klt tree;
#   same-day: an earlier generation of the day left under the legacy
#           <date>-<sha> name beside a later one, latest_record_dir selects
#           the later one.
# Analog layer, per wrapper (pads, top, rx, tx-core, hbt-landing), in the same
# disposable repo with python stand-in generators (a GEN_LOG line per
# invocation and a mock record; the real python3 stays on PATH because the
# reservation itself needs it -- only the generator scripts are stubbed, and
# hbt-landing's `klt drc` calls hit a .venv/bin/klt stand-in):
#   naming: the first launch reserves <records-root>/<date>-t<HHMMSS>-<short-sha>
#           and writes its complete mock record there; an explicit <sha>
#           argument (pads/top/rx) or a caller-supplied outdir (TX) is
#           honoured;
#   preflight: top/rx exit 3 before reserving when their venv python is
#           missing (a TX run also drives a fresh relative outdir ending in a
#           slash under a missing parent);
#   retry:  a relaunch against the saved record exits 2 with the wrapper's
#           exact diagnostic, changes no byte of it and never calls the
#           generator;
#   race:   two concurrent launches -- exactly one reserves the record,
#           exits 0 and reaches the generator; the other exits 2;
#   same-day: pads, top, rx, hbt-landing and tx-core each prove that the
#           later of two generations on one UTC day is the one latest_record_dir
#           selects.
# Function layer, on scripts/klt-lib.sh sourced directly:
#   creation under a missing parent succeeds; a non-directory parent and a
#   dangling symlink at the destination each refuse with a diagnostic; the
#   occupied-destination refusal keeps a sentinel intact; the caller-requested
#   occupied status (2) is honoured while filesystem errors keep exit 1; a
#   trailing-slash destination reserves its final component and echoes the
#   argument unchanged in its diagnostic; two concurrent reservations of one
#   destination admit exactly one writer.
# Requires bash, git, jq and python3. Exit 0 = the contract holds.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$(cd "${HERE}/.." && pwd)"
FIXED_DATE=2038-01-19
TMP="$(mktemp -d)" || exit 1
trap 'rm -rf "$TMP"' EXIT
fail() {
  echo "test-reserve-record-dir: FAIL: $*" >&2
  echo "  artifacts kept under $TMP" >&2
  trap - EXIT
  exit 1
}
tree_hash() { ( cd "$1" && find . -type f -print0 | sort -z | xargs -0r sha256sum | sha256sum ); }

# --- disposable repo: the writers, their libs and inputs, nothing else
mkdir -p "$TMP/repo/scripts" "$TMP/repo/layout/digital" "$TMP/repo/layout/erc" \
         "$TMP/repo/layout/analog/pads" "$TMP/repo/layout/analog/top" \
         "$TMP/repo/layout/analog/rx" "$TMP/repo/layout/analog/tx/scripts" \
         "$TMP/repo/layout/analog/hbt-landing" \
         "$TMP/repo/.venv/bin" \
         "$TMP/bin" "$TMP/pdk/ihp-sg13g2/libs.ref/sg13g2_stdcell/lef" \
         "$TMP/pdk/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice"
cp "$SRC/scripts/klt-lib.sh" "$SRC/scripts/lvs-verdict-lib.sh" "$SRC/scripts/erc-fresh-lib.sh" \
   "$SRC/scripts/pnr-regen.sh" "$SRC/scripts/lvs-regen.sh" \
   "$SRC/scripts/erc-regen.sh" "$TMP/repo/scripts/"
cp "$SRC/layout/analog/layout_common.py" "$TMP/repo/layout/analog/"
cp "$SRC/layout/analog/pads/regen.sh" "$TMP/repo/layout/analog/pads/"
cp "$SRC/layout/analog/top/regen.sh" "$TMP/repo/layout/analog/top/"
cp "$SRC/layout/analog/rx/regen.sh" "$TMP/repo/layout/analog/rx/"
cp "$SRC/layout/analog/hbt-landing/regen.sh" "$TMP/repo/layout/analog/hbt-landing/"
cp "$SRC/layout/analog/tx/scripts/tx-core-regen.sh" "$TMP/repo/layout/analog/tx/scripts/"
cp "$SRC/layout/toolchain.json" "$TMP/repo/layout/"
cp "$SRC/layout/digital/place-and-route.request.json" \
   "$SRC/layout/digital/lvs.request.json" "$TMP/repo/layout/digital/"
cp "$SRC/layout/erc/digital.erc.json" "$TMP/repo/layout/erc/"
: > "$TMP/pdk/ihp-sg13g2/libs.ref/sg13g2_stdcell/lef/sg13g2_stdcell.lef"
: > "$TMP/pdk/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice"

# analog generator stand-ins: the wrappers exec their real python on these
# scripts, so the stubs log one GEN_LOG line per invocation and write a mock
# record into the reserved directory. <out-index> is where each generator's
# argv carries the output directory (pads/top/rx: 1; tx: 2, after the netlist).
analog_gen() { # analog_gen <dest> <tag> <out-index>
  cat > "$1" <<PY
import os
import sys

out = sys.argv[$3]
with open(os.environ["GEN_LOG"], "a") as log:
    log.write("$2 " + " ".join(sys.argv[1:]) + "\n")
os.makedirs(out, exist_ok=True)
with open(os.path.join(out, "mock_record.json"), "x") as rec:
    rec.write('{"status": "ok"}\n')
PY
}
analog_gen "$TMP/repo/layout/analog/pads/gen_pad_cells.py" pads-gen 1
analog_gen "$TMP/repo/layout/analog/top/gen_analog_top.py" top-gen 1
analog_gen "$TMP/repo/layout/analog/rx/gen_rx_cells.py" rx-gen 1
analog_gen "$TMP/repo/layout/analog/tx/gen_tx_core.py" tx-gen 2
cat > "$TMP/repo/layout/analog/hbt-landing/probe_hbt_landing.py" <<'PY'
import os
import sys

if sys.argv[1] == "--summary":
    sys.exit(0)
os.makedirs(sys.argv[1], exist_ok=True)
with open(os.path.join(sys.argv[1], "drc.request.json"), "x") as req:
    req.write("{}\n")
PY
# the top/rx/tx wrappers drive the repo-local venv python; point it at the
# real interpreter so only the generator scripts are mocked
ln -s "$(command -v python3)" "$TMP/repo/.venv/bin/python"

# fixed clock: the writers' record-name date is one fixed UTC day (the digital
# writers spell it -u +%Y-%m-%d, the analog ones -u +%F), at a time of day the
# same-day cases set through $TMP/clock (12:00:00 when absent); any other date
# call falls through to the real binary
cat > "$TMP/bin/date" <<EOF
#!/usr/bin/env bash
case "\$*" in
  "-u +%Y-%m-%d" | "-u +%F") echo "$FIXED_DATE" ;;
  "-u +%Y-%m-%d-t%H%M%S" | "-u +%F-t%H%M%S") echo "$FIXED_DATE-t\$(cat "$TMP/clock" 2>/dev/null || echo 120000)" ;;
  *) exec /usr/bin/date "\$@" ;;
esac
EOF

# mock uvx: klt stand-in. Logs each invocation (argv after the pin args) to
# \$KLT_LOG, then serves the subcommand the writer under test expects. PNR_GATE
# (a directory) turns place-and-route into a two-phase barrier: a call writes
# its build outputs only once PNR_GATE_N calls have STARTED (so every launch's
# earlier \`rm -rf .klt\` has already run) and returns only once PNR_GATE_N
# calls have WRITTEN -- concurrent launches always meet at the reservation.
cat > "$TMP/bin/uvx" <<'EOF'
#!/usr/bin/env bash
shift 4 # --quiet --from <pin> klt
echo "klt $*" >> "${KLT_LOG:?mock uvx: KLT_LOG unset}"
sub="${1:-}"; shift || true
gate_started() { mktemp -d "${PNR_GATE:?}/started.XXXXXX" >/dev/null; }
gate_written() { mktemp -d "${PNR_GATE:?}/written.XXXXXX" >/dev/null; }
gate_wait() { # gate_wait <started|written> -- until PNR_GATE_N markers exist
  local n=0
  while [ "$(ls -d "$PNR_GATE/$1".* 2>/dev/null | wc -l)" -lt "${PNR_GATE_N:?}" ]; do
    n=$((n + 1)); [ "$n" -gt 600 ] && { echo "mock uvx: gate $1 timeout" >&2; exit 9; }
    sleep 0.05
  done
}
case "$sub" in
  erc)
    if [ "${1:-}" = "--validate-spec" ]; then echo '{"status":"ok"}'; exit 0; fi
    echo '{"erc_status":"clean","erc_findings":[],"nets":[{"name":"VDD","matched_islands":1},{"name":"VSS","matched_islands":1}],"erc_coverage":{"checked":[],"skipped":[],"layers_in_stream_without_declaration":[]}}'
    exit 0 ;;
  place-and-route)
    req=""
    for a in "$@"; do case "$a" in *place-and-route.request.json) req="$a";; esac; done
    top="$(jq -r .hdl_toplevel "$req")"
    if [ -n "${PNR_GATE:-}" ]; then gate_started; gate_wait started; fi
    bld="$(dirname "$req")/.klt/place-and-route"
    mkdir -p "$bld"
    printf 'mock gds\n' >"$bld/$top.gds.tmp" && mv "$bld/$top.gds.tmp" "$bld/$top.gds"
    printf 'mock def\n' >"$bld/$top.def.tmp" && mv "$bld/$top.def.tmp" "$bld/$top.def"
    printf 'mock v\n'   >"$bld/$top.v.tmp"   && mv "$bld/$top.v.tmp"   "$bld/$top.v"
    if [ -n "${PNR_GATE:-}" ]; then gate_written; gate_wait written; fi
    echo '{"status":"ok","stage_reached":"route","worst_setup_slack_ns":0.10,"route_drc_violation_count":0,"antenna_violation_count":0}'
    exit 0 ;;
  extract)
    out=""; prev=""
    for a in "$@"; do [ "$prev" = "-o" ] && out="$a"; prev="$a"; done
    printf '* mock extracted layout netlist\n' >"$out"
    echo '{"status":"ok"}'
    exit 0 ;;
  lvs)
    echo '{"status":"match","engine":"netgen","environment":{"engine_version":"1.5.29"},"power_connectivity":{"status":"match"},"mismatch_count":0}'
    exit 0 ;;
  *) echo "mock uvx: unhandled klt subcommand ${sub:-<none>}" >&2; exit 9 ;;
esac
EOF
chmod +x "$TMP/bin/date" "$TMP/bin/uvx"
export PATH="$TMP/bin:$PATH" KLT_LOG="$TMP/klt.log" GEN_LOG="$TMP/gen.log" PDK_ROOT="$TMP/pdk"
: > "$KLT_LOG"
: > "$GEN_LOG"
cat > "$TMP/repo/.venv/bin/klt" <<'EOF'
#!/usr/bin/env bash
echo "klt $*" >> "${KLT_LOG:?mock klt: KLT_LOG unset}"
echo '{"status":"clean"}'
EOF
chmod +x "$TMP/repo/.venv/bin/klt"

git -C "$TMP/repo" init -q
git -C "$TMP/repo" add -A
git -C "$TMP/repo" -c user.name=test -c user.email=test@example.com \
  -c commit.gpgsign=false commit -qm fixture || fail "fixture commit failed"
SHA="$(git -C "$TMP/repo" rev-parse --short=7 HEAD)"
TOP="$(jq -r .hdl_toplevel "$TMP/repo/layout/digital/place-and-route.request.json")"

writer() { bash "$TMP/repo/scripts/$1"; }
awriter() { # awriter <script-under-repo> [args...] -- run an analog wrapper
  local script=$1
  shift
  bash "$TMP/repo/$script" "$@"
}
race_two() { # race_two <script> <out-prefix> -- two concurrent writer launches
  writer "$1" >"$TMP/$2.a.out" 2>"$TMP/$2.a.err" & RACE_A=$!
  writer "$1" >"$TMP/$2.b.out" 2>"$TMP/$2.b.err" & RACE_B=$!
  wait "$RACE_A"; RACE_SA=$?
  wait "$RACE_B"; RACE_SB=$?
}
races_exits_0_1() { # races_exits_0_1 <name> -- last race_two ended 0 and 1
  { [ "$RACE_SA" -eq 0 ] && [ "$RACE_SB" -eq 1 ]; } \
    || { [ "$RACE_SA" -eq 1 ] && [ "$RACE_SB" -eq 0 ]; } \
    || fail "$1: race exits were $RACE_SA/$RACE_SB (want one 0 and one 1)"
}
race_two_a() { # race_two_a <script-under-repo> <out-prefix> -- two concurrent analog launches
  awriter "$1" >"$TMP/$2.a.out" 2>"$TMP/$2.a.err" & RACE_A=$!
  awriter "$1" >"$TMP/$2.b.out" 2>"$TMP/$2.b.err" & RACE_B=$!
  wait "$RACE_A"; RACE_SA=$?
  wait "$RACE_B"; RACE_SB=$?
}
races_exits_0_2() { # races_exits_0_2 <name> -- last race_two_a ended 0 and 2
  { [ "$RACE_SA" -eq 0 ] && [ "$RACE_SB" -eq 2 ]; } \
    || { [ "$RACE_SA" -eq 2 ] && [ "$RACE_SB" -eq 0 ]; } \
    || fail "$1: race exits were $RACE_SA/$RACE_SB (want one 0 and one 2)"
}
race_one_refusal() { # race_one_refusal <name> <out-prefix> -- exactly one stderr refused
  [ "$(grep -l 'exists (records are append-only)' "$TMP/$2.a.err" "$TMP/$2.b.err" | wc -l)" -eq 1 ] \
    || fail "$1: race did not produce exactly one append-only refusal"
}
same_day_newest() {
  local name=$1 dir=$2 launch=$3 first later selected
  shift 3
  later="$dir/$FIXED_DATE-t130000-$SHA"
  first="$( . "$TMP/repo/scripts/klt-lib.sh"; latest_record_dir "$dir" )"
  mv "$first" "$dir/$FIXED_DATE-ffffff0"
  echo 130000 >"$TMP/clock"
  "$launch" "$@" >"$TMP/$name-sameday.out" 2>"$TMP/$name-sameday.err" \
    || fail "$name: later same-day generation failed: $(cat "$TMP/$name-sameday.err")"
  selected="$( . "$TMP/repo/scripts/klt-lib.sh"; latest_record_dir "$dir" )"
  [ "$selected" = "$later" ] \
    || fail "$name: latest_record_dir selected $selected (want the later same-day record $later)"
  rm -rf "$dir/$FIXED_DATE-ffffff0" "$TMP/clock"
}
analog_wrapper_checks() { # analog_wrapper_checks <name> <explicit-sha> [name-infix] -- the pads/top/rx record contract
  local name=$1 explicit=$2 infix="${3:-}" rc h0
  local wrapper="layout/analog/$name/regen.sh" gen="^$name-gen "
  local dir="$TMP/repo/layout/analog/$name/records"
  local rec="$dir/$FIXED_DATE$infix-$SHA"
  : > "$GEN_LOG"
  awriter "$wrapper" >"$TMP/${name}1.out" 2>"$TMP/${name}1.err" \
    || fail "$name: first launch failed: $(cat "$TMP/${name}1.err")"
  [ -d "$rec" ] || fail "$name: first launch reserved no record at $rec"
  [ -f "$rec/mock_record.json" ] || fail "$name: record missing the generator output"
  [ "$(find "$dir" -mindepth 1 -maxdepth 1 | wc -l)" -eq 1 ] || fail "$name: unexpected entries in records/"
  [ "$(grep -c "$gen" "$GEN_LOG")" -eq 1 ] || fail "$name: first launch reached the generator more than once"

  echo "do not touch" >"$rec/record.md"
  h0="$(tree_hash "$rec")"
  rc=0; awriter "$wrapper" >"$TMP/${name}2.out" 2>"$TMP/${name}2.err" || rc=$?
  [ "$rc" -eq 2 ] || fail "$name: relaunch against the saved record exited $rc (want 2)"
  grep -qx "regen.sh: $rec exists (records are append-only)" "$TMP/${name}2.err" \
    || fail "$name: relaunch diagnostic changed: $(cat "$TMP/${name}2.err")"
  [ "$(tree_hash "$rec")" = "$h0" ] || fail "$name: relaunch changed the saved record"
  [ "$(grep -c "$gen" "$GEN_LOG")" -eq 1 ] || fail "$name: relaunch reached the generator"

  awriter "$wrapper" "$explicit" >"$TMP/${name}3.out" 2>"$TMP/${name}3.err" \
    || fail "$name: explicit-sha launch failed: $(cat "$TMP/${name}3.err")"
  [ -d "$dir/$FIXED_DATE$infix-$explicit" ] || fail "$name: explicit sha lost from the record name"
  [ "$(grep -c "$gen" "$GEN_LOG")" -eq 2 ] || fail "$name: explicit-sha launch did not reach the generator exactly once"

  rm -rf "$dir"
  : > "$GEN_LOG"
  race_two_a "$wrapper" "$name-race"
  [ -d "$rec" ] || fail "$name: race reserved no record"
  [ "$(find "$dir" -mindepth 1 -maxdepth 1 | wc -l)" -eq 1 ] || fail "$name: race left more than the one record"
  [ -f "$rec/mock_record.json" ] || fail "$name: raced record missing the generator output"
  races_exits_0_2 "$name"
  race_one_refusal "$name" "$name-race"
  [ "$(grep -c "$gen" "$GEN_LOG")" -eq 1 ] \
    || fail "$name: race admitted $(grep -c "$gen" "$GEN_LOG") writers to the generator (want exactly 1)"
}
# --- pnr-regen.sh: naming, retry, race ---------------------------------------
# pnr-regen.sh preflights require_tool openroad; the flow itself goes through
# mock uvx, and the shim refuses any direct invocation.
cat > "$TMP/bin/openroad" <<'EOF'
#!/bin/sh
echo "test-reserve-record-dir: unexpected direct invocation of openroad" >&2
exit 1
EOF
chmod +x "$TMP/bin/openroad"
PNR_DIR="$TMP/repo/layout/digital/records"
PNR_REC="$PNR_DIR/$FIXED_DATE-t120000-$SHA"
writer pnr-regen.sh >"$TMP/pnr1.out" 2>"$TMP/pnr1.err" \
  || fail "pnr: first launch failed: $(cat "$TMP/pnr1.err")"
[ -d "$PNR_REC" ] || fail "pnr: first launch reserved no record at $PNR_REC"
for f in "$TOP.gds" "$TOP.def" "${TOP}_postroute.v" report.json; do
  [ -f "$PNR_REC/$f" ] || fail "pnr: record missing $f"
done
[ "$(jq -r .status "$PNR_REC/report.json")" = ok ] || fail "pnr: report.json is not the tool report"
[ "$(find "$PNR_DIR" -mindepth 1 -maxdepth 1 | wc -l)" -eq 1 ] || fail "pnr: unexpected entries in records/"
grep -q "wrote layout/digital/records/$FIXED_DATE-t120000-$SHA (stage_reached=route)" "$TMP/pnr1.out" \
  || fail "pnr: first launch stdout lost the record path"

echo "do not touch" >"$PNR_REC/record.md"
h0="$(tree_hash "$PNR_REC")"
rc=0; writer pnr-regen.sh >"$TMP/pnr2.out" 2>"$TMP/pnr2.err" || rc=$?
[ "$rc" -eq 1 ] || fail "pnr: relaunch against the saved record exited $rc (want 1)"
grep -q "pnr-regen.sh: $PNR_REC exists (records are append-only)" "$TMP/pnr2.err" \
  || fail "pnr: relaunch diagnostic changed: $(cat "$TMP/pnr2.err")"
[ "$(tree_hash "$PNR_REC")" = "$h0" ] || fail "pnr: relaunch changed the saved record"

rm -rf "$PNR_DIR"; mkdir -p "$PNR_DIR" "$TMP/pnr-gate"
: > "$KLT_LOG"
export PNR_GATE="$TMP/pnr-gate" PNR_GATE_N=2
race_two pnr-regen.sh pnr-race
unset PNR_GATE PNR_GATE_N
[ -d "$PNR_REC" ] || fail "pnr: race reserved no record"
[ "$(find "$PNR_DIR" -mindepth 1 -maxdepth 1 | wc -l)" -eq 1 ] || fail "pnr: race left more than the one record"
for f in "$TOP.gds" "$TOP.def" "${TOP}_postroute.v" report.json; do
  [ -f "$PNR_REC/$f" ] || fail "pnr: raced record missing $f"
done
races_exits_0_1 pnr
race_one_refusal pnr pnr-race
[ "$(grep -c '^klt place-and-route' "$KLT_LOG")" -eq 2 ] \
  || fail "pnr: race reached place-and-route $(grep -c '^klt place-and-route' "$KLT_LOG") times (the tool runs before the reservation; both launches reach it)"
same_day_newest pnr "$PNR_DIR" writer pnr-regen.sh
echo "test-reserve-record-dir: PASS: pnr-regen.sh (naming, retry refused untouched, race: one writer, later same-day generation selected)"

# --- lvs-regen.sh: naming, retry, race ---------------------------------------
# The openroad shim is gone from here on: lvs-regen.sh runs klt extract and
# klt lvs only, so with the harness offering no openroad of its own this
# section doubles as the proof that the flow needs none (#236).
rm -f "$TMP/bin/openroad"
LVS_DIR="$TMP/repo/layout/digital/lvs-records"
LVS_REC="$LVS_DIR/$FIXED_DATE-t120000-$SHA"
: > "$KLT_LOG"
writer lvs-regen.sh >"$TMP/lvs1.out" 2>"$TMP/lvs1.err" \
  || fail "lvs: first launch failed: $(cat "$TMP/lvs1.err")"
[ -d "$LVS_REC" ] || fail "lvs: first launch reserved no record at $LVS_REC"
for f in lvs.report.json lvs.request.json "$TOP.gate.spice"; do
  [ -f "$LVS_REC/$f" ] || fail "lvs: record missing $f"
done
[ -e "$LVS_REC/extract.json" ] && fail "lvs: large extract.json left behind"
[ "$(jq -r .status "$LVS_REC/lvs.report.json")" = match ] || fail "lvs: report is not the tool report"
[ "$(find "$LVS_DIR" -mindepth 1 -maxdepth 1 | wc -l)" -eq 1 ] || fail "lvs: unexpected entries in lvs-records/"
grep -q "wrote layout/digital/lvs-records/$FIXED_DATE-t120000-$SHA (klt lvs exit 0)" "$TMP/lvs1.out" \
  || fail "lvs: first launch stdout lost the record path"

echo "do not touch" >"$LVS_REC/record.md"
h0="$(tree_hash "$LVS_REC")"
rc=0; writer lvs-regen.sh >"$TMP/lvs2.out" 2>"$TMP/lvs2.err" || rc=$?
[ "$rc" -eq 1 ] || fail "lvs: relaunch against the saved record exited $rc (want 1)"
grep -q "lvs-regen: $LVS_REC exists (records are append-only)" "$TMP/lvs2.err" \
  || fail "lvs: relaunch diagnostic changed: $(cat "$TMP/lvs2.err")"
[ "$(tree_hash "$LVS_REC")" = "$h0" ] || fail "lvs: relaunch changed the saved record"

rm -rf "$LVS_DIR"; mkdir -p "$LVS_DIR"
: > "$KLT_LOG"
race_two lvs-regen.sh lvs-race
[ -d "$LVS_REC" ] || fail "lvs: race reserved no record"
[ "$(find "$LVS_DIR" -mindepth 1 -maxdepth 1 | wc -l)" -eq 1 ] || fail "lvs: race left more than the one record"
races_exits_0_1 lvs
race_one_refusal lvs lvs-race
[ "$(grep -c '^klt extract' "$KLT_LOG")" -eq 1 ] \
  || fail "lvs: race reached extract $(grep -c '^klt extract' "$KLT_LOG") times (the reservation precedes the tool; one writer only)"
[ "$(grep -c '^klt lvs ' "$KLT_LOG")" -eq 1 ] \
  || fail "lvs: race reached the compare $(grep -c '^klt lvs ' "$KLT_LOG") times (one writer only)"
same_day_newest lvs "$LVS_DIR" writer lvs-regen.sh
echo "test-reserve-record-dir: PASS: lvs-regen.sh (naming, retry refused untouched, race: one writer, later same-day generation selected)"

# --- erc-regen.sh: naming, retry, race (the check-then-mkdir bug of #219) ----
ERC_DIR="$TMP/repo/layout/digital/erc-records"
ERC_REC="$ERC_DIR/$FIXED_DATE-t120000-$SHA"
: > "$KLT_LOG"
writer erc-regen.sh >"$TMP/erc1.out" 2>"$TMP/erc1.err" \
  || fail "erc: first launch failed: $(cat "$TMP/erc1.err")"
[ -d "$ERC_REC" ] || fail "erc: first launch reserved no record at $ERC_REC"
cmp -s "$TMP/repo/layout/erc/digital.erc.json" "$ERC_REC/erc.spec.json" \
  || fail "erc: archived spec is not the supply spec"
[ "$(jq -r .erc_status "$ERC_REC/erc.report.json")" = clean ] || fail "erc: report is not the tool report"
[ "$(find "$ERC_DIR" -mindepth 1 -maxdepth 1 | wc -l)" -eq 1 ] || fail "erc: unexpected entries in erc-records/"
grep -q "wrote layout/digital/erc-records/$FIXED_DATE-t120000-$SHA (klt erc exit 0)" "$TMP/erc1.out" \
  || fail "erc: first launch stdout lost the record path"
[ "$(grep -c -- '--findings-only' "$KLT_LOG")" -eq 1 ] || fail "erc: first launch reached the tool more than once"

echo "do not touch" >"$ERC_REC/record.md"
h0="$(tree_hash "$ERC_REC")"
rc=0; writer erc-regen.sh >"$TMP/erc2.out" 2>"$TMP/erc2.err" || rc=$?
[ "$rc" -eq 1 ] || fail "erc: relaunch against the saved record exited $rc (want 1)"
grep -q "erc-regen: $ERC_REC exists (records are append-only)" "$TMP/erc2.err" \
  || fail "erc: relaunch diagnostic changed: $(cat "$TMP/erc2.err")"
[ "$(tree_hash "$ERC_REC")" = "$h0" ] || fail "erc: relaunch changed the saved record"

rm -rf "$ERC_DIR"; mkdir -p "$ERC_DIR"
: > "$KLT_LOG"
race_two erc-regen.sh erc-race
[ -d "$ERC_REC" ] || fail "erc: race reserved no record"
[ "$(find "$ERC_DIR" -mindepth 1 -maxdepth 1 | wc -l)" -eq 1 ] || fail "erc: race left more than the one record"
races_exits_0_1 erc
race_one_refusal erc erc-race
[ "$(grep -c -- '--findings-only' "$KLT_LOG")" -eq 1 ] \
  || fail "erc: race admitted $(grep -c -- '--findings-only' "$KLT_LOG") writers to the tool (want exactly 1)"
same_day_newest erc "$ERC_DIR" writer erc-regen.sh
echo "test-reserve-record-dir: PASS: erc-regen.sh (naming, retry refused untouched, race: one writer, later same-day generation selected)"

# --- layout/analog wrappers: naming, args, preflight, retry, race (#228) ------
# Shared shape per wrapper: a first write (one generator call, one complete
# mock record under <records>/<date>-t<HHMMSS>-<sha>), a retry against the saved
# record (exit 2, the wrapper's exact diagnostic, sentinel untouched,
# generator never called) and a race (one winner exits 0 and reaches the
# generator; the loser exits 2). pads/top/rx also prove the explicit <sha>
# argument, top/rx the interpreter preflight, TX a caller-supplied outdir.
# pads and top then prove the later same-day generation is the one selected
# (issue #361), as rx and tx-core do in their own sections.
analog_wrapper_checks pads cafefe0 "-t120000"
same_day_newest pads "$TMP/repo/layout/analog/pads/records" awriter layout/analog/pads/regen.sh
echo "test-reserve-record-dir: PASS: pads/regen.sh (naming, sha arg, retry refused untouched, race: one writer, later same-day generation selected)"

TOP_DIR="$TMP/repo/layout/analog/top/records"
rc=0
GEN_PYTHON="$TMP/no-such-python" bash "$TMP/repo/layout/analog/top/regen.sh" \
  >"$TMP/toppf.out" 2>"$TMP/toppf.err" || rc=$?
[ "$rc" -eq 3 ] || fail "top: missing interpreter exited $rc (want 3)"
grep -q "regen.sh: $TMP/no-such-python missing; run scripts/setup-env.sh first" "$TMP/toppf.err" \
  || fail "top: preflight diagnostic changed: $(cat "$TMP/toppf.err")"
[ ! -e "$TOP_DIR" ] || fail "top: preflight refusal reserved a record"

analog_wrapper_checks top cafefe1 "-t120000"
same_day_newest top "$TMP/repo/layout/analog/top/records" awriter layout/analog/top/regen.sh
echo "test-reserve-record-dir: PASS: top/regen.sh (preflight, naming, sha arg, retry refused untouched, race: one writer, later same-day generation selected)"

RX_DIR="$TMP/repo/layout/analog/rx/records"
mv "$TMP/repo/.venv/bin/python" "$TMP/repo/.venv/bin/python.off"
rc=0; awriter layout/analog/rx/regen.sh >"$TMP/rxpf.out" 2>"$TMP/rxpf.err" || rc=$?
mv "$TMP/repo/.venv/bin/python.off" "$TMP/repo/.venv/bin/python"
[ "$rc" -eq 3 ] || fail "rx: missing interpreter exited $rc (want 3)"
grep -q "regen.sh: $TMP/repo/.venv/bin/python missing; run scripts/setup-env.sh first" "$TMP/rxpf.err" \
  || fail "rx: preflight diagnostic changed: $(cat "$TMP/rxpf.err")"
[ ! -e "$RX_DIR" ] || fail "rx: preflight refusal reserved a record"

analog_wrapper_checks rx cafefe2 "-t120000"
echo "test-reserve-record-dir: PASS: rx/regen.sh (preflight, naming, sha arg, retry refused untouched, race: one writer)"

# two rx generations on one UTC day: the later one must be the one latest_record_dir
# selects, even when its short sha sorts below the earlier record's and below a
# legacy <date>-<sha> record
mkdir -p "$RX_DIR/$FIXED_DATE-ffffff0"
echo 130000 >"$TMP/clock"
awriter layout/analog/rx/regen.sh >"$TMP/rx5.out" 2>"$TMP/rx5.err" \
  || fail "rx: second same-day generation failed: $(cat "$TMP/rx5.err")"
RX_REC2="$RX_DIR/$FIXED_DATE-t130000-$SHA"
[ -d "$RX_REC2" ] || fail "rx: second same-day generation reserved no record"
( . "$TMP/repo/scripts/klt-lib.sh"; [ "$(latest_record_dir "$RX_DIR")" = "$RX_REC2" ] ) \
  || fail "rx: latest_record_dir did not select the later same-day record"
rm -rf "$RX_DIR/$FIXED_DATE-ffffff0" "$RX_REC2" "$TMP/clock"

TX_DIR="$TMP/repo/layout/analog/tx/records"
TX_REC="$TX_DIR/$FIXED_DATE-t120000-$SHA"
: > "$GEN_LOG"
awriter layout/analog/tx/scripts/tx-core-regen.sh >"$TMP/tx1.out" 2>"$TMP/tx1.err" \
  || fail "tx: first launch failed: $(cat "$TMP/tx1.err")"
[ -d "$TX_REC" ] || fail "tx: first launch reserved no record at $TX_REC"
[ -f "$TX_REC/mock_record.json" ] || fail "tx: record missing the generator output"
grep -q "wrote $TX_REC" "$TMP/tx1.out" || fail "tx: first launch stdout lost the record path"
[ "$(grep -c '^tx-gen ' "$GEN_LOG")" -eq 1 ] || fail "tx: first launch reached the generator more than once"

echo "do not touch" >"$TX_REC/record.md"
h0="$(tree_hash "$TX_REC")"
rc=0; awriter layout/analog/tx/scripts/tx-core-regen.sh >"$TMP/tx2.out" 2>"$TMP/tx2.err" || rc=$?
[ "$rc" -eq 2 ] || fail "tx: relaunch against the saved record exited $rc (want 2)"
grep -qx "tx-core-regen: $TX_REC exists (records are append-only)" "$TMP/tx2.err" \
  || fail "tx: relaunch diagnostic changed: $(cat "$TMP/tx2.err")"
[ "$(tree_hash "$TX_REC")" = "$h0" ] || fail "tx: relaunch changed the saved record"
[ "$(grep -c '^tx-gen ' "$GEN_LOG")" -eq 1 ] || fail "tx: relaunch reached the generator"

# two generations on one UTC day: the later one must be the one latest_record_dir
# selects, even when its short sha sorts below the earlier record's and below a
# legacy <date>-<sha> record
mkdir -p "$TX_DIR/$FIXED_DATE-ffffff0"
echo 130000 >"$TMP/clock"
awriter layout/analog/tx/scripts/tx-core-regen.sh >"$TMP/tx5.out" 2>"$TMP/tx5.err" \
  || fail "tx: second same-day generation failed: $(cat "$TMP/tx5.err")"
TX_REC2="$TX_DIR/$FIXED_DATE-t130000-$SHA"
[ -d "$TX_REC2" ] || fail "tx: second same-day generation reserved no record"
( . "$TMP/repo/scripts/klt-lib.sh"; [ "$(latest_record_dir "$TX_DIR")" = "$TX_REC2" ] ) \
  || fail "tx: latest_record_dir did not select the later same-day record"
rm -rf "$TX_DIR/$FIXED_DATE-ffffff0" "$TX_REC2" "$TMP/clock"

# caller-supplied outdir: fresh, relative, trailing slash, missing parent
( cd "$TMP/repo" && bash layout/analog/tx/scripts/tx-core-regen.sh fresh/rel-out/ ) \
  >"$TMP/tx3.out" 2>"$TMP/tx3.err" \
  || fail "tx: relative-outdir launch failed: $(cat "$TMP/tx3.err")"
[ -f "$TMP/repo/fresh/rel-out/mock_record.json" ] \
  || fail "tx: fresh relative outdir under a missing parent not reserved/written"
grep -q " fresh/rel-out/ " "$GEN_LOG" || fail "tx: generator saw the wrong outdir"
rc=0
( cd "$TMP/repo" && bash layout/analog/tx/scripts/tx-core-regen.sh fresh/rel-out/ ) \
  >"$TMP/tx4.out" 2>"$TMP/tx4.err" || rc=$?
[ "$rc" -eq 2 ] || fail "tx: relative-outdir relaunch exited $rc (want 2)"
grep -qx "tx-core-regen: fresh/rel-out/ exists (records are append-only)" "$TMP/tx4.err" \
  || fail "tx: relative-outdir diagnostic changed: $(cat "$TMP/tx4.err")"

rm -rf "$TX_DIR"
: > "$GEN_LOG"
race_two_a layout/analog/tx/scripts/tx-core-regen.sh tx-race
[ -d "$TX_REC" ] || fail "tx: race reserved no record"
[ "$(find "$TX_DIR" -mindepth 1 -maxdepth 1 | wc -l)" -eq 1 ] || fail "tx: race left more than the one record"
[ -f "$TX_REC/mock_record.json" ] || fail "tx: raced record missing the generator output"
races_exits_0_2 tx
race_one_refusal tx tx-race
[ "$(grep -c '^tx-gen ' "$GEN_LOG")" -eq 1 ] \
  || fail "tx: race admitted $(grep -c '^tx-gen ' "$GEN_LOG") writers to the generator (want exactly 1)"
echo "test-reserve-record-dir: PASS: tx-core-regen.sh (naming, outdir arg, retry refused untouched, race: one writer)"

HBTL_DIR="$TMP/repo/layout/analog/hbt-landing/records"
HBTL_REC="$HBTL_DIR/$FIXED_DATE-t120000-$SHA"
: > "$KLT_LOG"
awriter layout/analog/hbt-landing/regen.sh >"$TMP/hbtl1.out" 2>"$TMP/hbtl1.err" \
  || fail "hbt-landing: first launch failed: $(cat "$TMP/hbtl1.err")"
[ -d "$HBTL_REC" ] || fail "hbt-landing: first launch reserved no record at $HBTL_REC"
for mode in plain stubs; do
  [ -f "$HBTL_REC/$mode/drc.report.json" ] || fail "hbt-landing: record missing $mode/drc.report.json"
done
[ "$(jq -r .status "$HBTL_REC/plain/drc.report.json")" = clean ] || fail "hbt-landing: drc.report.json is not the tool report"
[ "$(find "$HBTL_DIR" -mindepth 1 -maxdepth 1 | wc -l)" -eq 1 ] || fail "hbt-landing: unexpected entries in records/"
grep -q "wrote $HBTL_REC" "$TMP/hbtl1.out" || fail "hbt-landing: first launch stdout lost the record path"
[ "$(grep -c '^klt drc ' "$KLT_LOG")" -eq 2 ] \
  || fail "hbt-landing: first launch reached drc $(grep -c '^klt drc ' "$KLT_LOG") times (want exactly 2: plain and stubs)"
same_day_newest hbt-landing "$HBTL_DIR" awriter layout/analog/hbt-landing/regen.sh
echo "test-reserve-record-dir: PASS: hbt-landing/regen.sh (naming, later same-day generation selected)"

# --- scripts/klt-lib.sh reserve_record_dir, sourced directly -----------------
FN="$TMP/fn"
fn_checks() (
  # shellcheck source=scripts/klt-lib.sh
  . "$SRC/scripts/klt-lib.sh"
  local d out rc
  d="$FN/deep/missing/records/2038-01-19-abc1234"
  reserve_record_dir "$d" fn-pref || { echo "creation under a missing parent refused"; return 1; }
  [ -d "$d" ] || { echo "destination not created under a missing parent"; return 1; }
  echo sentinel >"$d/record.md"
  out="$(reserve_record_dir "$d" fn-pref 2>&1)"; rc=$?
  [ "$rc" -ne 0 ] || { echo "occupied destination admitted"; return 1; }
  case "$out" in
    "fn-pref: $d exists (records are append-only)") ;;
    *) echo "occupied-destination diagnostic: $out"; return 1 ;;
  esac
  grep -qx sentinel "$d/record.md" || { echo "occupied-destination refusal touched the sentinel"; return 1; }
  touch "$FN/afile"
  d="$FN/afile/under/2038-01-19-abc1234"
  out="$(reserve_record_dir "$d" fn-pref 2>&1)"; rc=$?
  [ "$rc" -ne 0 ] || { echo "non-directory parent admitted"; return 1; }
  [ ! -e "$d" ] || { echo "non-directory parent produced a destination"; return 1; }
  case "$out" in
    "fn-pref: "*) ;;
    *) echo "filesystem-error diagnostic lost its prefix: $out"; return 1 ;;
  esac
  case "$out" in
    *"exists (records are append-only)"*) echo "filesystem error reported as an append-only duplicate: $out"; return 1 ;;
  esac
  mkdir -p "$FN/rec2"
  ln -s nowhere "$FN/rec2/dangling"
  out="$(reserve_record_dir "$FN/rec2/dangling" fn-pref 2>&1)"; rc=$?
  [ "$rc" -ne 0 ] || { echo "dangling symlink at the destination admitted"; return 1; }
  case "$out" in
    *"exists (records are append-only)"*) ;;
    *) echo "dangling-symlink diagnostic: $out"; return 1 ;;
  esac
  # caller-requested occupied status (#228): the analog writers' exit 2
  d="$FN/slash/2038-01-19-abc1234/"
  reserve_record_dir "$d" fn-pref || { echo "trailing-slash destination refused"; return 1; }
  [ -d "$FN/slash/2038-01-19-abc1234" ] || { echo "trailing-slash destination not created"; return 1; }
  out="$(reserve_record_dir "$d" fn-pref 2 2>&1)"; rc=$?
  [ "$rc" -eq 2 ] || { echo "occupied destination with a status request exited $rc (want 2)"; return 1; }
  case "$out" in
    "fn-pref: $d exists (records are append-only)") ;;
    *) echo "trailing-slash occupied diagnostic: $out"; return 1 ;;
  esac
  [ -z "$(ls -A "$FN/slash/2038-01-19-abc1234")" ] \
    || { echo "trailing-slash occupied refusal left files in the record"; return 1; }
  out="$(reserve_record_dir "$FN/afile/under2/x" fn-pref 2 2>&1)"; rc=$?
  [ "$rc" -eq 1 ] || { echo "filesystem error took the occupied status: rc=$rc (want 1)"; return 1; }
  case "$out" in
    "fn-pref: mkdir: "*) ;;
    *) echo "filesystem-error diagnostic lost its mkdir shape: $out"; return 1 ;;
  esac
)
mkdir -p "$FN"
fn_checks_out="$(fn_checks)" || fail "reserve_record_dir: ${fn_checks_out:-function contract broken}"

mkdir -p "$FN/race"
fn_one() { bash -c 'ROOT=$1; . "$ROOT/scripts/klt-lib.sh"; reserve_record_dir "$2" fn-pref && echo WON' _ "$SRC" "$FN/race/records/2038-01-19-race1234"; }
fn_one >"$FN/r1.out" 2>"$FN/r1.err" & p1=$!
fn_one >"$FN/r2.out" 2>"$FN/r2.err" & p2=$!
wait "$p1"; wait "$p2"
[ "$(cat "$FN/r1.out" "$FN/r2.out" | grep -c WON)" -eq 1 ] \
  || fail "reserve_record_dir: concurrent reservations did not admit exactly one writer"
[ -d "$FN/race/records/2038-01-19-race1234" ] || fail "reserve_record_dir: concurrent reservations created no destination"
echo "test-reserve-record-dir: PASS: reserve_record_dir (missing parent, sentinel intact, fs errors, occupied status, trailing slash, race: one writer)"

echo "test-reserve-record-dir: all eight writers and the shared reservation hold the contract"
