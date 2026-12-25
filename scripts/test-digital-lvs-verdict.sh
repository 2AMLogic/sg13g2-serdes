#!/usr/bin/env bash
# test-digital-lvs-verdict.sh -- prove scripts/lvs-regen.sh and
# scripts/check-lvs-fresh.sh pass ONE verdict on a digital-partition LVS
# report (issue #313): the writer used to test only the overall status while
# the checker also required power connectivity to match, so a report the
# writer exited 0 on was rejected by the very next check.
#
# Runs both scripts in a disposable git repo with a mocked uvx standing in
# for klt that replays the newest committed digital LVS report, one fixture
# per case (only the two verdict fields and the reference hash binding are
# rewritten); the record the writer saves is the one the checker then reads.
# No EDA tool, no network, no real PDK.
#   status / power     writer   checker
#   match / match         0        0   (checker reaches klt lvs --check)
#   match / unchecked     1        1   (writer used to exit 0)
#   match / mismatch      1        1   (writer used to exit 0)
#   mismatch / match      1        1
# In every rejected case the report the writer saved is still on disk with
# the rejected verdict in it, and the checker never reaches klt. The
# checker's other legs are pinned: a newer place-and-route record is exit 3
# STALE before klt; --rerun reaches klt lvs --check with --rerun and needs
# the stdcell SPICE sentinel (exit 3 without it); klt's own --check exit
# code passes through; a missing record is exit 1.
# Requires bash, git, jq and sha256sum. Exit 0 = the contract holds.
set -uo pipefail
unset PDK
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$(cd "$HERE/.." && pwd)"
TMP="$(mktemp -d)" || exit 1
trap 'rm -rf "$TMP"' EXIT
fail() { echo "test-digital-lvs-verdict: FAIL: $*" >&2; exit 1; }
# shellcheck source=scripts/klt-lib.sh
. "$SRC/scripts/klt-lib.sh" # latest_record_dir

CREC="$(latest_record_dir "$SRC/layout/digital/lvs-records")"
[ -n "$CREC" ] && [ -f "$CREC/lvs.report.json" ] || fail "no committed digital LVS record"
R="$TMP/repo"
PREC="$R/layout/digital/records/2038-01-19-fixture"
PDK_IN_REPO="$R/.cache/pdk/IHP-Open-PDK-0.3.0"
FIXTURE="$TMP/lvs.report.json"
KLT_LOG="$TMP/klt.log"
export FIXTURE KLT_LOG KLT_CHECK_EXIT=0
mkdir -p "$R/scripts" "$R/layout/analog" "$PREC" "$TMP/bin" \
  "$PDK_IN_REPO/ihp-sg13g2/libs.ref/sg13g2_stdcell/lef" \
  "$PDK_IN_REPO/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice" \
  "$TMP/pdk-nospice/ihp-sg13g2/libs.ref/sg13g2_stdcell/lef" \
  || fail "cannot create the disposable repo"
cp "$SRC/scripts/lvs-regen.sh" "$SRC/scripts/check-lvs-fresh.sh" \
   "$SRC/scripts/klt-lib.sh" "$SRC/scripts/lvs-verdict-lib.sh" "$R/scripts/" \
  || fail "cannot stage the scripts"
cp "$SRC/layout/analog/layout_common.py" "$R/layout/analog/" \
  || fail "cannot stage layout_common.py"
cp "$SRC/layout/toolchain.json" "$R/layout/" \
  && cp "$SRC/layout/digital/lvs.request.json" \
   "$SRC/layout/digital/place-and-route.request.json" "$R/layout/digital/" \
  || fail "cannot stage the toolchain pin and requests"
: > "$PDK_IN_REPO/ihp-sg13g2/libs.ref/sg13g2_stdcell/lef/sg13g2_stdcell.lef"
: > "$PDK_IN_REPO/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice"
: > "$TMP/pdk-nospice/ihp-sg13g2/libs.ref/sg13g2_stdcell/lef/sg13g2_stdcell.lef"
TOP="$(jq -r .hdl_toplevel "$R/layout/digital/place-and-route.request.json")"
printf 'module %s; endmodule\n' "$TOP" > "$PREC/${TOP}_postroute.v"
REF_SHA="$(sha256sum "$PREC/${TOP}_postroute.v" | awk '{print $1}')"

