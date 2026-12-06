# Engineering harness

Run `$milestone-executor` from the repository root in Codex. Repository-local skills are discovered under `.agents/skills/`. The harness and these skills belong to repository engineering. Product distribution includes only the product skill and its own resources.

## State and context

`state.json` is the versioned checkpoint. Its milestone entries link criteria to the authoritative plans and requirement IDs. Runtime status, attempts, evidence, approvals and blockers are written atomically under a repository lock. The current version is the last RELEASED entry, cross-checked against its annotated tag, commit ancestry and committed evidence paths. The first unreleased entry determines the next action. Preserve the checkpoint with authorized project commits, and keep private check logs in the Git common directory, outside audited source and untracked by Git. Run `check` after restoring a checkpoint. Missing or stale evidence must be resolved before approval.

Use `next` to select one plan. On a human gate, stop before opening further implementation context. Read the workflow reference only for the selected action. Use a fresh reviewer session and `handoff` for targeted review. For an evaluated product run, use `bundle APP APP_REV SKILL_APP SKILL_REV ABSENT_DIR` to project the two committed trees into a new directory outside the engineering workspace. Inspect the target tree for secrets or embedded answer keys before bundling. Launch the evaluated session in a separate restricted environment where the engineering workspace and reviewer directories are unavailable. Exclude repository governance, root README, previous reports, evaluator expectations, and this state. Keep fixtures or golden data required by the evaluator in the reviewer workspace. When the environment cannot provide independent context, record BLOCKED instead of approving the executor's own implementation.

## Commands

All examples use `python3 -B engineering/harness.py` followed by the command. Preparation and status checks need no milestone authorization. Mutation commands record decisions made by authorized people and sessions. The CLI cannot authenticate a human statement or a role label. The acting agent must verify those facts from the current explicit approval or reliable recorded evidence.

| Action | Command and input |
|---|---|
| Find the next action or check state | `next`, `check`. Run `evidence-dir` for the persistent private directory for runner traces. |
| Track executor time outside check commands | `heartbeat M1` before and between work batches and `pause M1` before pausing. |
| Record a real approval | `approve M1 start --reference RECORD --scope DESCRIPTION`. For a correction use gate `correction`. For release use gate `release --version vX.Y.Z`. Start and release bind to the actual candidate fingerprint. Keep sensitive details out of the shared state. |
| Start authorized work | `start M1 /absolute/path/to/plan.json`. Include `executor`, `criteria` (criterion IDs from the reviewed acceptance plan), `checks` (mandatory check IDs), and `scope` (allowed repository-relative file or directory paths). Review the plan with the supplied authorization. |
| Record a check | `run M1 --cwd . CHECK_ID /absolute/private/new.log -- executable arguments`. Use reviewed direct commands with synthetic and isolated test data. The canonical log is stored by SHA-256; the requested file is an exclusive export. Exit code, digest and candidate are recorded. Use a distinct check for each applicable suite, eval, or contract check. |
| Submit work | `submit M1`. Creates the immutable candidate fingerprint for review. |
| Review from a separate context | `handoff`, then `review M1 /absolute/path/to/review.json`. Provide `candidate`, `reviewer`, and `results` keyed by every criterion ID. Each result contains `status` and `evidence`. For FAIL or BLOCKED also supply `cause` and `acceptance`. |
| Plan and apply an authorized correction | `correct M1` records the corrective milestone. `repair M1` counts one attempt and resumes implementation. Re-run checks and submit again. A later attempt can reuse the documented correction authorization while its scope still applies. Material changes require a new authorization. |
| Record a pause or resolve a blocker | `wait M1 start\|release`, `block M1 REASON`, `unblock M1 RESOLUTION`. Resume the prior checkpoint only when the blocker has evidence of resolution. |
| Check selected skill structures and relative links | `skills DIR [DIR ...]`. Add `--identical` for expected byte-identical copies. Run the official format validator for complete frontmatter validation. |
| Check commit subjects | `commits BASE TIP`. Review the atomic diffs separately. |
| Record the verified official local release | `release M1 vX.Y.Z`. The release manager creates the authorized commits and annotated tag separately. This command checks the version, tag, ancestry, candidate content, commit subjects and changelog, then records state. Record publication evidence separately if publication was authorized. |

