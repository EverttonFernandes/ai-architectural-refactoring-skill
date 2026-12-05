---
name: release-manager
description: Validate an approved milestone's release candidate and consolidate authorized repository versions under the existing Git governance.
---

From the repository root inspect `python3 -B engineering/harness.py next`. Read [release](references/release.md) when a candidate is ready for release preparation. Follow the repository Release Quality Gate and honor each distinct authorization for commits, tags and publication. Keep the authorial and official Git lineages separate. Verify artifacts before recording a release.
