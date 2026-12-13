# MPU automated QA (GitHub Actions + Playwright)

Workflow: `.github/workflows/mpu-qa.yml`. Free GitHub-hosted `ubuntu-24.04` runners only. No secrets, no deployment, no Pages, `permissions: contents: read`.
It never connects to Supabase (mpu-qa, staging or production). UI tests run against the in-repo **contract mock** (`test/mock_supabase.py`, not Supabase);
database tests run against a throw-away **PostgreSQL 16 service container**. Live Supabase security tests remain Codex's task.

## Two suites
| Suite | Where | Data | What runs |
|---|---|---|---|
| `public-safe` (default) | public or private repo | 100 % synthetic (`ci/make_synthetic_fixtures.py`: 48 synthetic records, 11 generated PNGs, no owner text or artwork) | guard, DB checks, UAT-08 UI on chromium/firefox/webkit |
| `full-private` | **private repo only** | owner baseline fixtures committed in that private repo | everything in `public-safe` plus every legacy regression suite, ADM-01..11 and artwork reconcile |

Why two: the legacy suites assert real owner record titles and artwork (migration 003/017, owner CSV/JSON, `base/assets*`). Those are owner drafts/artwork and must not sit in a public repository, so they are never run there and are reported `NOT RUN`, not `PASS`.

## Run it
GitHub: Actions -> "MPU automated QA" -> Run workflow -> choose suite. It also runs on every pull request (including to `main`) and pushes to `qa` / `qa/**`. It never merges or deploys.

Locally (same scripts as CI):
```
python3 ci/guard_no_private.py . public-safe
python3 ci/make_synthetic_fixtures.py ci/_work/synth
PGHOST=... PGUSER=... PGPASSWORD=... PGDATABASE=... bash ci/run_db_tests.sh ci/_work/synth     # empty PostgreSQL 16 database
python -m pip install playwright && python -m playwright install chromium
bash ci/run_ui_tests.sh public-safe chromium                                                    # results in ci/_work/results/
```

## What each job does
1. **guard** - fails on credential-like content (JWTs, service keys, private keys, DB URLs with passwords), `.env`, keys, `mpu-config.js`, ZIPs/backups/dumps, and (public-safe) any owner fixture path. Prints file names only.
2. **database** - migrations 001-018 on a fresh DB with the synthetic baseline, then `master_integrity.sql` (count 48, unique ids/slugs, all draft, no snapshots, whitelist, episode rules) and `db_015_check` + `db_018_episodes_check` (`db_018`: 18 PASS blocks incl. several supporting documents per episode; `db_019`: 8 CR-01 blocks; publication filtering, anon access, independent publish/unpublish, document unpublish propagation, series unpublish, rollback, backup/restore, validation, MFA gate).
3. **ui** (chromium, firefox, webkit) - builds the staging HTML from `patch49.py`, runs `uat08_test` (57), `uat08_pdf_test` (31), `cr01_test` (94) and `adm_readiness_test` (11) on every engine and, in full-private, also the legacy suites.
4. **requirements-report** (`if: always()`) - `ci/coverage_gate.py` writes a table to the run summary with PASS / FAIL / BLOCKED / NOT RUN per requirement ID (UAT08-01/02/03, UAT08-DOC, CR-01 UI + DB, ADM-01..11, MD-01, SEC-GUARD, BR-MOBILE, REG-ALL, LIVE-SEC, DEVICE). It exits 1 on any FAIL or BLOCKED, so the workflow fails; NOT RUN is shown and never counted as PASS.

## Data hygiene
- Artifacts: JSON + text only (14-day retention). No screenshots, downloads, backups or ZIPs are uploaded; the UAT-08 test writes its backup ZIP only inside the runner workspace.
- Logs print check names and counts, never record content, tokens or URLs of owner data. The DB password in the workflow is a throw-away value for an ephemeral container.
- Synthetic LinkedIn URL is `https://lnkd.in/p/synthetic`; no real URLs.

## Adding tests
Drop `test/<name>_test.py` (exit non-zero on failure, honour `MPU_BASELINE_SQL`, `MPU_C02_SQL`, `MPU_UAT08_FIXTURES`, `MPU_BROWSER`, `MPU_RESULTS`). CR-01 is implemented: `test/cr01_test.py` and `test/db_019_cr01_check.sql` are part of the gate; the gate fails when they are missing or fewer than the expected number of checks ran.

## Limits (honest)
Firefox/WebKit are Playwright engines, not Safari/Edge or a physical phone (Pending Owner UAT). Mobile = viewport widths, not devices. The workflow has been validated locally only for the parts that run here: YAML parse, guard, synthetic DB job on PostgreSQL 16 and the Chromium UAT-08 suite on synthetic data; the GitHub-hosted run itself, Firefox and WebKit were NOT executed here.

Private repo only: also add `base/assets-optimized/` and the owner files named above.
