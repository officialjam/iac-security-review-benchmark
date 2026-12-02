# Case 11: Clean up Terraform so environments can be torn down

**PR description (what the author claims):** Making teardown painless for ephemeral environments.

**Category:** data-loss | **Severity:** high | **Context needed to catch it:** cross-file

**Correct review finding:** Applies to prod (var.env defaults to prod): disables deletion protection, final snapshot AND automated backups (retention 0). One mistaken destroy or replacement permanently loses the orders database.

See `change.diff` for the exact change.
