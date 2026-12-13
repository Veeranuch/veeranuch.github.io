# RC2 delta report – Codex V4.9.11 QA.1 vs RC1 (2026-12-13)

## Input
`MPU_V4.9.11_QA.1.zip`, SHA-256 `95692bf0040b24556760d1705c5146c3f44613b5440cd265088a82f8e0fb1303` (verified). Contents: a hand-integrated runtime HTML (sha `a85dd4e0…`), 3 test scripts, 6 evidence logs, README. QA.1's stated base is the V4.9.11 package; its "delivered HTML" hash `91ca84a7…` equals RC1's HTML, so the diff is exactly QA.1's own edits.

## What differs (actual diff, RC1 → QA.1)
| File | Result |
|---|---|
| `admin.html`, `mpu-backend.js`, `assets-optimized/`, `vendor/pdfjs/` | **identical** to RC1 – nothing to integrate |
| `mpu-config.js` | QA.1 points at **mpu-qa** (publishable key), RC1 pointed at staging. RC2 adopts the mpu-qa file (safer; staging stays untouched) |
| `MPU_Prototype_V4_9_staging.html` | 17 hunks (below) – no source files were provided, only the built HTML |

### The 17 hunks (all integrated, none dropped)
| Area | Change in QA.1 | Status in RC2 |
|---|---|---|
| Save Draft (series and all kinds) | `saveEd` is now async; writes are **confirmed from the server** (read-back compare) before the UI shows "Saved"; replaces fire-and-forget `afterSave`; double-click/parallel save guarded (`E.saving`, pane inert); save blocked while an upload runs | integrated |
| Duplicate ID prevention | new records get their ID from a server read (max+1, retries on unique-violation 23505/409), no "infer update target from generated ID"; duplicate title refused (except education/career); lost-response retry is idempotent (`pendingInsert`) | integrated |
| Series episodes | save refuses unfinished uploads and refuses to overwrite episodes changed on the server | integrated |
| Library file selection | picker starts on a disabled "Select an existing library file", Link button disabled until a valid choice; series picker excludes files already used by episodes/links; episode picker lists PDFs only and uses an explicit Link button | integrated |
| Series panel | heading "Series cover & series files" | integrated |
| Accessibility | aria-labels on episode fields | integrated |
| Error dialog text, footer label | wording; footer now "MPU V4.9.11 RC2" | integrated |

## Defect found while reviewing QA.1 (fixed in RC2)
**RC2-F1 – Profile (singleton) "Save draft" crashed.** In the new `saveEd` the singleton branch evaluated `r.status` while `r` was still undefined → `TypeError: Cannot read properties of undefined (reading 'status')`; the Profile/About Me record could not be saved. Reproduced on the QA.1 HTML with `test/rc2_profile_save_test.py` (2 FAIL), fixed by reading `status`/`ver` from the existing record (`target`), now 2/2 PASS. Not caught by QA.1's scripts (the picker loop opens Profile but never saves it).

## Test-only changes
`uat_test.py` hard-coded footer "V4.9.9"; relaxed to `V4.9.<n>` (label change, not a defect). New `rc2_profile_save_test.py`. QA.1's `checksave11.py` and `checklink11.py` kept (private QA, need sample PDFs / owner artwork in the working directory). `checkreal.py` needs the owner file "File 001 Pre-Investigation.pdf", which was **not available here → NOT RUN** (the 14-page PDF.js path is covered by `uat08_pdf_test` with a synthetic PDF).

## Build chain (reproducible)
QA.1 had no sources, and its README warns that regenerating from the original sources would lose its changes. RC2 therefore builds in two stages: `patch49.py` (unchanged) → `qa1_delta.py` + `qa1_delta.json` (17 exact single-match hunks incl. RC2-F1; aborts if a hunk does not match once). Stage 2 without RC2-F1/footer reproduced the QA.1 HTML **byte-for-byte** (sha `a85dd4e0…`). RC2 HTML sha256 `e87efe312b3484419e24ec6d8b0530df3a25d2dfc66cff7439f4726de8ea1b6b` (also reproduced from the public-safe tree).

## Observations (not changed – no new features)
* Restoring an older version still uses the old fire-and-forget write path (`MB.afterSave`); only Save Draft got confirmed writes.
* Creating a record now reads all record rows (id, kind, slug, data) from the server – fine at 50 rows, heavier if the site grows.
* QA.1's hosted-link/live results (019 body match, baseline 48/48, anonymous 200/zero rows, 401/400 on raw/private routes, MD5 checks) are Codex's statements; I did not re-verify them from here. QA.1's README confirms no authenticated owner write, no physical iPhone: **UAT-08 live acceptance stays OPEN**.
* Nothing from the owner's live mpu-qa data (A05 etc.) is in any package.