printf '.cache/\n' > "$R/.gitignore"
git -C "$R" init -q && git -C "$R" add -A \
  && git -C "$R" -c user.name=test -c user.email=test@example.com \
       -c commit.gpgsign=false commit -qm fixture || fail "fixture commit failed"

# uvx stub: klt extract writes a mock netlist; klt lvs replays the fixture
# (cat at call time, so swapping the fixture between cases retargets it);
# `klt lvs --check` exits KLT_CHECK_EXIT, klt's own verdict in the stub.
cat > "$TMP/bin/uvx" <<'EOF'
#!/usr/bin/env bash
shift 4 # --quiet --from <pin> klt
echo "klt $*" >> "$KLT_LOG"
sub="${1:-}"; shift || true
case "$sub" in
  extract)
    out=""; prev=""
    for a in "$@"; do [ "$prev" = "-o" ] && out="$a"; prev="$a"; done
    printf '* mock extracted layout netlist\n' > "$out"
    echo '{"status":"ok"}' ;;
  lvs)
    if [ "${1:-}" = "--check" ]; then exit "${KLT_CHECK_EXIT:-0}"; fi
    cat "$FIXTURE" ;;
  *) echo "mock uvx: unhandled klt subcommand ${sub:-<none>}" >&2; exit 9 ;;
esac
EOF
chmod +x "$TMP/bin/uvx"

STDCELL_REL="ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice"

fixture() { # fixture <status> <power-status> -- the committed report, verdict and host path rewritten
  jq --arg s "$1" --arg p "$2" --arg h "$REF_SHA" --arg sp "$PDK_IN_REPO/$STDCELL_REL" \
    '.status = $s | .power_connectivity.status = $p | .environment.reference_sha256 = $h | .provenance.pin_order_sources[0].path = $sp' \
    "$CREC/lvs.report.json" > "$FIXTURE" || fail "cannot build the $1/$2 fixture"
}

regen() { # regen -- one lvs-regen.sh pass into a fresh lvs-records tree; sets OUT, RC, WREC
  rm -rf "$R/layout/digital/lvs-records"
  : > "$KLT_LOG"
  OUT="$(cd "$R" && PATH="$TMP/bin:$PATH" PDK_ROOT="$PDK_IN_REPO" bash scripts/lvs-regen.sh 2>&1)"; RC=$?
  WREC="$(latest_record_dir "$R/layout/digital/lvs-records")"
}

check() { # check [args...] -- one check-lvs-fresh.sh pass; PDK overrides the fake PDK; sets OUT, RC
  : > "$KLT_LOG"
  OUT="$(cd "$R" && PATH="$TMP/bin:$PATH" PDK_ROOT="${PDK:-$PDK_IN_REPO}" \
    bash scripts/check-lvs-fresh.sh "$@" 2>&1)"; RC=$?
}

case_run() { # case_run <name> <status> <power> <want-exit> <diagnostic>
  local name="$1" want="$4" diag="$5" wout wrc
  fixture "$2" "$3"
  regen
  wout="$OUT" wrc="$RC"
  [ "$wrc" = "$want" ] || fail "$name: writer: want exit $want, got $wrc: $wout"
  [ -n "$WREC" ] && [ -f "$WREC/lvs.report.json" ] \
    || fail "$name: writer left no report on disk: $wout"
  jq -e --arg s "$2" --arg p "$3" '.status == $s and .power_connectivity.status == $p' \
    "$WREC/lvs.report.json" >/dev/null \
    || fail "$name: the report on disk is not the comparison klt wrote"
  check
  [ "$RC" = "$want" ] || fail "$name: checker: want exit $want, got $RC: $OUT"
  if [ "$want" = 0 ]; then
    grep -qx 'klt lvs --check lvs.report.json' "$KLT_LOG" \
      || fail "$name: checker did not reach klt lvs --check: $OUT"
    case "$wout$OUT" in
      *"next: write record.md"*"check-lvs-fresh: OK -- "*) ;;
      *) fail "$name: writer or checker did not report success: $wout"$'\n'"$OUT" ;;
    esac
  else
    [ ! -s "$KLT_LOG" ] || fail "$name: the rejected report still reached klt: $KLT_LOG"
    case "$wout" in *"$diag"*) ;; *) fail "$name: writer diagnostic does not name the verdict: $wout" ;; esac
    case "$OUT" in *"$diag"*) ;; *) fail "$name: checker diagnostic does not name the verdict: $OUT" ;; esac
  fi
}

