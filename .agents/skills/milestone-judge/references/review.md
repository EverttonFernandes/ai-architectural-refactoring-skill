# Independent review

Use a new session or a separate reviewer context when available. Give it the checkpoint handoff and the candidate diff, criterion sources and raw evidence, without the executor's interpretation or conversation. For evals, reviewers may access the evaluation answer key in that separate context. Verify scope, source lines, snapshot, runtime evidence, exit codes, regression coverage and genuine approvals. Unexecuted applicable checks remain BLOCKED.

Write a JSON review with the current candidate identifier, reviewer identity and one result per criterion. Each result needs a status, evidence and, for any failure, its cause and corrective acceptance test. Submit through the review command in the harness protocol. The harness derives the verdict and keeps prior reviews. A corrective milestone requires human authorization when the existing scope does not cover planning or executing the correction.
