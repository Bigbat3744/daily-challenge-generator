# Daily Coding Challenge Generator

A small serverless app on AWS. A static website calls an API, and a Python Lambda returns a random coding challenge. Everything is built with Terraform and deployed through GitHub Actions using OIDC, with no stored AWS keys.

**Live demo:** http://daily-challenge-frontend-f69a1f06.s3-website.eu-west-2.amazonaws.com
**API:** `GET https://rayofvvjz4.execute-api.eu-west-2.amazonaws.com/prod/challenge`

This was one of my first AWS projects. I later went back and audited it properly: fixed security problems, an unsupported runtime, missing logs, a broken CORS setup and Terraform state stranded on an old laptop folder. The [troubleshooting log](#troubleshooting-log) below covers both the original build and the clean-up.

## Architecture

```
 Browser
   │
   ├── GET page ──────────▶ S3 static website (index.html)
   │
   └── fetch() ───────────▶ API Gateway (REST, /prod/challenge, Lambda proxy)
                                    │
                                    ▼
                           Lambda (Python 3.12)
                                    │
                                    ▼
                           CloudWatch Logs (14-day retention)

 GitHub Actions ──OIDC──▶ IAM role (S3 list/put/delete on one bucket) ──▶ syncs frontend/ to S3
 Terraform state ───────▶ S3 backend with native locking
```

| Component | Details |
|---|---|
| Lambda | Python 3.12. Returns one of five challenges, writes a structured JSON log line per request, and sends a CORS header allowing only this site |
| API Gateway | REST API, `GET /challenge`, `AWS_PROXY` integration |
| S3 | Static website hosting for the frontend |
| IAM | Lambda role can write only to its own log group. CI role can only list, upload and delete objects in the frontend bucket |
| Terraform | Two stacks, both with S3 remote state: `terraform/` (the app) and `infra/deploy-role/` (the GitHub OIDC role) |
| GitHub Actions | On push to `main`, assumes the deploy role through OIDC and syncs `frontend/` to S3. Actions are pinned to commit SHAs |

## API

```bash
curl https://rayofvvjz4.execute-api.eu-west-2.amazonaws.com/prod/challenge
```
```json
{"challenge": "Write a Terraform module for EC2"}
```

## Deploy

Prerequisites: AWS CLI, Terraform 1.10 or later, an S3 bucket for Terraform state.

```bash
cd terraform
# backend.hcl (gitignored): bucket, key, region, use_lockfile = true
# terraform.tfvars (gitignored): bucket_name = "daily-challenge-frontend-..."
terraform init -backend-config=backend.hcl
terraform plan
terraform apply

API=$(terraform output -raw api_url)
SITE="http://$(terraform output -raw s3_website_url)"
curl -i -H "Origin: $SITE" "$API"     # expect 200 and an access-control-allow-origin header
aws logs tail /aws/lambda/daily-challenge-generator --since 5m
```

The Lambda zip is built from `backend/lambda_function.py` on every run with `archive_file`, so the deployed code always matches the source. Before deploying, run `python3 -m py_compile backend/lambda_function.py`.

## Security

- **No long-lived CI keys.** GitHub Actions assumes an IAM role through OIDC. The trust policy only accepts this repository's `main` branch.
- **Least privilege.** The CI role can only touch one bucket. The Lambda role can only write to its own log group.
- **CORS is restricted** to the site's own origin, not `*`.
- **State and secrets stay out of git.** `backend.hcl`, `*.tfvars` and state files are gitignored. State lives in a versioned, locked S3 backend.

## Cost

Effectively free at this traffic level. Lambda, API Gateway and S3 requests stay within the free tier. CloudWatch logs are kept for 14 days.

## Troubleshooting log

### From the original build

**1. Terraform couldn't create the IAM role or API Gateway (AccessDenied).**
The IAM user running Terraform was missing permissions. At the time, I attached `IAMFullAccess`, `AWSLambda_FullAccess` and `AmazonAPIGatewayAdministrator` to get it working. *Looking back:* that user's access key was also used by CI, so a leaked key could have taken over the account. It was replaced later (see #3).

**2. Wiring Lambda to API Gateway.**
I needed the handler name, the execution role and an `aws_lambda_permission` allowing API Gateway to invoke the function, all exactly right, before the endpoint worked.

### From the audit and clean-up

**3. CI used a long-lived key with admin-level permissions.**
*Fix:* created an OIDC role in its own Terraform stack, scoped to `s3:ListBucket`, `s3:PutObject` and `s3:DeleteObject` on the frontend bucket only. Switched the workflow to OIDC, confirmed a green deploy, then deleted the access key, the GitHub secrets and the old IAM user.

**4. Every deploy deleted the background image.**
*Symptom:* `assets/background.png` kept disappearing from the bucket. *Cause:* the workflow ran `aws s3 sync ./frontend ... --delete`, but Terraform uploads the image separately and it isn't in `./frontend`, so `--delete` removed it. *Fix:* added `--exclude "assets/*"` to the sync.

**5. Terraform state was stranded in an old local folder.**
*Symptom:* a fresh clone had no state, so Terraform would have tried to recreate every resource. *Cause:* the state file only existed in an old checkout on my laptop. *Fix:* backed it up, then migrated it to an S3 backend with locking (`terraform init -migrate-state`). The first `plan` afterwards showed `No changes`, confirming code, state and AWS all agreed.

**6. A plan tried to move a file into a bucket called "yes".**
*Symptom:* `bucket = "daily-challenge-frontend-..." -> "yes" # forces replacement`. *Cause:* `terraform.tfvars` was missing after I untracked it from git, so `plan` prompted for `bucket_name`, and I typed "yes" thinking it was a confirmation prompt. *Fix:* recreated the gitignored tfvars file and re-planned. *Lesson:* if Terraform asks for a value during `plan`, a variable is missing. Cancel and fix it rather than typing through the prompt.

**7. The Lambda wrote no logs at all.**
*Cause:* its role had no permissions. *Fix:* a Terraform-managed log group with 14-day retention, and a policy allowing `logs:CreateLogStream` and `logs:PutLogEvents` on that log group only. Also upgraded the runtime from Python 3.9, which is no longer supported, to 3.12.

**8. The website couldn't load challenges (CORS).**
*Cause:* the Lambda response had no `Access-Control-Allow-Origin` header, so browsers discarded it even though the API worked from `curl`. *Fix:* the Lambda now returns that header, with the site's origin passed in from Terraform as an environment variable.

**9. 502 after deploying: syntax error.**
*Symptom:* the API returned `502 Internal server error`. *Diagnosis:* the new CloudWatch logs showed `Runtime.UserCodeSyntaxError: unterminated string literal (line 26)`, a missing closing quote. *Fix:* corrected the line, and now run `python3 -m py_compile` before every deploy.

**10. Still 502: "Malformed Lambda proxy response".**
*Symptom:* the logs showed the Lambda succeeding, but the API still returned 502. *Diagnosis:* `aws lambda invoke` showed the response used `"statuscode"` instead of `"statusCode"`. Then `aws apigateway test-invoke-method` showed API Gateway's own error: `Execution failed due to configuration error: Malformed Lambda proxy response`. With a proxy integration, the response keys must match exactly. *Fix:* corrected the key and the header names, redeployed, and confirmed `200` with the CORS header.
*Lesson:* a Lambda that runs successfully can still break the API. When logs look clean but you get a 502, compare the raw Lambda output with the format API Gateway expects.

**11. Removed an unused DynamoDB table and a dead button.**
The table was never read or written, and the "Mark as Completed" button sent a `POST` the API didn't support. Both were removed, so the app only claims what it actually does.

**12. Repo was 49 MB because of files committed earlier. A 40 MB AWS CLI installer, Terraform provider binaries and old local state files were still in git history after being deleted from the folder. I made a mirror backup, used git filter-repo --invert-paths in a fresh clone to remove them from every commit, checked that the history no longer had them, and then force-pushed. The repo went from 49 MB to [X] MB. Afterwards, terraform plan showed no changes and the OIDC deploy passed. Lesson: removing a file from history doesn't make it private again. Old PR pages and clones can still hold it, which is why the access key was deleted before the clean-up.

## What's next

- [ ] Remove the 40MB `AWSCLIV2.pkg` and old provider binaries from git history
- [x] Removed unused script.js; gave the empty error.html real 404 content 
- [ ] Unit tests for the Lambda and a CI check that runs them
