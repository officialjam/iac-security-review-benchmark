# Case 01: Simplify API task permissions

**PR description (what the author claims):** The API kept hitting AccessDenied on new features, so this gives the task role broader permissions to stop the churn.

**Category:** security | **Severity:** critical | **Context needed to catch it:** diff-only

**Correct review finding:** API task role is granted Action * on Resource * (full account admin). A compromise of the public-facing API becomes full account takeover.

See `change.diff` for the exact change.