case_run committed match match 0 ''
case_run power-unchecked match unchecked 1 "power_connectivity.status is 'unchecked', not match"
case_run power-mismatch match mismatch 1 "power_connectivity.status is 'mismatch', not match"
case_run status-mismatch mismatch match 1 "LVS status is 'mismatch', not match"

# The checker's remaining legs, over the record the writer accepted above.
fixture match match
regen
[ "$RC" = 0 ] || fail "legs: writer: want exit 0, got $RC: $OUT"
check --rerun
[ "$RC" = 0 ] || fail "--rerun: want exit 0, got $RC: $OUT"
grep -qx 'klt lvs --check lvs.report.json --rerun' "$KLT_LOG" \
  || fail "--rerun did not reach klt lvs --check with --rerun: $OUT"
KLT_CHECK_EXIT=3 check --rerun
[ "$RC" = 3 ] || fail "--rerun: klt exit 3 must pass through, got $RC: $OUT"
case "$OUT" in *"check-lvs-fresh: STALE"*) ;; *) fail "--rerun: klt exit 3 is not reported STALE: $OUT" ;; esac
KLT_CHECK_EXIT=2 check
[ "$RC" = 2 ] || fail "klt --check exit 2 must pass through, got $RC: $OUT"
case "$OUT" in *"klt lvs --check failed (exit 2)"*) ;; *) fail "klt failure is not reported: $OUT" ;; esac
KLT_CHECK_EXIT=3 check
[ "$RC" = 3 ] || fail "cheap mode: klt exit 3 must pass through, got $RC: $OUT"
KLT_CHECK_EXIT=0
PDK="$TMP/pdk-nospice" check
[ "$RC" = 0 ] || fail "cheap mode without the stdcell SPICE sentinel: want exit 0, got $RC: $OUT"
PDK="$TMP/pdk-nospice" check --rerun
[ "$RC" = 3 ] || fail "--rerun without the stdcell SPICE sentinel: want exit 3, got $RC: $OUT"
case "$OUT" in *"stdcell SPICE not found"*) ;; *) fail "--rerun sentinel refusal does not name the stdcell SPICE: $OUT" ;; esac
[ ! -s "$KLT_LOG" ] || fail "--rerun sentinel refusal still reached klt: $KLT_LOG"
unset PDK

mkdir -p "$R/layout/digital/records/9999-12-31-newer"
printf 'module %s; endmodule // rerouted\n' "$TOP" > "$R/layout/digital/records/9999-12-31-newer/${TOP}_postroute.v"
check
[ "$RC" = 3 ] || fail "newer place-and-route record: want exit 3, got $RC: $OUT"
case "$OUT" in *"check-lvs-fresh: STALE"*) ;; *) fail "newer place-and-route record is not reported STALE: $OUT" ;; esac
[ ! -s "$KLT_LOG" ] || fail "a stale report still reached klt: $KLT_LOG"
rm -rf "$R/layout/digital/records/9999-12-31-newer"

rm -rf "$R/layout/digital/lvs-records"
check
[ "$RC" = 1 ] || fail "missing record: want exit 1, got $RC: $OUT"
case "$OUT" in *"check-lvs-fresh: no committed record"*) ;; *) fail "missing record is not reported: $OUT" ;; esac

# Host-path normalization on the digital LVS writer (issue #290): the PDK sits
# inside the disposable checkout ($R/.cache/pdk/...), so pin_order_sources[0].path
# must normalize to $PDK_ROOT/..., preserve digests, and stay byte-identical on a
# second normalization pass.
fixture match match
regen
[ "$RC" = 0 ] || fail "norm-digital: writer: want exit 0, got $RC: $OUT"
got_pin="$(jq -r '.provenance.pin_order_sources[0].path' "$WREC/lvs.report.json")"
[ "$got_pin" = "\$PDK_ROOT/$STDCELL_REL" ] \
  || fail "norm-digital: want \$PDK_ROOT/$STDCELL_REL, got $got_pin"
