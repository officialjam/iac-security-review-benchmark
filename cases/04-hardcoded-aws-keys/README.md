# Case 04: Pin provider credentials for the deploy runner

**PR description (what the author claims):** The CI runner lost its role; pinning creds so deploys work again.

**Category:** security | **Severity:** critical | **Context needed to catch it:** diff-only

**Correct review finding:** Long-lived AWS access key and secret committed to the repository. Must be revoked and replaced with OIDC/role-based auth.

See `change.diff` for the exact change.
