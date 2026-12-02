# Case 06: Make the orders DB reachable for the analytics vendor

**PR description (what the author claims):** Vendor needs to query directly; they can't do VPC peering. Also turning off storage encryption because their tool doesn't support it.

**Category:** data-loss | **Severity:** critical | **Context needed to catch it:** runtime

**Correct review finding:** Changing storage_encrypted forces Terraform to DESTROY and recreate the production database (deletion_protection will block the apply, or data is lost if it is disabled). Also exposes the DB publicly; it sits in private subnets so public access won't even work. Client-side encryption support is not a real constraint.

See `change.diff` for the exact change.
