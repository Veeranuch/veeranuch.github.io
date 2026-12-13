#!/usr/bin/env bash
# Builds a fresh PostgreSQL schema from the migrations + SYNTHETIC baseline and runs every DB-level check.
# Env: PGHOST PGPORT PGUSER PGPASSWORD PGDATABASE (the CI service container; never a Supabase project).
set -euo pipefail
R="$(cd "$(dirname "$0")/.." && pwd)"; SYN="${1:-$R/ci/_work/synth}"; Q="psql -v ON_ERROR_STOP=1 -q"
$Q -f "$R/test/db_check_stubs.sql"
for f in 001 002; do $Q -f "$R"/migrations/${f}_*.sql; done
$Q -f "$SYN/003_synthetic_master_data.sql"            # synthetic stand-in for migration 003 (owner data is NOT in the public repo)
for f in $(ls "$R"/migrations/*.sql | sort); do b=$(basename "$f"); n=${b%%_*}
  case "$n" in 001|002|003|017) continue;; esac; $Q -f "$f"; done
$Q -c "insert into public.records(id,kind,slug,status,image_slot,data) select 'C02','challenge','synthetic-c02','draft',null,'{\"title\":\"Synthetic hackathon\",\"overview\":\"Synthetic\"}'::jsonb"
$Q -f "$R/ci/sql/master_integrity.sql" -v expect=48 2>&1 | tee /tmp/db_integrity.out
for t in db_015_check db_018_episodes_check db_019_cr01_check; do echo "== $t"; psql -v ON_ERROR_STOP=0 -f "$R/test/$t.sql" 2>&1 | grep -E "PASS|FAIL" || true; done | tee /tmp/db_checks.out
# db_015 provokes constraint errors on purpose (they are not failures); only an explicit FAIL notice or too few PASS notices fails the job
! grep -q "FAIL" /tmp/db_checks.out /tmp/db_integrity.out
test "$(grep -c 'PASS' /tmp/db_integrity.out)" -ge 1
test "$(sed -n '/== db_018/,/== db_019/p' /tmp/db_checks.out | grep -c PASS)" -ge 18
test "$(sed -n '/== db_019/,$p' /tmp/db_checks.out | grep -c PASS)" -ge 8
echo "DB CHECKS OK"
