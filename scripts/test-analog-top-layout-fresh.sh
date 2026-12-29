#!/usr/bin/env bash
# Exercise the 2.analog check through the same PDK-free gate CI runs.
set -euo pipefail
src=$(cd "$(dirname "$0")/.." && pwd)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
git clone -q --shared "$src" "$scratch/repo"
cd "$scratch/repo"
cp "$src/scripts/check-ci.sh" scripts/

manifest=manifests/sg13g2-serdes.json
envelope=$(jq -er '.evidence["2.analog"].file' "$manifest")
old=$(jq -er '.source' "$envelope")
record=layout/analog/top/records/2099-01-01-t000000-abcdef0
gds="$record/serdes_analog_top.gds"
mkdir "$record"
cp "$old" "$gds"
git add -- "$gds"

# The newer record intentionally also makes the independent LVS evidence stale.
# Require a failing exit and the item-specific diagnostic for each negative.
expect_error() {
  if bash scripts/check-ci.sh fresh >"$scratch/log" 2>&1 ||
      ! grep -qF "2.analog $1" "$scratch/log"; then
    cat "$scratch/log" >&2
    echo "expected fresh to reject 2.analog $1" >&2
    exit 1
  fi
}

# The GDS bytes are identical. Only the old record's path gives it away.
expect_error "attestation must identify $gds"

# Point both paths at the new record, then change only its bytes.
jq --arg gds "$gds" '.source = $gds | .provenance.input.path.path = $gds' \
  "$envelope" >"$scratch/envelope"
cp "$scratch/envelope" "$envelope"
printf x >>"$gds"
git add -- "$gds" "$envelope"
expect_error "attestation must identify $gds"

hash="sha256:$(sha256sum "$gds" | cut -d' ' -f1)"
# Half-refreshed envelope: provenance bumped, stream_readable left stale.
jq --arg hash "$hash" '.provenance.input.content_hash = $hash' \
  "$envelope" >"$scratch/envelope"
cp "$scratch/envelope" "$envelope"
git add -- "$envelope"
expect_error "attestation must identify $gds"

jq --arg hash "$hash" '.provenance.input.content_hash = $hash |
  (.attestation.checks[] | select(.check == "stream_readable").content_hash) = $hash' \
  "$envelope" >"$scratch/envelope"
cp "$scratch/envelope" "$envelope"
git add -- "$envelope"
expect_error "manifest hash must match $gds"

# An otherwise current envelope present on disk must be tracked as well.
jq --arg hash "$hash" '.evidence["2.analog"].content_hash = $hash' "$manifest" >"$scratch/manifest"
cp "$scratch/manifest" "$manifest"
git rm -q --cached -- "$envelope"
expect_error "requires a tracked attestation"
git add -- "$envelope"

bash scripts/check-ci.sh fresh >"$scratch/log" 2>&1 || true
if ! grep -qF 'fresh axis 10:' "$scratch/log" || grep -qF '2.analog' "$scratch/log"; then
  cat "$scratch/log" >&2
  echo "expected the corrected 2.analog binding to clear its diagnostic" >&2
  exit 1
fi

# Keep the newest record visible to Git, but leave its GDS only on disk. The
# checks that need no GDS must still report: the stale LVS request and the
# newest record's missing DRC report.
touch "$record/record.md"
git add -- "$record/record.md"
git rm -q --cached -- "$gds"
printf '\n' >>layout/analog/top/lvs/top.request.json
if bash scripts/check-ci.sh fresh >"$scratch/log" 2>&1 ||
    ! grep -qF 'require a readable tracked serdes_analog_top.gds' "$scratch/log" ||
    ! grep -qF 'fresh axis 10: analog LVS request differs from the recorded run' "$scratch/log" ||
    ! grep -qF "fresh axis 11: newest analog top record ${record##*/} has no tracked drc.json" "$scratch/log"; then
  cat "$scratch/log" >&2
  echo "expected the untracked GDS, the stale LVS request and the missing DRC report to be reported" >&2
  exit 1
fi
echo "test-analog-top-layout-fresh: OK"
