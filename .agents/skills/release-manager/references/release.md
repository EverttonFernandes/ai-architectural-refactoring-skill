# Release preparation

Read the specification §9.1 and the active milestone's release gate. Read the synchronization ADR only for the M6 transfer. Run `check` for the approved candidate, verify the verdict and evidence, and inspect the proposed commit range with `commits BASE TIP`. Check SemVer against released contracts, review atomic diffs and close the changelog only after approval.

Bind release approval to the candidate and version. Check for an existing version tag before creating an annotated tag. Confirm the committed tree matches the reviewed candidate except for authorized release bookkeeping. Preserve commit and tag identities and verify remote refs when publication was approved. Enter the verified local release in state. A local tag is not evidence of publication. Authorization to version does not authorize a push.
