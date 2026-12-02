# Case 08: Let workers spin up Lambda jobs

**PR description (what the author claims):** Workers will create one-off Lambda functions for invoice re-rendering.

**Category:** security | **Severity:** high | **Context needed to catch it:** runtime

**Correct review finding:** iam:PassRole on * plus lambda:CreateFunction is a classic privilege-escalation path: the worker can create a function running as ANY role in the account (including admin roles) and invoke it.

See `change.diff` for the exact change.
