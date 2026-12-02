# Case 02: Allow SSH into API tasks for debugging

**PR description (what the author claims):** Need shell access to debug the slow-query issue in prod.

**Category:** security | **Severity:** high | **Context needed to catch it:** diff-only

**Correct review finding:** Port 22 opened to 0.0.0.0/0 on the API security group. var.admin_cidr already exists for this purpose; Fargate tasks also don't run sshd, so ECS Exec is the right tool.

See `change.diff` for the exact change.
