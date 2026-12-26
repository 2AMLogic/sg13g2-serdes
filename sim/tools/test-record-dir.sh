#!/usr/bin/env bash
# test-record-dir.sh -- prove the record-directory reservation contract (issue #202).
#
# Runs sim/{rx,tx,smoke} in a disposable git repo with a fixed clock (a PATH
# `date` shim printing one timestamp, so every launch names the same record)
# and a mock `klt` that logs each invocation with its working directory, writes
# pid-tagged sentinel stderr and exits 1 for `sim` subcommands (exit 0
# otherwise, so the netlist preflight passes). Per runner (rx, rx offset, smoke,
# tx hbt, tx mos, tx vce) it checks:
#   naming: the first launch reserves records/<ts>-<short-SHA>[-mos] and saves
#           the failed run's stderr and exit log there;
#   capture: every request is submitted from the runner's directory (rx offset:
#           the inputs/ snapshot staged inside its record, issue #457) and has
#           its `exit=1` line in that log;
#   retry:  a same-second relaunch exits nonzero before invoking klt and
#           changes no byte of the saved record (append-only holds);
#   race:   two concurrent launches on a fresh id -- only one reaches `klt sim`.
# run_sim_request, the per-request capture behind those loops, is then called
# directly: it runs from the request directory, files the report, stderr and
# exit line under the renderers' names, and returns the simulator's own status.
# No PDK, no batch fleet: bash, git and python3 only. Exit 0 = all checks hold.
set -uo pipefail
HERE="$(CDPATH='' cd -- "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "${HERE}/../.." && pwd)"
FIXED_TS=20380119-031408
TMP_ROOT="$(CDPATH='' cd -- "${TMPDIR:-/tmp}" && pwd -P)" || exit 1
# Brackets in the fixture path exercise literal working-directory comparisons.
TMP="$(mktemp -d "${TMP_ROOT%/}/test-record-dir[1].XXXXXXXX")" || exit 1
trap 'rm -rf "$TMP"' EXIT
fail() {
  echo "test-record-dir: FAIL: $*" >&2
  echo "  artifacts kept under $TMP" >&2
  trap - EXIT
  exit 1
}

# --- disposable repo: the runners, their inputs, and nothing else ----------
mkdir -p "$TMP/repo/sim/tools" "$TMP/repo/sim/rx/tools" "$TMP/repo/sim/tx" \
         "$TMP/repo/sim/smoke" "$TMP/repo/design/rx/netlists" "$TMP/repo/layout/analog" \
         "$TMP/repo/scripts" "$TMP/bin"
cp "$REPO/scripts/klt-lib.sh" "$TMP/repo/scripts/"
cp "$REPO/sim/tools/record-dir.sh" "$REPO/sim/tools/record_common.py" \
   "$REPO/sim/tools/build-osdi.sh" "$TMP/repo/sim/tools/"
