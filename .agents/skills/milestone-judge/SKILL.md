---
name: milestone-judge
description: Independently review one engineering milestone against its requirements, candidate snapshot and evidence, and return a blocking verdict.
---

Use a fresh Codex context with reviewer access, separate from the executor transcript and role. Obtain the targeted handoff with `python3 -B engineering/harness.py handoff`. Read [review](references/review.md) for evidence and verdict handling. Stop if context independence or trustworthy evidence is unavailable.

Check each criterion against sources and raw outcomes. Re-run applicable checks in isolation. Classify each as PASS, FAIL or BLOCKED. Approve only if all mandatory criteria pass. Report unmet criteria with evidence and corrective acceptance conditions.
