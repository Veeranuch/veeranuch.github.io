# Requirement coverage matrix - automated QA (V4.9.11)

Status vocabulary in the CI report: PASS / FAIL / BLOCKED (could not execute) / NOT RUN (outside the suite on purpose, never counted as PASS).
Suites: **public** = `mpu-qa.yml` on 100 % synthetic data; **private** = `mpu-qa-private.yml` (owner baseline, private repo only).

| Req ID | Requirement | Automated check (script) | Environment | public | private | Outside CI |
|---|---|---|---|---|---|---|
| UAT08-01 | Episode data structure | `uat08_test.py` (admin add/edit/delete/reorder/upload/replace/persistence, 24 checks) + `db_018` | mock + PG16 | yes | yes | live mpu-qa upload of the 11 artworks (Codex/Owner) |
| UAT08-02 | Series Detail rendering, uncropped artwork, responsive | `uat08_test.py` (13 checks, 1280 and 320/390/430 px) | mock + 3 engines | yes | yes | real devices, Safari, Edge |
| UAT08-03 | Episode publication security | `uat08_test.py` (20 checks) + `db_018` A-L (18 blocks) | mock + PG16 | yes | yes | live Storage/RLS and live individual publication (Codex) |
| UAT08-DOC | Several supporting PDFs per episode; PDF.js without download/print; document-level filtering; replace/remove; persistence; backup/restore | `uat08_pdf_test.py` (31 checks) + `db_018` block L | mock + PG16 | yes | yes | live Admin + Storage end-to-end (Codex) |
| CR-01 | My Lab shared lifecycle & deliverables on S01, S02, C01, C02, G01 | `cr01_test.py` (94 checks: 5 records x scenario + backup/restore) + `db_019_cr01_check.sql` (8 blocks) | mock + PG16 | yes (same ids, synthetic content) | yes (real records) | live Storage/RLS for My Lab documents (Codex) |
| ADM-01..11 | Admin data readiness | `adm_readiness_test.py` (11) | mock | yes (synthetic baseline) | yes (owner baseline + `03_reconcile_report.sql`) | live reconcile on mpu-qa (done once; Codex) |
| REG-ALL | All earlier regression (uat97 52, uat 42, uat96 23, uat13 33, flow 42, flow_storage 50, uat16 4, uat17 7, ux01, artwork reconcile) | `test/*_test.py`, `reconcile_artwork.py` | mock | NOT RUN (asserts owner records/artwork) | yes | - |
| BR-MOBILE | Desktop and mobile | widths 1280 / 430 / 390 / 320 inside the suites; engines chromium, firefox, webkit | mock | yes | yes | physical devices, Safari, Edge (Owner UAT) |
| SEC-PUB | Publication security + draft filtering | `db_015`, `db_018`, `db_019`, UI anon REST/Storage checks | PG16 + mock | yes | yes | live (Codex) |
| MD-01 | Master data integrity | `ci/sql/master_integrity.sql` (generic); `03_reconcile_report.sql` (owner hash) | PG16 | generic | generic + owner hash | live hash on mpu-qa (done) |
| SEC-OWNER-PHRASES | owner-phrase screening vs out-of-repo denylist (hashes) | guard | - | - | NOT RUN in CI until the MPU_CONTENT_DENYLIST_B64 secret is set |
| SEC-GUARD | No credentials, owner drafts, artwork, backups in repo/logs/artifacts | `ci/guard_no_private.py`, artifact whitelist | runner | yes | yes (secret scan; owner paths allowed in a private repo) | - |
| LIVE-SEC | Live RLS, Storage policies, MFA | - | mpu-qa | - | - | Codex |
| DEVICE | Physical devices, Safari, Edge, visual sign-off | - | - | - | - | Owner UAT |
| QA1-SAVE | Save path integrity after Codex QA.1 (Profile singleton save; Series Save Draft, duplicate-ID prevention and library selection are checked by the private-QA scripts `checksave11.py` / `checklink11.py` in the RC package, not in the public gate) | `rc2_profile_save_test.py` (2 checks) | mock | yes | yes | live Admin: Codex |