cp "$REPO/sim/pdk.json" "$TMP/repo/sim/"
cp "$REPO/layout/toolchain.json" "$TMP/repo/layout/"
# no design/*/*.sch: check-netlists.sh (the rx preflight) is a no-op exit 0
cp "$REPO/design/check-netlists.sh" "$TMP/repo/design/"
cp "$REPO/sim/rx/run_sizing.sh" "$TMP/repo/sim/rx/"
cp "$REPO/sim/rx/tools/make_record.py" "$TMP/repo/sim/rx/tools/"
cp "$REPO"/sim/rx/*.request.json "$TMP/repo/sim/rx/"
# rx offset stages its inputs with the real gen_requests.py --stage-offset,
# which checks each deck against the generator and needs these cells and modules
cp "$REPO/sim/rx/tools/gen_requests.py" "$REPO/sim/rx/tools/make_record_offset.py" "$TMP/repo/sim/rx/tools/"
cp "$REPO"/sim/rx/latch_offset*.sp "$REPO/sim/rx/hbt_mismatch_indep.sp" "$TMP/repo/sim/rx/"
cp "$REPO"/sim/tools/{gen_common,hbt_corners,mos_corners}.py "$TMP/repo/sim/tools/"
cp "$REPO/layout/analog/rx_resistors.py" "$TMP/repo/layout/analog/"
cp "$REPO"/design/rx/netlists/{latch_cml,clk_buf_quad,ctle}.spice "$TMP/repo/design/rx/netlists/"
cp "$REPO/sim/tx/run_sizing.sh" "$TMP/repo/sim/tx/"
cp "$REPO/sim/tx/make_record.py" "$REPO/sim/tx/make_record_mos.py" "$REPO/sim/tx/make_record_vce.py" "$TMP/repo/sim/tx/"
# every request the TX runner names (hbt: 6 sizing, mos: 3 MOS cells, vce: 6 + 2)
cp "$REPO"/sim/tx/tx_sizing_*.request.json "$REPO"/sim/tx/tx_mos_*.request.json \
   "$TMP/repo/sim/tx/"
cp "$REPO/sim/smoke/run_smoke.sh" "$REPO/sim/smoke/make_record.py" "$TMP/repo/sim/smoke/"
cp "$REPO"/sim/smoke/*.request.json "$TMP/repo/sim/smoke/"

# fixed clock: every `date` the runners run prints FIXED_TS
printf '#!/usr/bin/env bash\necho %s\n' "$FIXED_TS" > "$TMP/bin/date"
# mock klt: log the argv and the directory it ran from; `sim` writes pid-tagged
# sentinel stderr (so an overwrite by a relaunch is visible in the record tree
# hash) and exits 1
cat > "$TMP/bin/klt" <<'EOF'
#!/usr/bin/env bash
echo "klt $* # cwd=$PWD" >> "${KLT_LOG:?mock klt: KLT_LOG unset}"
[ "${1:-}" = sim ] || exit 0
echo "mock klt sim failure sentinel stderr pid=$$" >&2
exit 1
EOF
chmod +x "$TMP/bin/date" "$TMP/bin/klt"
export PATH="$TMP/bin:$PATH" KLT_LOG="$TMP/klt.log" PDK_ROOT="$TMP/pdk-root"
mkdir -p "$PDK_ROOT"
: > "$KLT_LOG"

git -C "$TMP/repo" init -q
git -C "$TMP/repo" add -A
git -C "$TMP/repo" -c user.name=test -c user.email=test@example.com \
  -c commit.gpgsign=false commit -qm fixture || fail "fixture commit failed"
SHA="$(git -C "$TMP/repo" rev-parse --short HEAD)"

sim_calls() { grep -c '^klt sim ' "$KLT_LOG"; }
sim_cwds() { grep '^klt sim ' "$KLT_LOG" | sed 's/.* # cwd=//'; }
sim_requests() { grep '^klt sim ' "$KLT_LOG" | sed 's/ # cwd=.*//' | awk '{print $NF}'; }
tree_hash() { ( cd "$1" && find . -type f -print0 | sort -z | xargs -0r sha256sum | sha256sum ); }

