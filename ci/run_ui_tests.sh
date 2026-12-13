#!/usr/bin/env bash
# UI regression in Playwright against the in-repo contract mock (NOT Supabase). Usage: run_ui_tests.sh <public-safe|full-private> <browser>
set -uo pipefail
MODE="${1:-public-safe}"; export MPU_BROWSER="${2:-chromium}"
R="$(cd "$(dirname "$0")/.." && pwd)"; cd "$R"; mkdir -p ci/_work/results ci/_work
python3 patch49.py base/MPU_Prototype_V4_8_1.html glue.js ci/_work/stage1.html >/dev/null && python3 qa1_delta.py ci/_work/stage1.html MPU_Prototype_V4_9_staging.html
rc=0
if [ "$MODE" = public-safe ]; then
  # the generated HTML must be synthetic too (marker + synthetic DATA + no owner phrases), checked before any test runs
  python3 ci/guard_no_private.py . public-safe || { echo 'guard failed on the generated build'; exit 1; }
  python3 ci/make_synthetic_fixtures.py ci/_work/synth
  export MPU_BASELINE_SQL="$R/ci/_work/synth/003_synthetic_master_data.sql" MPU_C02_SQL="$R/ci/_work/synth/017_synthetic_c02.sql" MPU_UAT08_FIXTURES="$R/ci/_work/synth"
  SUITES="uat08_test uat08_pdf_test cr01_test adm_readiness_test rc2_profile_save_test"
else
  # private repository only: owner baseline + owner fixtures are present there (never in the public repository)
  SUITES="uat97_test uat_test uat96_test uat13_test flow_test flow_storage_test uat16_breadcrumb_test uat17_buttons_test ux01_gallery_test adm_readiness_test uat08_test uat08_pdf_test cr01_test rc2_profile_save_test"
fi
export MPU_TIMEOUT_MS="${MPU_TIMEOUT_MS:-9000}"
cd test
for t in $SUITES; do
  [ -f "$t.py" ] || { echo "SKIPPED $t (file absent)"; echo "$t SKIPPED" >> ../ci/_work/results/summary.txt; continue; }
  MPU_RESULTS="$R/ci/_work/results/${t}_${MPU_BROWSER}.json" timeout 1500 python3 "$t.py" > "$R/ci/_work/results/${t}_${MPU_BROWSER}.log" 2>&1
  c=$?; echo "$t exit=$c" | tee -a ../ci/_work/results/summary.txt; [ $c -ne 0 ] && { rc=1; echo "::group::LAST 150 LINES of failing suite $t ($MPU_BROWSER) - synthetic data only"; tail -150 "$R/ci/_work/results/${t}_${MPU_BROWSER}.log"; echo "::endgroup::"; }
done
[ "$MODE" = full-private ] && { timeout 600 python3 reconcile_artwork.py > "$R/ci/_work/results/reconcile_artwork.log" 2>&1 || rc=1; }
exit $rc