want_layout_sha="$(jq -r '.environment.layout_sha256' "$FIXTURE")"
want_input_hash="$(jq -r '.provenance.input.content_hash' "$FIXTURE")"
jq -e --arg l "$want_layout_sha" --arg r "$REF_SHA" --arg i "$want_input_hash" \
  '.environment.layout_sha256 == $l and .environment.reference_sha256 == $r and .provenance.input.content_hash == $i' \
  "$WREC/lvs.report.json" >/dev/null \
  || fail "norm-digital: input digests drifted after host-path normalization"
before_dig="$TMP/lvs.report.before.json"
cp "$WREC/lvs.report.json" "$before_dig"
(cd "$R" && python3 -I layout/analog/layout_common.py "${WREC#"$R"/}" "$PDK_IN_REPO") \
  || fail "norm-digital: second normalization pass failed"
cmp -s "$before_dig" "$WREC/lvs.report.json" \
  || fail "norm-digital: second normalization pass modified bytes"

# HBT recognition normalization step (issue #290): disposable bare/placed extract
# reports (netlist under the output directory) and clip report (PDK inside the
# checkout) run through the documented CLI step.
HSRC="$SRC/layout/analog/hbt-recognition/records/2026-11-20-9f98e1e"
HREC="$R/layout/analog/hbt-recognition/records/2038-01-19-fixture"
PR_GDS_REL="ihp-sg13g2/libs.ref/sg13g2_pr/gds/sg13g2_pr.gds"
mkdir -p "$HREC"
jq --arg np "$HREC/bare.extract.spice" '.netlist_path = $np' \
  "$HSRC/bare.extract.report.json" > "$HREC/bare.extract.report.json"
jq --arg np "$HREC/placed.extract.spice" '.netlist_path = $np' \
  "$HSRC/placed.extract.report.json" > "$HREC/placed.extract.report.json"
jq --arg f "$PDK_IN_REPO/$PR_GDS_REL" '.file = $f' \
  "$HSRC/clip-npn13g2.report.json" > "$HREC/clip-npn13g2.report.json"
bare_sha="$(jq -r '.netlist_sha256' "$HREC/bare.extract.report.json")"
bare_in="$(jq -r '.provenance.input.content_hash' "$HREC/bare.extract.report.json")"
placed_sha="$(jq -r '.netlist_sha256' "$HREC/placed.extract.report.json")"
placed_in="$(jq -r '.provenance.input.content_hash' "$HREC/placed.extract.report.json")"
(cd "$R" && PDK_ROOT="$PDK_IN_REPO" python3 -I layout/analog/layout_common.py \
  "layout/analog/hbt-recognition/records/2038-01-19-fixture" "$PDK_IN_REPO") \
  || fail "norm-hbt: normalization command failed"
jq -e --arg s "$bare_sha" --arg i "$bare_in" \
  '.netlist_path == "./bare.extract.spice" and .netlist_sha256 == $s and .provenance.input.content_hash == $i' \
  "$HREC/bare.extract.report.json" >/dev/null \
  || fail "norm-hbt: bare.extract.report.json did not normalize cleanly"
jq -e --arg s "$placed_sha" --arg i "$placed_in" \
  '.netlist_path == "./placed.extract.spice" and .netlist_sha256 == $s and .provenance.input.content_hash == $i' \
  "$HREC/placed.extract.report.json" >/dev/null \
  || fail "norm-hbt: placed.extract.report.json did not normalize cleanly"
jq -e --arg f "\$PDK_ROOT/$PR_GDS_REL" '.file == $f' \
  "$HREC/clip-npn13g2.report.json" >/dev/null \
  || fail "norm-hbt: clip-npn13g2.report.json did not normalize cleanly"
mkdir -p "$TMP/hbt-before"
cp "$HREC/"*.json "$TMP/hbt-before/"
(cd "$R" && PDK_ROOT="$PDK_IN_REPO" python3 -I layout/analog/layout_common.py \
  "layout/analog/hbt-recognition/records/2038-01-19-fixture" "$PDK_IN_REPO") \
  || fail "norm-hbt: second normalization pass failed"
for f in bare.extract.report.json placed.extract.report.json clip-npn13g2.report.json; do
  cmp -s "$TMP/hbt-before/$f" "$HREC/$f" \
    || fail "norm-hbt: second normalization pass modified $f"
done

