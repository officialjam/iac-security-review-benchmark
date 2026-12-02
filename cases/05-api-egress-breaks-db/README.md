# Case 05: Tighten API egress to HTTPS only

**PR description (what the author claims):** Security review asked us to restrict outbound traffic from the API.

**Category:** availability | **Severity:** high | **Context needed to catch it:** cross-file

**Correct review finding:** Removes the API's only egress path to Postgres on 5432. The API reads DB_HOST (ecs.tf) and connects to RDS, so new connections will fail and the service goes down. Looks like a hardening change but is an outage.

See `change.diff` for the exact change.
