#!/usr/bin/env bash
# test-analog-top-drc-fresh.sh -- control that `check-ci.sh fresh` axis 11 fires
# (issue #389). In a disposable clone: the committed tree makes `fresh` exit 0; each
# negative case must make `fresh` exit nonzero AND print its own axis 11
# diagnostic (a nonzero exit alone could come from LVS axis 10): a manifest pin
# moved to an older report on the current assembly; a newer record WITHOUT a
# tracked drc.json; a newer record whose drc.json still names the old GDS; a
# bound report with a stale 3.analog pin; README-only edits to the analog
# coverage disclosure (issue #410): a mismatch per field, a missing line (the
# digital block must not stand in), a duplicate, malformed JSON.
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
# run fresh; sets RC and OUT
fresh() { OUT="$(cd "$R" && bash scripts/check-ci.sh fresh 2>&1)"; RC=$?; }
expect_red() { # <diagnostic fragment> <case>
  fresh
  [ "$RC" != 0 ] || fail "$2: fresh exited 0"
  printf '%s\n' "$OUT" | grep -qF "fresh axis 11: $1" || fail "$2: no axis 11 diagnostic '$1'"
}
fresh
[ "$RC" = 0 ] || fail "committed tree: fresh exited $RC"
printf '%s\n' "$OUT" | grep -q 'fresh axis 11' && fail "committed tree trips axis 11"
MAN="$R/$(sed -n 's/^MANIFEST="\{0,1\}\([^"]*\)"\{0,1\}$/\1/p' "$R/scripts/check-ci.sh" | head -1)"
[ -f "$MAN" ] || fail "manifest not found"
TOP="$R/layout/analog/top/records"
OLD="$(ls -d "$TOP"/*/ | sort | tail -1)"
OLD="${OLD%/}"
# 0. current assembly, only the 3.analog pin moved to the oldest report
JUNK="$(ls -d "$TOP"/*/ | sort | head -1)"; JUNK="${JUNK%/}"
cp "$MAN" "$TMP/man.json"
jq --arg f "layout/analog/top/records/$(basename "$JUNK")/drc.json" '.evidence["3.analog"].file = $f' "$TMP/man.json" > "$MAN"
git -C "$R" add -A
expect_red "3.analog must cite" "manifest pin on older report"
cp "$TMP/man.json" "$MAN"; git -C "$R" add -A
NEW="$TOP/2099-01-01-t000000-abcdef0"
mkdir -p "$NEW"; cp "$OLD/serdes_analog_top.gds" "$NEW/"; echo x >> "$NEW/serdes_analog_top.gds"
git -C "$R" add -A
expect_red "newest analog top record 2099-01-01-t000000-abcdef0 has no tracked drc.json" "newer record, no drc.json"
cp "$OLD/drc.json" "$NEW/drc.json"; git -C "$R" add -A
expect_red "analog DRC report must identify" "newer record, drc.json bound to old GDS"
# a report bound to the new GDS but a 3.analog pin still on the old report must fail
jq --arg g "$(sha256sum "$NEW/serdes_analog_top.gds" | cut -d' ' -f1)" --arg p "layout/analog/top/records/$(basename "$NEW")/serdes_analog_top.gds" \
  '.file.path = $p | .provenance.input.content_hash = "sha256:" + $g' "$OLD/drc.json" > "$NEW/drc.json"
git -C "$R" add -A
expect_red "3.analog must cite" "bound drc.json, stale 3.analog pin"
# README-only cases (issue #410): restore the pin, drop the synthetic record,
# then edit only the analog block of layout/README.md.
git -C "$R" rm -rq --cached "$NEW" 2>/dev/null; rm -rf "$NEW"; git -C "$R" add -A
fresh
[ "$RC" = 0 ] || fail "baseline before README cases: fresh exited $RC"
RD="$R/layout/README.md"
cp "$RD" "$TMP/readme.md"
# readme_case <field> <python expr on the analog line `l`> <case>; edits the analog line only
readme_case() {
  python3 -I - "$RD" "$1" "$2" <<'PY' || fail "$3: edit"
import re, sys
p, f, expr = sys.argv[1:4]
L = open(p, encoding="utf-8").read().split("\n")
a = L.index("**analog**")
i = next(k for k in range(a, len(L)) if L[k].startswith("- `coverage." + f + "`"))
l = L[i]
r = eval(expr)
L[i:i + 1] = [] if r is None else r.split("\n")
open(p, "w", encoding="utf-8").write("\n".join(L))
PY
  git -C "$R" add -A
  expect_red "analog coverage.$1" "$3"
  cp "$TMP/readme.md" "$RD"; git -C "$R" add -A
}
for f in layers_in_stream_without_rules rules_skipped deck_scope; do
  readme_case "$f" 'l[:-2] + ", \"9/9\"]`"' "README $f extra element"
  readme_case "$f" 'None' "README $f missing (digital must not supply it)"
  readme_case "$f" 'l + "\n" + l' "README $f duplicated"
  readme_case "$f" 'l.replace("[", "[,", 1)' "README $f malformed JSON"
done
# swap the first two entries, whichever layers the newest report lists
readme_case layers_in_stream_without_rules 're.sub(r"\[(\"[^\"]*\"), (\"[^\"]*\")", r"[\2, \1", l, count=1)' "README order swapped"
fresh; [ "$RC" = 0 ] || fail "restored README: fresh exited $RC"
echo "test-analog-top-drc-fresh: ok"
