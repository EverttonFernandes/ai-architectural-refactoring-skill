---
name: milestone-executor
description: Resume this repository's engineering milestones from persisted checkpoints, execute authorized work, and hand off validation for independent review.
---

From the repository root, run `python3 -B engineering/harness.py next`. Read the selected milestone and only its returned context. Read [workflow](references/workflow.md) for checkpoint commands and when planning, resuming or correcting work. An invocation alone grants no human authorization. Stop at an authorization or external blocker.

Implement the selected scope incrementally, collect validation evidence, and submit the same snapshot for independent judgment. Use a fresh context for `$milestone-judge` and provide the targeted handoff. Never author the verdict for your work. After a rejection, repair only authorized defects and resubmit. Hand an approved candidate to `$release-manager` only when its release gate is eligible.
