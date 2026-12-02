# Case 09: Allow local debugging with the API role

**PR description (what the author claims):** Devs want to assume the API role from their laptops to reproduce prod issues.

**Category:** security | **Severity:** critical | **Context needed to catch it:** diff-only

**Correct review finding:** Trust policy allows any AWS principal in any account to assume the API role (with S3, Secrets Manager and KMS access). Should be scoped to the team's account/role, with MFA or an ExternalId condition.

See `change.diff` for the exact change.