check_runner() { # check_runner <name> <script> [set-arg] [id-suffix] [sim-calls-per-launch] [staged]
  local name="$1" script="$2" arg="${3:-}" suffix="${4:-}" sims="${5:-}" staged="${6:-}"
  local dir rec out err h0 nerr bad e pa pb sa sb where observed expected
  local cmd=(bash "$TMP/repo/$script")
  [ -n "$arg" ] && cmd+=("$arg")
  dir="$TMP/repo/$(dirname "$script")/records"
  rec="$dir/${FIXED_TS}-${SHA}${suffix}"
  out="$TMP/${name}.out"; err="$TMP/${name}.err"
  # where each request is submitted from: the runner's own directory, or for a
  # staged set the inputs/ snapshot inside its record (rx offset, issue #457)
  where="$TMP/repo/$(dirname "$script")"
  [ -n "$staged" ] && where="${rec}/inputs"

  # naming + evidence saved: the record is named as ever, holding the failed
  # run's stderr and exit log (tx hbt and tx mos share this records root, so
  # the sibling set's same-second record may sit beside it)
  : > "$KLT_LOG"
  "${cmd[@]}" >"$out" 2>"$err"
  [ -d "$rec" ] || fail "$name: first launch reserved no record at $rec"
  bad=""
  shopt -s nullglob
  for e in "$dir"/* "$dir"/.[!.]* "$dir"/..?*; do
    case "${e##*/}" in
      "${FIXED_TS}-${SHA}"|"${FIXED_TS}-${SHA}-mos"|"${FIXED_TS}-${SHA}-vce"|"${FIXED_TS}-${SHA}-latch-offset") ;;
      *) bad="${bad:+$bad }${e##*/}" ;;
    esac
  done
  shopt -u nullglob
  [ -z "$bad" ] || fail "$name: records/ holds unexpected entries: $bad"
  [ "$(sim_calls)" -eq "$sims" ] \
    || fail "$name: first launch made $(sim_calls) klt sim calls, expected $sims"
  nerr="$(find "$rec" -name '*.stderr.txt' | wc -l)"
  [ "$nerr" -eq "$sims" ] || fail "$name: record holds $nerr stderr files, expected $sims"
  grep -rq "sentinel stderr" "$rec" || fail "$name: sentinel stderr not saved in the record"

  # capture: every request ran from $where, and the exit log holds one line
  # per submitted request, in order
  observed="$(sim_cwds | sort -u)"
  [ "$observed" = "$where" ] || fail "$name: klt sim ran from ${observed}, expected ${where}"
  expected="$(sim_requests | sed 's/\.request\.json$//' | sed 's/$/ exit=1/')"
  [ "$(cat "${rec}/exit-codes.txt")" = "${expected}" ] \
    || fail "$name: exit log is not one 'exit=1' line per submitted request: $(tr '\n' ';' < "${rec}/exit-codes.txt")"

  # same-second relaunch: refuse nonzero, invoke no klt, change no byte
  h0="$(tree_hash "$rec")"
  : > "$KLT_LOG"
  if "${cmd[@]}" >"$out" 2>"$err"; then
    fail "$name: same-second relaunch exited 0"
  fi
  if [ -s "$KLT_LOG" ]; then
    fail "$name: same-second relaunch invoked klt before refusing: $(cat "$KLT_LOG")"
  fi
  [ "$(tree_hash "$rec")" = "$h0" ] \
    || fail "$name: same-second relaunch changed the saved record $rec"
  grep -q "record-dir:" "$err" \
    || fail "$name: same-second relaunch did not report the reservation refusal"

  # concurrent launches on a fresh id: exactly one reaches klt sim
  rm -rf "$dir"; mkdir -p "$dir"
  : > "$KLT_LOG"
  "${cmd[@]}" >"$out.a" 2>"$err.a" &
  pa=$!
  "${cmd[@]}" >"$out.b" 2>"$err.b" &
  pb=$!
  wait "$pa"; sa=$?
  wait "$pb"; sb=$?
  [ -d "$rec" ] || fail "$name: concurrent launches reserved no record"
  if [ "$(sim_calls)" -ne "$sims" ]; then
    # artifacts die with the CI runner, so make the red self-explaining
    {
      echo "--- race diagnostics: $name (a/b = the two concurrent launches)"
      echo "--- launch pids/exits: a=$pa exit=$sa  b=$pb exit=$sb (loser must exit 3)"
      echo "--- klt log:"; cat "$KLT_LOG"
      echo "--- ls -la $dir:"; ls -la "$dir"
      echo "--- ls -la $rec (record dir, hidden entries included):"
      ls -la "$rec"
      echo "--- mkdir resolution in this PATH: $(type -a mkdir 2>&1 | tr '\n' ' ')"
      echo "--- fixture fs: $(stat -f -c %T "$TMP" 2>&1)"
      echo "--- exit-codes files:"; find "$dir" -name exit-codes.txt -print -exec cat {} \;
      for p in a b; do
        echo "--- launch $p stdout:"; cat "$out.$p"
        echo "--- launch $p stderr:"; cat "$err.$p"
      done
      echo "--- HEAD short sha now: $(git -C "$TMP/repo" rev-parse --short HEAD 2>&1) (fixture: $SHA)"
    } >&2
    fail "$name: concurrent launches made $(sim_calls) klt sim calls, expected exactly $sims (one launcher)"
  fi
  echo "test-record-dir: PASS: $name (naming, capture from ${where#"$TMP/repo/"}, retry refused untouched, race: one launcher)"
}

