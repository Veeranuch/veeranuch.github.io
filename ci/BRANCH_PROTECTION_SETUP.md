# Quality gates before merging to main (setup instructions - nothing here has been applied)

The workflow does not push, merge or deploy. These are one-time settings the repository owner applies in GitHub (Settings -> Branches / Rules), after approval:

1. **Rule for `main`** (Settings -> Rules -> Rulesets -> New branch ruleset, target `main`):
   - Require a pull request before merging (at least 1 approval; the owner is the approver).
   - Require status checks to pass before merging, strict (branch up to date). Add these checks from `MPU automated QA`:
     `Repository guard ...`, `Database ...`, `UI - chromium`, `UI - firefox`, `UI - webkit`, `Requirement report ...`.
   - Block force pushes and deletion. Do not allow bypass for the QA workflow.
2. **QA branch**: create the designated branch `qa` (or `qa/<topic>`). Pushes to it run the suite automatically; open a PR from it to `main`.
3. **Actions settings** (Settings -> Actions -> General): Workflow permissions = *Read repository contents*; do not allow Actions to create or approve pull requests; for fork PRs require approval for first-time contributors.
4. **Private suite**: run `MPU automated QA (full-private)` only in a *private* copy that holds the owner fixtures; it fails immediately in a public repo. Its summary (requirement table) is the evidence for the legacy regression and ADM-01..11.
5. **Pages/deployment** stay under the owner's final approval: no workflow here deploys, and the `main` ruleset should keep Pages publishing manual.
6. Before the first merge: confirm the requirement report shows no FAIL or BLOCKED, `LIVE-SEC` has Codex's signed-off live result, and the owner's UAT items (DEVICE) are accepted.

Limits: a green run means the automated checks passed on the mock/throw-away PostgreSQL with synthetic data. It is not live Supabase validation and not real-device/Safari/Edge acceptance.