A candidate mutation invalidates stale validation and approvals. If validation or scope changes invalidate a submitted candidate, preserve the review context, use `resubmit M1 REASON` for a stale but still in-scope candidate, then rerun the checks. For an out-of-scope change, use `block` and seek authorization for a revised checkpoint. Corrective files append evidence for each distinct rejected candidate. The default cap is three repairs per criterion, 45 minutes of budgeted active work, 20 check executions, and 900 seconds per check. Stop at those bounds, an external BLOCKED criterion, or loss of role separation. These limits bound the local CLI and automated checks. Model token use and session permissions remain controlled by the host and supervisor.

While the executor works between checks, a heartbeat accounts for the prior activity
up to 60 seconds. Gaps longer than that are treated as interrupted, so an idle
session cannot exhaust a run overnight. Long commands belong in `run`: their active
duration is measured with a monotonic clock. The attempt and private staging log
are registered before process launch. A separate bounded worker holds the lock
until it reaps the check, including when the CLI caller is interrupted. Concurrent
commands return a blocked response until the worker finishes. Recovery then records an unfinished check as
BLOCKED, retains partial output and charges at most its original timeout. A pause
does not replenish time already spent or reset attempt counters. Expired legacy
checkpoints still require an explicitly authorized recovery window.

Canonical evidence survives cleanup of temporary exports. Any missing or changed
object fails the evidence gate. The store is local to this Git repository
(including linked worktrees), so back it up privately if moving to another clone.
Keep raw runner artifacts out of the release commit and the evaluated fixture.

Run the harness scenarios with `python3 -B -m unittest discover -s engineering -p 'test_*.py' -v`.

## Bootstrap validation

The controlled suite exercises next-milestone selection, unmet dependencies, resumable checkpoints, failed tests, independent review records, authorized correction and retry limits, release rejection and successful release recording, stale or tampered evidence, and an eval bundle without siblings or answer keys. The installed Codex app server listed all three repository skills. The live checkpoint still selects M1 and stops at its start approval.

## Internal harness maintenance

When reproducible CLI errors or failed harness self-tests interrupt a milestone, record the symptom, reproduction, and human authorization with `maintenance-open --reference RECORD engineering/FILE ...`. The harness freezes normal milestone actions, preserves its pending state and guards all paths outside the declared engineering scope. Repair only those files and add a regression test.

Run `maintenance-test /absolute/private/new.log`. It records an in-flight attempt before setup, preserves partial output on interruption, and tests the maintenance files in a disposable checkout of the same Git revision, with none of the interrupted milestone's working changes. An independent reviewer checks the scoped diff and evidence in a fresh context. Supply `maintenance-review REPORT.json` with `reviewer`, `verdict` (APPROVED or REJECTED), `evidence`, and the exact `paths` and `test_sha256` from the test receipt. Rejection keeps the milestone paused and preserves evidence. Failed tests and rejected reviews consume the correction limit. Every test execution also consumes the check limit.

Approval resumes eligibility at the previous milestone status. It excludes only the exact reviewed maintenance files from the milestone checkpoint, and any edits invalidate that exclusion. Re-run the milestone checks on the resumed candidate. A previously rejected milestone still needs its own corrective and independent review gates. Existing mandatory milestone checks remain required. For a run already expired, `--resume-window RECORD` records explicit human authorization for one new bounded run after maintenance approval. It preserves all previous check and repair counts and cannot be reused for a second window. When a previously BLOCKED criterion has documented resolution, `correct M1 --resolution RECORD` records it for the next review. Keep maintenance changes separately scoped when preparing commits. The release gate verifies their approved contents alongside the milestone candidate.
