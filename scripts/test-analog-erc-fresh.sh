#!/usr/bin/env bash
# test-analog-erc-fresh.sh -- control that `check-ci.sh fresh` axis 14 fires
# (issue #29). In a disposable copy: the committed tree makes `fresh` exit 0;
# each negative case must make `fresh` exit nonzero AND print its own axis 14
# diagnostic (a nonzero exit alone could come from another axis): the canonical
# supply spec edited; the archived spec copy edited; a report that is not
# clean; a report bound to another top cell, GDS path or hash; the analog LVS
# request re-pointed at a newer assembly without an ERC re-run; an 11.analog citation
# that carries the wrong hash, names another record or is missing.
# Needs bash, git, jq, sha256sum. Exit 0 = the contract holds.
set -uo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP="$(mktemp -d)" || exit 1
trap 'rm -rf "$TMP"' EXIT
fail() { echo "test-analog-erc-fresh: FAIL: $*" >&2; exit 1; }
R="$TMP/repo"
mkdir -p "$R"
# working-tree copy of tracked files, so uncommitted edits are what is tested
(cd "$SRC" && git ls-files -z | xargs -0 -I{} cp --parents {} "$R/") || fail "copy"
git -C "$R" init -q && git -C "$R" add -A \
  && git -C "$R" -c user.name=t -c user.email=t@t commit -qm base || fail "init"
# run fresh; sets RC and OUT
fresh() { OUT="$(cd "$R" && bash scripts/check-ci.sh fresh 2>&1)"; RC=$?; }
expect_red() { # <axis 14 diagnostic fragment> <case>
  fresh
  [ "$RC" != 0 ] || fail "$2: fresh exited 0"
  printf '%s\n' "$OUT" | grep -qF "fresh axis 14: $1" || fail "$2: no axis 14 diagnostic '$1'"
}
fresh
[ "$RC" = 0 ] || fail "committed tree: fresh exited $RC"
printf '%s\n' "$OUT" | grep -q 'fresh axis 14' && fail "committed tree trips axis 14"
MAN="$R/manifests/sg13g2-serdes.json"
SPEC="$R/layout/erc/analog.erc.json"
REQ="$R/layout/analog/top/lvs/top.request.json"
EREC="$(ls -d "$R"/layout/analog/top/erc-records/*/ | sort | tail -1)"
EREC="${EREC%/}"
EREC_REL="${EREC#"$R"/}"
REPORT="$EREC/erc.report.json"
GDS_REL="$(jq -r .file.path "$REPORT")"
for f in "$MAN" "$SPEC" "$REQ" "$REPORT" "$EREC/erc.spec.json" "$R/$GDS_REL"; do
  [ -f "$f" ] || fail "missing $f"
done
cp "$REPORT" "$TMP/report.json"
cp "$EREC/erc.spec.json" "$TMP/erc.spec.json"
cp "$SPEC" "$TMP/spec.json"
cp "$MAN" "$TMP/man.json"
cp "$REQ" "$TMP/req.json"
ZERO="sha256:$(printf '0%.0s' $(seq 64))"
restore() { # restore <saved> <live> -- put a file back and stage it
  cp "$1" "$2" && git -C "$R" add -A || fail "restore $2"
}

# A clean report on the same GDS and spec, but only the RX child cell.
jq '.top = "rx_top"' "$TMP/report.json" >"$REPORT"; git -C "$R" add -A
expect_red "ERC input drift: $EREC_REL/erc.report.json must name top cell $(jq -r .layout.top "$REQ")" "report bound to RX only"
restore "$TMP/report.json" "$REPORT"
# The canonical supply spec, one byte.
printf '\n' >>"$SPEC"; git -C "$R" add -A
expect_red "ERC input drift: layout/erc/analog.erc.json does not match the recorded hash" "canonical spec edited"
restore "$TMP/spec.json" "$SPEC"
# The archived copy the grader re-reads, one byte.
printf ' ' >>"$EREC/erc.spec.json"; git -C "$R" add -A
expect_red "ERC input drift: $EREC_REL/erc.spec.json does not match the recorded hash" "archived spec copy edited"
restore "$TMP/erc.spec.json" "$EREC/erc.spec.json"
# A report that is not clean.
jq '.erc_status = "violations"' "$TMP/report.json" >"$REPORT"; git -C "$R" add -A
expect_red "ERC report $EREC_REL/erc.report.json must have erc_status clean" "report not clean"
restore "$TMP/report.json" "$REPORT"
# A report that grades another layout: its GDS path, then its recorded hash.
jq --arg p "$GDS_REL.other" '.file.path = $p' "$TMP/report.json" >"$REPORT"; git -C "$R" add -A
expect_red "ERC input drift: $EREC_REL/erc.report.json must name the GDS the analog LVS request names at $GDS_REL" "report bound to another GDS path"
restore "$TMP/report.json" "$REPORT"
jq --arg h "$ZERO" '.provenance.input.content_hash = $h' "$TMP/report.json" >"$REPORT"; git -C "$R" add -A
expect_red "ERC input drift: $GDS_REL does not match the recorded hash $ZERO" "report records another GDS hash"
restore "$TMP/report.json" "$REPORT"
# A newer routed assembly the LVS request names and the ERC run did not follow.
NEW="layout/analog/top/records/2099-01-01-t000000-abcdef0"
mkdir -p "$R/$NEW"; cp "$R/$GDS_REL" "$R/$NEW/serdes_analog_top.gds"
jq --arg f "../records/2099-01-01-t000000-abcdef0/serdes_analog_top.gds" '.layout.file = $f' "$TMP/req.json" >"$REQ"
git -C "$R" add -A
expect_red "ERC input drift: $EREC_REL/erc.report.json must name the GDS the analog LVS request names at $NEW/serdes_analog_top.gds" "request re-pointed, ERC not re-run"
restore "$TMP/req.json" "$REQ"
git -C "$R" rm -rq --cached "$NEW" 2>/dev/null; rm -rf "${R:?}/$NEW"; git -C "$R" add -A
# The 11.analog citation: wrong hash, another record, then absent.
jq --arg h "$ZERO" '.evidence["11.analog"][0].content_hash = $h' "$TMP/man.json" >"$MAN"; git -C "$R" add -A
expect_red "11.analog must cite $EREC_REL/erc.report.json with its recorded input hash" "citation hash wrong"
jq '.evidence["11.analog"][0].file = "layout/analog/top/erc-records/2099-01-01-t000000-abcdef0/erc.report.json"' "$TMP/man.json" >"$MAN"; git -C "$R" add -A
expect_red "11.analog must cite $EREC_REL/erc.report.json with its recorded input hash" "citation on another record"
jq 'del(.evidence["11.analog"])' "$TMP/man.json" >"$MAN"; git -C "$R" add -A
expect_red "11.analog must cite $EREC_REL/erc.report.json with its recorded input hash" "citation absent"
restore "$TMP/man.json" "$MAN"
fresh
[ "$RC" = 0 ] || fail "restored tree: fresh exited $RC"
printf '%s\n' "$OUT" | grep -q 'fresh axis 14' && fail "restored tree trips axis 14"
echo "test-analog-erc-fresh: ok"
