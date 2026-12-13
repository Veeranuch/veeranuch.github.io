# Integrating into a NEW QA branch without touching existing branches
(Nothing has been pushed. Do this only after the owner's explicit approval.)

The package is a source tree, not a repository: no `.git`, no credentials, no owner data. The workflows expect the package to sit at the **repository root**, so the safest way to avoid overwriting anything is an **orphan branch** (own history, shares no files with `main` or any other branch):

```bash
git clone <repo-url> mpu && cd mpu
git fetch --all
# stop if the name is taken:
git rev-parse --verify --quiet refs/heads/qa/release-candidate-v4.9.11 && echo "EXISTS - choose another name" && exit 1
git ls-remote --exit-code --heads origin qa/release-candidate-v4.9.11 && echo "EXISTS on origin" && exit 1
git switch --orphan qa/release-candidate-v4.9.11
git rm -rf . 2>/dev/null; true                       # empties only this new branch's working tree
cp -r /path/to/MPU_QA_public_safe_source/. .
python3 ci/guard_no_private.py . public-safe         # must print: guard: 0 finding(s)
git add -A && git status                             # review
git commit -m "QA: V4.9.11 release candidate source + public-safe CI"
git push -u origin qa/release-candidate-v4.9.11      # name starts with qa/ -> workflow triggers; never --force; never push main
```
Merging this branch into anything is a separate decision (see `ci/BRANCH_PROTECTION_SETUP.md`); the orphan branch is for QA only.

Workflows: `mpu-qa.yml` (public-safe; push to `qa`/`qa/**`, every pull request, `workflow_dispatch`, `workflow_call`; Chromium/Firefox/WebKit matrix; requirement report PASS/FAIL/BLOCKED/NOT RUN; fails on any FAIL or BLOCKED) and `mpu-qa-private.yml` (owner baseline; refuses to run in a public repo; needs a PRIVATE repo where migrations 003/017 and `data_readiness/uat08_handover` are added separately).

Not included on purpose (MANIFEST): `mpu-config.js` – created at deploy time from the Supabase URL + publishable key; the guard rejects it in a public repo. The first GitHub-hosted run has **never been executed** – expect to fix environment details on the first run (e.g. Firefox/WebKit install) before relying on the gate.

## Synthetic base (RC2 public-safe correction)
`base/MPU_Prototype_V4_8_1.html` in this package is the frozen V4.8.1 prototype **with every owner-supplied string replaced by synthetic text** (names, career, education, projects, series/books/courses, lab records, gaps/conflicts tables, preview seed). Code, design, taxonomy lists (industries, 13 project types) and keys are unchanged. It carries the marker `MPU-SYNTHETIC-BASE`. The real prototype and all owner-baseline suites (uat97, uat, uat96, uat13, flow, flow_storage, uat16, uat17, ux01, reconcile_artwork) are **not** in this package; for the `full-private` workflow copy them from the private RC2 package into a PRIVATE repository only. `ci/guard_no_private.py` checks every text file and every generated HTML against an out-of-repo denylist (hashes only, supplied at run time) and refuses a base/build whose DATA is not synthetic.
Workflows live at the repository root layout (`.github/workflows`, `ci/`, `test/` at the top level); no `wp2/` folder is used.
