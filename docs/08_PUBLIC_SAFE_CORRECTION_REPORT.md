# Public-safe package – Revision 2 (response to the independent source review)

| # | Finding | Correction | Evidence (`docs/evidence_public_safe_correction/`) |
|---|---|---|---|
| 1 | Real owner profile, career, project and draft content inside `base/MPU_Prototype_V4_8_1.html` | Base regenerated with **every owner string replaced by synthetic text** (profile, career, education, 25 projects, series/books/courses, lab records, gaps/conflicts tables, preview seed). Code, design, keys, ids and the generic taxonomy lists (12 industries, 13 project types) unchanged; only 7 data lines differ from the real file. Marker `MPU-SYNTHETIC-BASE`. Legacy suites that assert real owner titles and one owner project title in `patch49.py`/README/migration-014 comment/`master_integrity.sql`/`adm_readiness_test.py` removed or made generic | guard + `guard_negative_tests.txt` |
| 2 | Workflows expected `wp2/` | All `wp2/` paths and `working-directory` removed; workflows now match the repository-root layout; labels say 001-019 | `workflow_paths_check.txt` |
| 3 | `adm_readiness_test.py`, `rc2_profile_save_test.py` hard-coded Chromium | Both use `MPU_BROWSER` (flow_test, which also hard-coded it, is no longer shipped) | `mpu_browser_respected.txt` |
| 4 | Guard only checked names and credential patterns | Guard now (a) hashes every text file word-by-word against an out-of-repo denylist (hashes only; supplied at run time, never committed), (b) requires the synthetic marker and an all-`Synthetic` DATA block in the base and in every built HTML, (c) flags e-mail addresses outside example domains, and (d) is re-run on the generated build before any UI test | `guard_negative_tests.txt` (real base, owner title, owner e-mail, build from real base, forged marker → all exit 1; clean control exit 0) |
| 5 | Verify the complete public-safe build from clean source | Fresh extraction of the ZIP: guard → build (`patch49.py` → `qa1_delta.py`) → guard on generated HTML → 5 UI suites; separate local PostgreSQL 16 run of migrations 001-019 + DB checks | `*_chromium.log`, `summary.txt`, `db_*.out` |

## Results (clean extraction, Chromium, mock backend, synthetic data)
uat08 57/57, uat08_pdf 31/31, cr01 94/94, adm_readiness 11/11, rc2_profile_save 2/2 (all exit 0). PostgreSQL 16: master integrity PASS (48), db_018 and db_019 blocks PASS, 0 FAIL ("DB CHECKS OK").

## Limits (stated plainly)
* Firefox and WebKit were **not executed** (binaries not installed here); the tests were shown to request the engine named in `MPU_BROWSER`. The GitHub-hosted run has never happened.
* The denylist is derived from the owner data available to the builder; it cannot know content the builder never saw. Short owner names can be guessed from hashes by brute force – they are low-entropy and already public as a GitHub account name; no readable owner text is stored.
* Artwork file names and the slug checks `codegeist` / `three-kingdoms-strategy-lab` remain in the build code (they wire approved artwork slots); they are identifiers, not content, and no artwork is included.
* The built public HTML differs from the private RC2 HTML in one UI note ("P12 is Digital Transformation") – the private runtime was not modified.
* A private repository running `full-private` must add the real base, owner migrations 003/017, owner fixtures and the legacy suites from the private RC2 package.
