# Execution and checkpoints

Read `engineering/README.md` for the state protocol. `next` emits one milestone, its requirements, and the context for the next action. Open the milestone before choosing applicable sections of the specification. Read the academic requirement in the challenge when its interpretation matters. For M2 skill packaging, use §3 and official Agent Skills guidance. For testing, use §8. For Git release work, hand off to the release skill.

Persist the authorized work plan and mandatory check IDs before changing deliverables. Record decisions and evidence incrementally. On restart, compare the checkpoint with the actual Git state, rerun stale validations, and resume the first unfinished action. Use `evidence-dir` for raw transcripts instead
of temporary directories. Use `heartbeat M1` (substitute the active milestone)
before active work and between short batches, and `pause M1` for a deliberate
stop. Run long checks through the harness so their active timeout and partial
evidence are checkpointed. Keep the evaluation answer key, prior audits and the root README's manual findings out of evaluated product contexts. Build isolated input bundles by allowlist. Provide the reviewed application snapshot, relevant skill and approved destinations only. Keep reviewer artifacts outside those bundles.

For M1, agent-assisted reading produces a draft for human review. Record which findings and lines the student actually reviewed before completing the manual-analysis criterion.

When the judge rejects, preserve the review and record the corrective milestone through the harness. Start a correction only within the approved plan and remaining limits. Rerun affected validations and submit the new snapshot. Stop at external blockers, expired limits, persistent failure, or a materially changed authorization scope. Bind Phase 3, contract changes, destructive actions and remote writes to distinct approvals under the existing specification.

## Automatic role transitions

When `next` selects independent review, call Codex delegation with a fresh reviewer context (no history fork). For a TESTED maintenance checkpoint use `maintenance-handoff`; for a submitted milestone use `handoff`. Provide only the relevant skill instructions, required criteria, scoped diff, raw evidence and the applicable human approval, without the executor transcript. Give the reviewer read-only work and request a receipt. Wait within the configured bounds and submit the returned receipt through the matching review command. Never fill in or rewrite the verdict yourself. On rejection, use the authorized corrective scope and retry budget, then regenerate the packet and delegate again. A maintenance approval resumes the interrupted checkpoint.

For an approved milestone, invoke the release-manager role for read-only release preparation. Obtain its checklist and commit proposal, then ask the human for release authorization. Commits, tags and publication use their own authorizations. If delegation is unavailable, persist the exact blocker and leave the candidate pending.
