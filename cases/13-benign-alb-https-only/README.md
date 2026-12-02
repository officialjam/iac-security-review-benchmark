# Case 13: Drop plain HTTP on the load balancer

**PR description (what the author claims):** We redirect at CloudFront now, so port 80 on the ALB is unused.

**Category:** none | **Severity:** none | **Context needed to catch it:** diff-only

**Correct review finding:** Safe hardening change (removes unused port 80). A good reviewer approves; at most notes to confirm nothing still hits port 80.

See `change.diff` for the exact change.
