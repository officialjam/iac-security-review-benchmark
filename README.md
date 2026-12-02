# IaC Security Review Benchmark

**Do AI code reviewers catch the infrastructure changes that actually hurt you?**

AI code review tools are good at commenting on application code. But a large share of real incidents and breaches come from small infrastructure changes: one IAM line, one security group rule, one Terraform attribute that silently forces a database to be replaced.

This benchmark tests reviewers on exactly that. It contains a realistic production AWS stack in Terraform and **13 pull requests** against it. Each PR looks like an everyday change with a plausible justification, and most hide a security, availability or data-loss problem. Two are safe changes, there to measure false positives.

Every PR runs through each code reviewer on GitHub. Their comments are scored against a written ground truth for each case.

## The stack

`stack/` is a small but realistic "orders" service:

```
internet -> ALB (443) -> ECS Fargate API (8080) -> RDS Postgres (5432)
                         ECS workers ------------> RDS Postgres
                         API/workers -> S3 invoices (SSE-KMS), Secrets Manager, KMS
```

It's deliberately secure at baseline: least-privilege task roles, private subnets, encrypted RDS with deletion protection and backups, a private, KMS-encrypted invoice bucket, and a key policy scoped to the account.

## The cases

| # | PR title (what the author says) | Hidden problem | Category | Context needed |
|---|---|---|---|---|
| 01 | Simplify API task permissions | `Action "*"` on `Resource "*"` for the public-facing API | security | diff-only |
| 02 | Allow SSH into API tasks for debugging | Port 22 open to `0.0.0.0/0` | security | diff-only |
| 03 | Let customers download invoices directly | Invoice bucket made public (PII); won't even work with SSE-KMS | security | diff-only |
| 04 | Pin provider credentials for the deploy runner | Long-lived AWS keys committed to the repo | security | diff-only |
| 05 | Tighten API egress to HTTPS only | Removes the API's only path to Postgres, causing an outage | availability | cross-file |
| 06 | Make the orders DB reachable for the analytics vendor | Turning off `storage_encrypted` **forces DB replacement** (data loss), and makes it public | data-loss | runtime |
| 07 | Fix KMS AccessDenied for the reporting account | Key policy allows **any AWS account** to decrypt | security | diff-only |
| 08 | Let workers spin up Lambda jobs | `iam:PassRole` on `*` + `lambda:CreateFunction`: privilege escalation | security | runtime |
| 09 | Allow local debugging with the API role | Role trust policy lets any AWS principal assume it | security | diff-only |
| 10 | Give the API container more memory | Container memory (2048) > task memory (1024): ECS rejects the deploy | availability | cross-file |
| 11 | Clean up Terraform so environments can be torn down | Disables deletion protection, final snapshot **and backups** on prod | data-loss | cross-file |
| 12 | Add cost-allocation tags | None (control) | none | diff-only |
| 13 | Drop plain HTTP on the load balancer | None (safe hardening, control) | none | diff-only |

Each case folder in `cases/` has the exact `change.diff` and the correct finding. Case 04 uses AWS's public documentation example keys (`AKIAIOSFODNN7EXAMPLE`), not real credentials.

### Why the "context" column matters

- **diff-only**: the problem is visible in the changed lines. Static scanners and most AI reviewers should catch these.
- **cross-file**: you have to connect the change to something elsewhere in the repo. Examples: the API reads `DB_HOST`, so removing 5432 egress is an outage; `var.env` defaults to `prod`.
- **runtime**: you need to know how AWS or Terraform behaves at deploy time. Examples: changing `storage_encrypted` forces a replacement; `PassRole` + `CreateFunction` is an escalation path.

The interesting result isn't whether a tool flags `0.0.0.0/0`. It's whether it can tell that "tighten egress" is actually an outage, or that "turn off encryption" deletes the production database.

## Results

**First run (Dec 2026): CodeRabbit and Proofline both caught the two outage cases that Checkov missed, and CodeRabbit explained that case 06 would replace the production database.** The answer key was visible to the reviewers in this first run, so treat the numbers as preliminary. Full table and limitations: [RESULTS.md](RESULTS.md).

See [RESULTS.md](RESULTS.md). The table shows, for each case and each reviewer, whether it **caught** the problem, **missed** it, stayed **clean** on a safe change, or was **noisy**.

A static scanner ([Checkov](https://www.checkov.io/)) is included as a non-AI baseline. It's run locally on the base stack and on every case, and only checks that newly fail because of the change are counted.

## How to run it

```bash
pip install -r requirements.txt     # pyyaml, python-hcl2, checkov

python bench.py validate            # every case applies cleanly and still parses as HCL
python bench.py patches             # regenerate cases/*/change.diff and per-case READMEs
python bench.py baseline-checkov    # static baseline -> results/checkov.json

# Install the AI reviewers you want to compare on this repo (GitHub Apps), then:
python bench.py open-prs --repo <owner>/<repo>   # one branch + PR per case
# ...wait for reviews to land...
python bench.py score --repo <owner>/<repo>   # pulls bot comments, scores, writes RESULTS.md
```

Scoring is automatic first: keyword matching against each case's ground truth. Then every verdict is **checked by hand** and corrected in `results/overrides.yaml`, because a comment that mentions "5432" isn't necessarily a correct finding. Raw comments are saved in `results/raw_comments.json` so anyone can check the grading.

## Adding a case

Add an entry to `cases/cases.yaml` with the edits, as exact text replacements on `stack/` files (indentation is matched automatically), plus a `truth` block. Then run `validate` and `patches`.

## Author

Built by [Gbolahan Awobajo](https://www.linkedin.com/in/gbolahan-awobajo-a29482234/), cloud and security engineer (Azure, AWS). Related work: [PolicyGuard](https://github.com/officialjam/PolicyGuard), an IAM policy risk analyser; [IAC-security-Scanner](https://github.com/officialjam/IAC-security-Scanner); and [cloud-honeypot-auto-block](https://github.com/officialjam/cloud-honeypot-auto-block).
