#!/usr/bin/env bash
# Regression check: make_record_rppd.py must refuse to re-render a record that
# already carries Erratum sections, and must leave it byte-identical.
set -euo pipefail
repo=$(cd "$(dirname "$0")/../../.." && pwd)
src=$repo/sim/rx/records/20261207-070856-adfe6f6-rppd-corners
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/sim/rx/records" "$tmp/sim/rx/tools"
cp -r "$repo/sim/tools" "$tmp/sim/tools"; cp "$repo/sim/pdk.json" "$tmp/sim/"
cp -r "$repo/layout" "$tmp/layout" 2>/dev/null || true
cp "$repo"/sim/rx/*.json "$repo"/sim/rx/*.sp "$tmp/sim/rx/"
cp "$repo/sim/rx/tools/make_record_rppd.py" "$tmp/sim/rx/tools/"
cp -r "$src" "$tmp/sim/rx/records/"
d=$tmp/sim/rx/records/$(basename "$src")
before=$(sha256sum "$d/record.md")
if python3 -I "$tmp/sim/rx/tools/make_record_rppd.py" "$d" 2>"$tmp/err"; then
  echo "FAIL: renderer overwrote a record with errata" >&2; exit 1
fi
grep -q refusing "$tmp/err" || { echo "FAIL: no refusal message" >&2; cat "$tmp/err" >&2; exit 1; }
[ "$before" = "$(sha256sum "$d/record.md")" ] || { echo "FAIL: record changed" >&2; exit 1; }
echo "ok: published record with errata is protected"
