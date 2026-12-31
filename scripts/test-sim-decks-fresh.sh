#!/usr/bin/env bash
# test-sim-decks-fresh.sh -- control that `check-ci.sh sim-decks` fires on TX
# outputs (PR #315). In a disposable repo: the committed tree exits 0; an extra
# generator output outside the expected TX patterns (including one that would
# overwrite the pinned vcbound deck), and a missing expected output, must each
# exit nonzero with its own diagnostic. Needs bash, git, python3.
set -uo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP="$(mktemp -d)" || exit 1
trap 'rm -rf "$TMP"' EXIT
fail() { echo "test-sim-decks-fresh: FAIL: $*" >&2; exit 1; }
R="$TMP/repo"
mkdir -p "$R"
(cd "$SRC" && git ls-files -z | xargs -0 cp --parents -t "$R/") || fail "copy"
git -C "$R" init -q && git -C "$R" add -A -f \
  && git -C "$R" -c user.name=t -c user.email=t@t commit -qm base || fail "init"
decks() { OUT="$(cd "$R" && bash scripts/check-ci.sh sim-decks 2>&1)"; RC=$?; }
expect_red() { # <diagnostic fragment> <case>
  decks
  [ "$RC" != 0 ] || fail "$2: sim-decks exited 0"
  printf '%s\n' "$OUT" | grep -qF "$1" || fail "$2: no diagnostic '$1'"
}
decks
[ "$RC" = 0 ] || fail "committed tree: sim-decks exited $RC: $OUT"
GEN="$R/sim/tx/make_tb.py"
cp "$GEN" "$TMP/gen"
# Append the extra write after the entry point, so vcbound/ already exists.
inject() { cp "$TMP/gen" "$GEN"; printf '\n%s\n' "$1" >> "$GEN"; }
inject 'write_pair(os.path.join(HERE, "vcbound"), "tx_mos_mux2to1_cml", mux_deck(), mos_request("mux2to1_cml"))'
expect_red "generator output sim/tx/vcbound/tx_mos_mux2to1_cml.sp has no committed counterpart" "extra vcbound deck"
inject 'open(os.path.join(HERE, "unexpected.sp"), "w").close()'
expect_red "generator output sim/tx/unexpected.sp has no committed counterpart" "extra top-level deck"
cp "$TMP/gen" "$GEN"
git -C "$R" mv sim/tx/vcbound/tx_mosvc_mux2to1_cml_base.request.json sim/tx/vcbound/tx_mosvc_mux2to1_cml_gone.request.json \
  || fail "rename request"
expect_red "generator emitted nothing for committed sim/tx/vcbound/tx_mosvc_mux2to1_cml_gone.request.json" "missing output"
echo "test-sim-decks-fresh: ok"