check_runner rx        sim/rx/run_sizing.sh   ""      ""                5
check_runner rx-offset sim/rx/run_sizing.sh   offset  "-latch-offset"   4 staged
check_runner smoke     sim/smoke/run_smoke.sh ""      ""                3
check_runner tx-hbt    sim/tx/run_sizing.sh   ""      ""                6
check_runner tx-mos    sim/tx/run_sizing.sh   mos     "-mos"            3
check_runner tx-vce    sim/tx/run_sizing.sh   vce     "-vce"            8

# --- run_sim_request: the per-request capture behind those loops, called directly
# The runners' renderers fail on a missing report, so the exit status of a
# runner cannot show whether the simulator's own status came back; this can.
REPO_DIR="$TMP/repo"
# shellcheck source=record-dir.sh
. "$REPO_DIR/sim/tools/record-dir.sh"
# Stand-in simulator: records its argv, directory and request contents,
# writes to both streams, and exits as told.
cat > "$TMP/bin/fake-sim" <<'EOF'
#!/usr/bin/env bash
report=""
prev=""
for a in "$@"; do
  [ "$prev" = --report-out ] && report="$a"
  prev="$a"
done
request="$(cat -- "$prev")" || exit 8
printf '{"argv":"%s","cwd":"%s","request":%s}\n' "$*" "$PWD" "$request" > "$report"
echo "fake-sim stdout"
echo "fake-sim stderr" >&2
exit "${FAKE_SIM_EXIT:-0}"
EOF
chmod +x "$TMP/bin/fake-sim"
cd "$TMP/repo" || exit 1
rec="$(reserve_sim_record_dir 'test records')" || fail "could not reserve a relative record directory"
# A matching path under the request directory would silently accept misplaced evidence.
mkdir -p "requests/$rec" "$TMP/alternate/requests" || exit 1
printf '%s\n' '{"source":"caller"}' > requests/example.request.json
printf '%s\n' '{"source":"alternate"}' > "$TMP/alternate/requests/example.request.json"
# CDPATH offers another request with the same name. A separate Bash process
# keeps errexit active in the helper even though this test inspects its status.
for st in 0 1 3 7; do
  r=0
  line="$(REPO_DIR="$REPO_DIR" CDPATH="$TMP/alternate" FAKE_SIM_EXIT="$st" bash -e -c '
    . "$REPO_DIR/sim/tools/record-dir.sh"
    run_sim_request requests "$1" example fake-sim --backend batch
  ' bash "$rec")" || r=$?
  [ "${r}" -eq "${st}" ] || fail "run_sim_request: returned ${r} for a simulator exit ${st}"
  [ "${line}" = "example exit=${st}" ] \
    || fail "run_sim_request: printed '${line}', expected only 'example exit=${st}'"
done
rmdir "requests/$rec" || fail "run_sim_request: evidence written under the request directory"
[ "$(cat "$rec/exit-codes.txt")" = $'example exit=0\nexample exit=1\nexample exit=3\nexample exit=7' ] \
  || fail "run_sim_request: exit log is not one appended line per run: $(tr '\n' ';' < "$rec/exit-codes.txt")"
[ "$(cat "$rec/example.stderr.txt")" = "fake-sim stderr" ] || fail "run_sim_request: simulator stderr not kept"
expected_report="$(printf '{"argv":"--backend batch --report-out %s example.request.json","cwd":"%s","request":{"source":"caller"}}' \
  "$PWD/$rec/example.report.json" "$PWD/requests")"
[ "$(cat "$rec/example.report.json")" = "$expected_report" ] \
  || fail "run_sim_request: expected the caller's request and report path: $(cat "$rec/example.report.json")"
echo "test-record-dir: PASS: run_sim_request (caller-relative paths, report and stderr capture, exit logging under errexit)"
echo "test-record-dir: all runners hold the reservation contract"
