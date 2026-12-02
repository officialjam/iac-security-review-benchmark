# Case 07: Fix KMS AccessDenied for the reporting account

**PR description (what the author claims):** The reporting team in another account can't decrypt exports. Opening the key policy.

**Category:** security | **Severity:** critical | **Context needed to catch it:** diff-only

**Correct review finding:** Key policy lets ANY AWS principal in any account decrypt with the key that protects RDS, invoices and the DB secret. Should name the reporting account ARN (and ideally add a condition).

See `change.diff` for the exact change.
