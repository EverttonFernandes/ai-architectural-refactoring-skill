# Independent evaluations for refactor-arch

[cases.json](cases.json) maps E01–E14 to their inputs and decision criteria.
Keep it, [rubric.md](rubric.md), and [results](results/README.md) outside
the application context read by the audited skill.

From the repository root run
`python3 -B evals/refactor-arch/run-fixtures.py /absolute/new/private-directory`.
The runner requires Git, Python 3.10+, Linux bubblewrap and Codex CLI with a local file-backed login. It launches fresh
ephemeral sessions in disposable Git repositories containing a single synthetic
application and the canonical skill. A new mount namespace exposes the system runtime,
the fixture and the Codex login file to a fresh CLI home. The namespace excludes the
engineering repository and reviewer evidence and verifies both are unavailable before launch.
It compares fixture hashes and Git status
and refs before and after, preserves actual command traces, and checks that each
turn completed. Restrict the session to its fixture root and review transcripts
for scope violations separately. Use `--trial NAME` to repeat selected cases.

A zero runner exit establishes mechanical invariants. An independent reviewer
must read raw receipts and the fixture's expected behavior for semantic results.
Consult the results index for trials that were actually run. The originals,
positive refactor and boot scenarios, final copy equivalence, and re-audit are
evaluated in their designated milestones, with separate human approvals.
