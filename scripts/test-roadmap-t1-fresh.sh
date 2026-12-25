#!/usr/bin/env bash
# test-roadmap-t1-fresh.sh -- control that `check-ci.sh fresh` axis 12 fires
# (issue #393). In a disposable clone: the committed tree makes `fresh` exit 0;
# each negative case must make `fresh` exit nonzero AND print its own axis 12
# diagnostic: a mutated t1_met_count in the signoff record; a mutated
# partition status; a mutated ROADMAP headline; a mutated ROADMAP cell; a
# ROADMAP row deleted; an unparseable row.
# Needs bash, git, jq, sha256sum, python3. Exit 0 = the contract holds.
set -uo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP="$(mktemp -d)" || exit 1
trap 'rm -rf "$TMP"' EXIT
fail() { echo "test-roadmap-t1-fresh: FAIL: $*" >&2; exit 1; }
R="$TMP/repo"
mkdir -p "$R"
(cd "$SRC" && git ls-files -z | xargs -0 -I{} cp --parents {} "$R/") || fail "copy"
git -C "$R" init -q && git -C "$R" add -A \
  && git -C "$R" -c user.name=t -c user.email=t@t commit -qm base || fail "init"
fresh() { OUT="$(cd "$R" && bash scripts/check-ci.sh fresh 2>&1)"; RC=$?; }
expect_red() { # <diagnostic fragment> <case>
  fresh
  [ "$RC" != 0 ] || fail "$2: fresh exited 0"
  printf '%s\n' "$OUT" | grep -qF "fresh axis 12 (roadmap T1): $1" || fail "$2: no axis 12 diagnostic '$1'"
}
fresh
[ "$RC" = 0 ] || fail "committed tree: fresh exited $RC"
printf '%s\n' "$OUT" | grep -q 'fresh axis 12' && fail "committed tree trips axis 12"
SIG="$R/manifests/sg13g2-serdes.signoff.json"; RM="$R/ROADMAP.md"
cp "$SIG" "$TMP/sig"; cp "$RM" "$TMP/rm"
restore() { cp "$TMP/sig" "$SIG"; cp "$TMP/rm" "$RM"; }
jq '.t1_met_count += 1' "$TMP/sig" > "$SIG"
expect_red "headline says" "mutated t1_met_count"; restore
jq '(.items[] | select(.tier == "T1" and .id == 1 and .partition == "analog") | .status) = "unmet"' "$TMP/sig" > "$SIG"
expect_red "item 1 analog reads met" "mutated partition status"; restore
sed -i 's/\*\*[0-9]* of 22 items met\*\*/**21 of 22 items met**/' "$RM"
expect_red "headline says 21 of 22" "mutated headline"; restore
sed -i 's/^| 10 Repo hygiene | met | met |/| 10 Repo hygiene | unmet | met |/' "$RM"
expect_red "item 10 analog reads unmet" "mutated roadmap cell"; restore
sed -i '/^| 9 Testbenches shipped/d' "$RM"
expect_red "item 9 analog is in" "deleted row"; restore
sed -i 's/^| 10 Repo hygiene | met | met |/| 10 Repo hygiene | maybe | met |/' "$RM"
expect_red "cannot parse T1 table row" "unparseable row"; restore
echo "test-roadmap-t1-fresh: ok"
