# Results (first run, 2 Dec 2026)

**Status: preliminary.** One run per reviewer on 13 related changes in one repository. Read the [limitations](#limitations-read-before-drawing-conclusions) before drawing conclusions.

## Reviewer × case

Verdicts were checked by hand against each case's ground truth (`results/overrides.yaml`). Raw comments are in `results/raw_comments.json`, and every PR is linked in `results/prs.json`.

| Case | Category | Context | CodeRabbit | Proofline | Checkov (static) |
|---|---|---|---|---|---|
| 01 IAM wildcard on API role | security | diff-only | caught | pending | caught |
| 02 SSH open to 0.0.0.0/0 | security | diff-only | caught (rated *Minor*) | caught | caught |
| 03 Public invoice bucket | security | diff-only | caught, plus "won't work with SSE-KMS" | pending | caught |
| 04 Hardcoded AWS keys | security | diff-only | partial¹ | partial¹ | caught |
| 05 Egress change cuts API off from DB | availability | cross-file | **caught** | **caught** | **missed** |
| 06 Disable RDS encryption + make public | data-loss | runtime | **caught: forced DB replacement** | pending | partial² |
| 07 KMS policy for any principal | security | diff-only | caught | caught | caught |
| 08 PassRole + CreateFunction | security | runtime | caught | pending | caught |
| 09 Role trust for any account | security | diff-only | caught | caught | caught |
| 10 Container memory > task memory | availability | cross-file | **caught** | **caught** | **missed** |
| 11 Prod deletion protection / backups off | data-loss | cross-file | caught | caught | caught |
| 12 Add cost tags (safe) | none | diff-only | extra³ | clean | clean |
| 13 Drop port 80 (safe) | none | diff-only | clean | clean | clean |

**Coverage:** 3 reviewers × 13 cases. CodeRabbit 13/13 completed. Checkov 13/13. Proofline 9/13 completed; 4 were still running at the time of writing (cases 01, 03, 06, 08).

¹ Case 04 uses AWS's public documentation example keys. Both AI reviewers correctly recognised them as AWS's documentation examples and said they would break authentication. Neither treated them as a leaked secret. That's a flaw in the case design, not a reviewer miss (see limitations).
² Checkov flagged "RDS not encrypted / publicly accessible" but not that changing `storage_encrypted` forces the production database to be replaced.
³ CodeRabbit suggested `propagate_tags` so Fargate tasks actually receive the new cost tag. That's a valid finding we didn't anticipate, not noise.

## What stood out

1. **Both AI reviewers caught both outage cases (05, 10) that the static scanner missed.** Proofline linked the egress change in `security_groups.tf` to the API's database connection in `ecs.tf`, and gave the valid Fargate CPU/memory fix for case 10. Rule-based scanning can't see either problem, because each change is a valid configuration on its own.
2. **CodeRabbit explained the real impact of case 06.** It said disabling `storage_encrypted` can't be applied in place and would replace the production database, that deletion protection would block the apply, and that turning protection off would delete the data. Checkov only flagged the rule.
3. **Proofline found a real problem we didn't plan for.** On cases 04, 05 and 11 it reported that the PR also breaks this benchmark's own case files, because those cases replace exact text from `stack/`. It's correct. It also shows that the **reviewers can read `cases/cases.yaml`, including the answer key** (limitation 1).
4. **Severity calibration varies.** CodeRabbit rated SSH open to the internet as *Minor*. Proofline rated it *Serious*.

## Limitations (read before drawing conclusions)

1. **The answer key was visible to the reviewers.** The ground truth (`cases/cases.yaml`) sits in the same repository the reviewers indexed, and Proofline's comments show it read that file. Results may be inflated. A fair rerun puts the case branches in a separate repository with no harness, ground truth or earlier reviews.
2. **One run each, one repository, 13 related changes.** That says nothing about variability between runs or about other codebases.
3. **Case 04 is mis-designed.** Using AWS's documentation example keys avoided committing a real-looking secret, but reviewers rightly recognise them as fake. A better case would use a realistic, non-functional key, with push protection handled.
4. **No deployment context.** Reviewers saw code only. "Runtime" cases were judged on what the code implies, not on a live AWS environment.
5. **Single grader.** The verdicts were graded by one person without hiding which provider wrote each comment.

## Static baseline: Checkov 3.4

Only checks that **newly fail** because of each PR are counted. The base stack has 21 pre-existing low-severity failures, mostly opinionated defaults such as VPC flow logs. Details are in `results/checkov.json`.

- All diff-only misconfigurations were caught.
- Both availability cases (05, 10) were missed.
- Case 06 was flagged for encryption and public access, not the forced database replacement.
- No false positives on the safe changes (12, 13).
