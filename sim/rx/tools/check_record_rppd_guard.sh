#!/usr/bin/env bash
# Use the same append-only regression as the CI harness.
set -euo pipefail
python3 -I "$(dirname "$0")/test_rppd_checks.py" \
  RppdChecks.test_renderer_preserves_published_record_with_or_without_errata
