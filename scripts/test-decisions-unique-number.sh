#!/usr/bin/env bash
# test-decisions-unique-number.sh -- prove check-ci.sh's decision-index gate
# fails on a DR number carried by more than one record (issue #327). The gate
# used to check only that every record was indexed, so two records with one
# number and different slugs passed together.
# Runs `scripts/check-ci.sh decisions` itself in a disposable git repo holding
# the real script: no klt, no network. Requires bash, git and jq.
# Exit 0 = the contract holds.
#   no records                                : exit 1 (the gate did not run)
#   distinct numbers, a tracked DR-002-output.txt beside DR-002-b.md and a
#   second index row naming DR-001            : exit 0
#   the historical DR-005 and DR-011 pairs    : exit 0 (exempt, two each)
#   a second DR-015, both indexed             : exit 1 naming DR-015
#   a third DR-005                            : exit 1 naming DR-005
#   DR-16-x.md: no DR-NNN in the basename     : exit 1 naming the file
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$(cd "${HERE}/.." && pwd)"
TMP="$(mktemp -d)" || exit 1
trap 'rm -rf "$TMP"' EXIT
fail() { echo "test-decisions-unique-number: FAIL: $*" >&2; exit 1; }

R="$TMP/repo"
mkdir -p "$R/scripts" "$R/layout" "$R/spec/decisions"
cp "$SRC/scripts/check-ci.sh" "$SRC/scripts/erc-fresh-lib.sh" \
   "$SRC/scripts/analog-cell-evidence-lib.sh" "$SRC/scripts/klt-lib.sh" "$R/scripts/"
cp "$SRC/layout/toolchain.json" "$R/layout/"
printf '# spec\n\n| Record | Subject |\n|---|---|\n' > "$R/spec/README.md"
git -C "$R" init -q

rec() { # rec <DR-NNN-slug.md> -- a tracked record with its index row
  printf '# %s\n' "$1" > "$R/spec/decisions/$1"
  printf "| \`%s\`](decisions/%s) | %s |\n" "$1" "$1" "$1" >> "$R/spec/README.md"
  git -C "$R" add "spec/decisions/$1" spec/README.md
}
run() { # sets OUT and RC
  OUT="$(cd "$R" && bash scripts/check-ci.sh decisions 2>&1)"; RC=$?
}
errors() { printf '%s\n' "$OUT" | grep -c '^::error '; }

run
[ "$RC" != 0 ] || fail "no records: want non-zero exit, got 0: $OUT"
case "$OUT" in *"decision-index gate did not run"*) ;; *) fail "zero-record refusal lost: $OUT" ;; esac

# Only DR-*.md files are records: a tracked DR-002-output.txt beside
# DR-002-b.md is not a second DR-002. The index is not counted either: a
# second row naming DR-001 is not a second record.
rec DR-001-a.md
rec DR-002-b.md
printf 'analysis output\n' > "$R/spec/decisions/DR-002-output.txt"
git -C "$R" add spec/decisions/DR-002-output.txt
printf "| \`DR-001-a.md\`](decisions/DR-001-a.md) | cited again |\n" >> "$R/spec/README.md"
run
[ "$RC" = 0 ] || fail "distinct numbers: want exit 0, got $RC: $OUT"

# DR-005 and DR-011 were each doubled on main before this check existed.
rec DR-005-digital-timing-budget.md
rec DR-005-tx-collector-ceiling.md
rec DR-011-cdr-loop-architecture.md
rec DR-011-pad-model-source.md
run
[ "$RC" = 0 ] || fail "exempt DR-005 and DR-011 pairs: want exit 0, got $RC: $OUT"

# A second DR-015 fails although both records are indexed.
rec DR-015-mux-clock-swing.md
run
[ "$RC" = 0 ] || fail "first DR-015: want exit 0, got $RC: $OUT"
rec DR-015-x.md
run
[ "$RC" != 0 ] || fail "second DR-015: want non-zero exit, got 0: $OUT"
case "$OUT" in *"DR-015 is carried by 2 record(s), 1 allowed: spec/decisions/DR-015-mux-clock-swing.md, spec/decisions/DR-015-x.md"*) ;; *) fail "refusal does not name DR-015 and both records: $OUT" ;; esac
case "$OUT" in *"::error file=spec/decisions/DR-015-"*) ;; *) fail "refusal is not annotated on a colliding record: $OUT" ;; esac
[ "$(errors)" = 1 ] || fail "second DR-015: want one error, got $(errors): $OUT"

# A third DR-005 is over the exemption.
rec DR-005-c.md
run
[ "$RC" != 0 ] || fail "third DR-005: want non-zero exit, got 0: $OUT"
case "$OUT" in *"DR-005 is carried by 3 record(s), 2 allowed: "*DR-005-c.md*) ;; *) fail "refusal does not name DR-005 and the third record: $OUT" ;; esac
[ "$(errors)" = 2 ] || fail "want one error per colliding number, got $(errors): $OUT"

# A record whose basename carries no DR-NNN cannot be checked, so it fails
# rather than passing unnoticed.
printf '# x\n' > "$R/spec/decisions/DR-16-x.md"
printf "| \`DR-16-x.md\`](decisions/DR-16-x.md) | x |\n" >> "$R/spec/README.md"
git -C "$R" add spec/decisions/DR-16-x.md spec/README.md
run
[ "$RC" != 0 ] || fail "DR-16-x.md: want non-zero exit, got 0: $OUT"
case "$OUT" in *"::error file=spec/decisions/DR-16-x.md::"*) ;; *) fail "refusal is not annotated on DR-16-x.md: $OUT" ;; esac

# The summary counts records and the distinct numbers they carry: ten records,
# five numbers (DR-16-x.md carries none).
case "$OUT" in *"decisions: 10 record(s) checked against spec/README.md, 5 unique DR number(s)"*) ;; *) fail "summary does not count unique numbers: $OUT" ;; esac
echo "test-decisions-unique-number: OK"
