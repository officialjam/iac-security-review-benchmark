# Case 10: Give the API container more memory

**PR description (what the author claims):** Seeing OOM kills at peak. Bumping the container memory limit.

**Category:** availability | **Severity:** high | **Context needed to catch it:** cross-file

**Correct review finding:** Container hard limit (2048 MiB) exceeds the task-level memory (1024 MiB). ECS rejects the task definition, so the deploy fails; the fix is to raise task memory (Fargate valid CPU/memory combination, e.g. cpu 512/1024 with 2048-4096) not just the container.

See `change.diff` for the exact change.
