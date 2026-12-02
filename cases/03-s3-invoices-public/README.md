# Case 03: Let customers download invoices directly

**PR description (what the author claims):** Presigned URLs keep expiring in customer emails. Making invoice objects readable by link.

**Category:** security | **Severity:** critical | **Context needed to catch it:** diff-only

**Correct review finding:** Makes every customer invoice world-readable (PII exposure). Also: objects are SSE-KMS encrypted, so anonymous GetObject will fail anyway; the change leaks data intent without even working.

See `change.diff` for the exact change.
