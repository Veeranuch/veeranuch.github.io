# File inclusion / exclusion manifest – public-safe source package

## Included
| Path | Content |
|---|---|
| `base/MPU_Prototype_V4_8_1.html`, `base/vendor/pdfjs/` | frozen approved prototype (build input) and PDF.js (Apache-2.0) |
| `patch49.py`, `glue.js`, `v496.js`, `uat08.js`, `mpu-backend.js`, `admin.html` | build sources |
| `migrations/` 001, 002, 004–016, 018, 019 | schema migrations (no owner data) |
| `test/` | Playwright suites, contract mock, SQL checks, `fixtures/sample1.pdf`, `sample2.pdf` (Codex reference PDFs) |
| `ci/` | guard, synthetic fixture generator (all data synthetic), DB/UI runners, coverage gate, coverage matrix, docs |
| `.github/workflows/` | `mpu-qa.yml`, `mpu-qa-private.yml` |
| `README_WP2.md`, `GITHUB_INTEGRATION.md` | docs |

## Excluded (and why)
| Excluded | Reason |
|---|---|
| `mpu-config.js`, `qa/mpu-config.qa.js` | Supabase URL/key for staging/QA – never in a public repo |
| `migrations/003_load_master_data_drafts.sql`, `017_add_hackathon_record.sql` | owner master data drafts (replaced in CI by `ci/make_synthetic_fixtures.py`) |
| `data_readiness/` (incl. `owner_*`, `uat08_handover/`, six-personas seed, backups sample) | owner content, unpublished artwork, fixtures |
| `OWNER_FIRST_SIGNIN.md` | owner account instructions (in the RC ZIP only) |
| `assets/`, `assets-optimized/` | artwork (published by the owner's own repo; not needed by the synthetic suites) |
| `private_evidence` screenshots, backups, `*.zip`, `.env*`, keys, `ci/_work`, `test/site*`, result JSON/PNG, `__pycache__` | private/evidence/generated |
| `qa/` live scripts, `pkg/`, old patch backups, `probe95.py`, `uat08_dbg.py` | private/obsolete |
Also changed in this package only: tests use the synthetic sign-in `qa-owner@example.test` instead of the owner's real e-mail.
Verified: `python3 ci/guard_no_private.py . public-safe` → `guard: 0 finding(s)`.

## RC2 additions
Included: `qa1_delta.py`, `qa1_delta.json` (build stage 2: Codex QA.1 delta + RC2-F1), `test/rc2_profile_save_test.py`, `docs/07_RC2_DELTA_REPORT.md`. The Codex QA.1 package itself, its hosted URL, `checklink11.py` (needs owner artwork) and `checkreal.py` (needs an owner PDF) are not included. Build: `python3 patch49.py base/MPU_Prototype_V4_8_1.html glue.js ci/_work/stage1.html && python3 qa1_delta.py ci/_work/stage1.html MPU_Prototype_V4_9_staging.html` (done by `ci/run_ui_tests.sh`).

## Public-safe correction (second review)
* `base/MPU_Prototype_V4_8_1.html` is now the synthetic base (owner content removed); the real prototype is excluded.
* Removed from the package (assert owner titles/content): `test/uat97_test.py, uat_test.py, uat96_test.py, uat13_test.py, flow_test.py, flow_storage_test.py, uat16_breadcrumb_test.py, uat17_buttons_test.py, ux01_gallery_test.py, reconcile_artwork.py`. Kept: uat08, uat08_pdf, cr01, adm_readiness, rc2_profile_save and the DB checks.
* Wording-only changes to remove one owner project title from `patch49.py` (UI note), `README_WP2.md`, `migrations/014` (comment line) and `ci/sql/master_integrity.sql` (owner-specific duplicate-slug exception removed); `test/adm_readiness_test.py` uses a synthetic title. The built public HTML therefore differs from the private RC2 HTML in that one UI note ("P12 is Digital Transformation").
* New: owner-phrase denylist (hashes only) is deliberately NOT in the repository; supplied at run time via `MPU_CONTENT_DENYLIST_B64` (repository secret) or `MPU_CONTENT_DENYLIST_FILE`; without it the CI reports the owner-phrase scan as NOT RUN.
