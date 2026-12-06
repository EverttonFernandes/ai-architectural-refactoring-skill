# Defensive remediation

- Credentials: load from environment or approved secret store, report missing config
  without values, add only placeholders where needed. Flag possible exposed live
  credentials for owner-led rotation. Keep real values outside logs, reports and diffs.
- Queries: bind values with driver-native parameters and allowlist variable identifiers.
  Check valid values and ordinary edge-case strings in an isolated fixture.
- Access: verify identity and ownership or existing role policy at the protected boundary.
  Test allowed and denied contexts with synthetic identities. Preserve public behavior.
- Logs and responses: replace sensitive payloads with non-sensitive event metadata.
  Reflect field removals or type changes in the proposed contract delta and require
  human approval; preserve unrelated public fields and status codes.
- Password storage: use a maintained password-hashing/verification library and modern
  password KDF with unique salts. Require an approved migration or reset strategy for
  existing users. Do not read or transmit actual passwords or hashes in validation.
