# Severity and evidence

- CRITICAL: confirmed severe data/security effect or functional failure, or demonstrable collapse of responsibilities with critical impact.
- HIGH: strong responsibility, coupling, security or state defect that materially hampers maintenance, testing, or protection.
- MEDIUM: bounded performance, duplication, validation or standardization defect.
- LOW: readability, naming or unexplained literals with limited behavioral effect.

Start at the catalog's default and justify deviations with reachability, blast radius and evidenced impact. Check call sites and counterexamples. One finding can cite multiple lines; separate findings only for distinct root causes or independently testable remediation. Use actual relative paths and inclusive 1-based spans from the audited snapshot, stable F-IDs and a pattern mapping. Report confidence and material caveats. Keep uncertain candidates separate and do not count them. Findings do not inherit severity from a category name. Do not seed findings from the project name or impose an arbitrary quota on a healthy app.