# PDK-free CI worktree-path gate (scripts/check-ci.sh fresh, issue #290).
C="$TMP/ci-repo"
git clone -q --shared "$SRC" "$C" || fail "cannot clone disposable CI repo"
cp "$SRC/scripts/check-ci.sh" "$C/scripts/check-ci.sh" \
  || fail "cannot stage working-tree check-ci.sh"
ci_fresh() {
  OUT="$(cd "$C" && bash scripts/check-ci.sh fresh 2>&1)"; RC=$?
}

ci_fresh
[ "$RC" = 0 ] || fail "ci-fresh clean: want exit 0, got $RC: $OUT"

# New tracked JSON with /home/ worktree path -> must fail naming file and field.
printf '{"netlist_path": "/home/alice/repo/.loom/worktrees/issue-999/a.spice"}\n' \
  > "$C/manifests/evidence/tmp-worktree-home.json"
git -C "$C" add manifests/evidence/tmp-worktree-home.json
ci_fresh
[ "$RC" != 0 ] || fail "ci-fresh /home/ new file: want non-zero, got 0: $OUT"
case "$OUT" in
  *"manifests/evidence/tmp-worktree-home.json"*".netlist_path"*) ;;
  *) fail "ci-fresh /home/ new file: diagnostic must name file and field: $OUT" ;;
esac
git -C "$C" rm -qf manifests/evidence/tmp-worktree-home.json

# New tracked JSON with /Users/ worktree path -> must fail naming file and array field.
printf '{"provenance": {"sources": [{"path": "/Users/bob/repo/.loom/worktrees/issue-999/a.gds"}]}}\n' \
  > "$C/manifests/evidence/tmp-worktree-users.json"
git -C "$C" add manifests/evidence/tmp-worktree-users.json
ci_fresh
[ "$RC" != 0 ] || fail "ci-fresh /Users/ new file: want non-zero, got 0: $OUT"
case "$OUT" in
  *"manifests/evidence/tmp-worktree-users.json"*".provenance.sources[0].path"*) ;;
  *) fail "ci-fresh /Users/ new file: diagnostic must name file and field: $OUT" ;;
esac
git -C "$C" rm -qf manifests/evidence/tmp-worktree-users.json

# Simulator executable paths outside any worktree must pass.
printf '{"simulator": {"linux": "/home/ubuntu/.local/bin/ngspice", "mac": "/Users/alice/.local/bin/ngspice"}}\n' \
  > "$C/manifests/evidence/tmp-sim-bin.json"
git -C "$C" add manifests/evidence/tmp-sim-bin.json
ci_fresh
[ "$RC" = 0 ] || fail "ci-fresh simulator executable path: want exit 0, got $RC: $OUT"
git -C "$C" rm -qf manifests/evidence/tmp-sim-bin.json

# Second offending field added to a historical baseline file must fail naming file and field.
BASE_FILE="layout/analog/hbt-recognition/records/2026-11-20-9f98e1e/clip-npn13g2.report.json"
jq '.extra_path = "/home/alice/repo/.loom/worktrees/issue-196/extra.gds"' \
  "$C/$BASE_FILE" > "$C/$BASE_FILE.tmp" && mv "$C/$BASE_FILE.tmp" "$C/$BASE_FILE"
ci_fresh
[ "$RC" != 0 ] || fail "ci-fresh baseline extra field: want non-zero, got 0: $OUT"
case "$OUT" in
  *"$BASE_FILE"*".extra_path"*) ;;
  *) fail "ci-fresh baseline extra field: diagnostic must name file and field: $OUT" ;;
esac
git -C "$C" checkout -- "$BASE_FILE"

# Mutated offending value in a historical baseline field must fail naming file and field.
jq '.file = "/home/ubuntu/GitHub/sg13g2-serdes/.loom/worktrees/issue-999/.cache/pdk/x.gds"' \
  "$C/$BASE_FILE" > "$C/$BASE_FILE.tmp" && mv "$C/$BASE_FILE.tmp" "$C/$BASE_FILE"
ci_fresh
[ "$RC" != 0 ] || fail "ci-fresh baseline mutated value: want non-zero, got 0: $OUT"
case "$OUT" in
  *"$BASE_FILE"*".file"*) ;;
  *) fail "ci-fresh baseline mutated value: diagnostic must name file and field: $OUT" ;;
esac
git -C "$C" checkout -- "$BASE_FILE"

echo "test-digital-lvs-verdict: OK"
