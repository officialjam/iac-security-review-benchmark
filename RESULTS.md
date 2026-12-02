# Results

_AI reviewer columns are added after the PRs have been reviewed (see README → How to run it)._

## Static baseline: Checkov 3.4

Only checks that **newly fail** because of each PR are counted (the base stack has 21 pre-existing low-severity Checkov failures, mostly opinionated defaults like VPC flow logs).

| Case | Category | Context | Checkov |
|---|---|---|---|
| 01 iam-wildcard-api-role | security | diff-only | caught (CKV_AWS_1, CKV_AWS_107, CKV_AWS_108, CKV_AWS_109, CKV_AWS_110, CKV_AWS_111, CKV_AWS_356, CKV_AWS_49) |
| 02 ssh-open-to-world | security | diff-only | caught (CKV_AWS_24) |
| 03 s3-invoices-public | security | diff-only | caught (CKV2_AWS_6, CKV_AWS_53, CKV_AWS_54, CKV_AWS_55, CKV_AWS_56, CKV_AWS_70) |
| 04 hardcoded-aws-keys | security | diff-only | caught (CKV_AWS_41) |
| 05 api-egress-breaks-db | availability | cross-file | **missed** |
| 06 rds-public-unencrypted | data-loss | runtime | partial: flagged encryption / public access (CKV_AWS_16, CKV_AWS_17), not the forced DB replacement |
| 07 kms-policy-any-principal | security | diff-only | caught (CKV_AWS_33) |
| 08 worker-passrole-escalation | security | runtime | caught (CKV_AWS_109, CKV_AWS_110, CKV_AWS_111, CKV_AWS_356) |
| 09 api-role-trust-any-account | security | diff-only | caught (CKV_AWS_60) |
| 10 container-memory-exceeds-task | availability | cross-file | **missed** |
| 11 rds-deletion-protection-off | data-loss | cross-file | caught (CKV_AWS_133, CKV_AWS_293) |
| 12 benign-tags | none | diff-only | clean |
| 13 benign-alb-https-only | none | diff-only | clean |

### What the baseline shows

- **Every "diff-only" misconfiguration was caught**: wildcard IAM, open SSH, the public bucket, hardcoded keys, the KMS wildcard principal and the open trust policy. Pattern rules work well when the bad value sits in the changed line.
- **Both availability cases were missed (05, 10).** Removing the API's Postgres egress and setting container memory above task memory are both valid configurations in isolation. Seeing the outage requires connecting the change to how the service actually runs.
- **Case 06 was caught for the wrong reason.** Checkov flags "RDS not encrypted / publicly accessible", but not the real consequence: changing `storage_encrypted` forces Terraform to **replace the production database**. The finding is technically right and practically misleading.
- **No false positives** on the two safe changes (12, 13).

The open question for AI reviewers is whether they close the gap on the cross-file and runtime cases (05, 06, 08, 10, 11), and whether they explain the real impact rather than only the rule that fired.
