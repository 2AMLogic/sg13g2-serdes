#!/usr/bin/env bash
# test-analog-top-drc-fresh.sh -- control that `check-ci.sh fresh` axis 11 fires
# (issue #389). In a disposable clone: the committed tree passes axis 11; a newer
# analog top record WITHOUT a tracked drc.json fails; a newer record WITH a
# drc.json that still names the old GDS fails; a stale 3.analog pin fails.
# Needs bash, git, jq, sha256sum. Exit 0 = the contract holds.
set -uo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP="$(mktemp -d)" || exit 1
trap 'rm -rf "$TMP"' EXIT
fail() { echo "test-analog-top-drc-fresh: FAIL: $*" >&2; exit 1; }
R="$TMP/repo"
mkdir -p "$R"
# working-tree copy of tracked files, so uncommitted edits are what is tested
(cd "$SRC" && git ls-files -z | xargs -0 -I{} cp --parents {} "$R/") || fail "copy"
git -C "$R" init -q && git -C "$R" add -A \
  && git -C "$R" -c user.name=t -c user.email=t@t commit -qm base || fail "init"
axis() { (cd "$R" && bash scripts/check-ci.sh fresh 2>&1 | grep -c 'fresh axis 11'); }
[ "$(axis)" = 0 ] || fail "committed tree trips axis 11"
TOP="$R/layout/analog/top/records"
NEW="$TOP/2099-01-01-t000000-abcdef0"
OLD="$(ls -d "$TOP"/*/ | sort | tail -1)"
mkdir -p "$NEW"; cp "$OLD/serdes_analog_top.gds" "$NEW/"; echo x >> "$NEW/serdes_analog_top.gds"
git -C "$R" add -A
[ "$(axis)" -ge 1 ] || fail "newer record with no drc.json did not fail"
cp "$OLD/drc.json" "$NEW/drc.json"; git -C "$R" add -A
[ "$(axis)" -ge 1 ] || fail "newer record with a drc.json bound to the old GDS did not fail"
# a report bound to the new GDS but a 3.analog pin still on the old report must fail
jq --arg g "$(sha256sum "$NEW/serdes_analog_top.gds" | cut -d' ' -f1)" --arg p "layout/analog/top/records/$(basename "$NEW")/serdes_analog_top.gds" \
  '.file.path = $p | .provenance.input.content_hash = "sha256:" + $g' "$OLD/drc.json" > "$NEW/drc.json"
git -C "$R" add -A
[ "$(axis)" -ge 1 ] || fail "newer record with a bound drc.json but a stale 3.analog pin did not fail"
echo "test-analog-top-drc-fresh: ok"
