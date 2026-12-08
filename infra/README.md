# Infrastructure

Terraform for the production environment on AWS: ECS Fargate behind an ALB, with
RDS Postgres, ElastiCache Redis, Secrets Manager, ECR and a GitHub Actions OIDC
deploy role.

```
infra/
  modules/
    network/      VPC, public + private subnets, NAT, security groups
    data/         RDS Postgres, ElastiCache Redis, Secrets Manager
    ecs-service/  Reusable task definition + service + autoscaling
    edge/         ALB, ACM certificate, listeners, Route 53 records
    ci/           ECR repositories, GitHub OIDC provider and deploy role
  envs/
    prod/         Root module wiring the above together
```

The cluster runs five task definitions from two images: `api`, `worker` and
`beat` share the backend image; `web` runs the Next.js image; `migrate` is a
run-to-completion task definition with no service, invoked by CI before each
deploy.

## Prerequisites

- A registered domain with a Route 53 hosted zone. Registering the domain in
  Route 53 creates the zone automatically — in that case leave
  `create_hosted_zone` at its default of `false`. If the domain is registered
  elsewhere, set it to `true` and point the registrar at the resulting name
  servers.
- Terraform >= 1.7 and AWS credentials with administrative access for the first
  apply.

## HCP Terraform workspace

State and runs live in HCP Terraform. Create one workspace for this environment.

**Workspace settings**

- Terraform working directory: `infra/envs/prod`
- Execution mode: Remote
- Terraform version: 1.9 or later

**Set `alert_email`** as a Terraform variable on the workspace before the first
apply. It turns on a monthly budget (80% actual, 100% forecasted, 100% actual)
and daily cost-anomaly alerts. Both are free, and a new account holding
long-lived access keys should have something watching its spend. Without it the
resources are skipped and `terraform output billing_alerts` says so.

**Other Terraform variables** — none are required. `name`, `domain_name`,
`github_repository` and `region` all have committed defaults in
`envs/prod/variables.tf`; none of them are secrets. Set
`stripe_premium_price_id` and `stripe_team_price_id` on the workspace once the
products exist in Stripe, or leave them empty until billing is wired up.

**AWS credentials** (category "Environment", both marked sensitive)

`AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` for an IAM user with
administrative access.

Prefer [dynamic credentials](https://developer.hashicorp.com/terraform/cloud-docs/workspaces/dynamic-provider-credentials/aws-configuration)
once the account is bootstrapped: HCP Terraform authenticates to AWS over OIDC
and no long-lived keys are stored anywhere. It needs an IAM OIDC provider for
`app.terraform.io` plus a role, which is a small amount of setup — worth doing
before this workspace holds anything valuable.

**VCS connection.** Connecting the workspace to the GitHub repository gives you
speculative plans on pull requests and applies on merge to `main`. Set the
working directory above so unrelated application changes don't queue infra runs.

## First apply

VCS-driven: merge to `main` and confirm the apply in the HCP Terraform UI.

CLI-driven, from a machine with your HCP token (`terraform login`):

```bash
cd infra/envs/prod
export TF_CLOUD_ORGANIZATION=your-org
export TF_WORKSPACE=prod

cp terraform.tfvars.example terraform.tfvars  # local runs only; gitignored
terraform init
terraform apply
```

The first apply takes 15–25 minutes; RDS and the ACM DNS validation are the slow
parts. The services will start and fail their health checks until images exist
in ECR and the application secrets are populated — that is expected.

## Populating secrets

Terraform creates `<name>/app` in Secrets Manager with empty placeholder keys and
then ignores its contents, so real values never enter Terraform state or a plan
diff. **Secrets do not go in HCP Terraform variables** — the only thing the
workspace needs is AWS credentials.

`scripts/secrets.sh` is the way in. It merges, so values can be filled in as you
obtain them rather than all at once:

```bash
./scripts/secrets.sh missing                       # what is still empty
./scripts/secrets.sh set LINKEDIN_CLIENT_ID=... LINKEDIN_CLIENT_SECRET=...
./scripts/secrets.sh get                           # read them back
./scripts/secrets.sh edit                          # open the whole JSON in $EDITOR
```

Tasks read secrets at start, so restart a service after changing one:

```bash
aws ecs update-service --cluster createthrough-prod \
  --service createthrough-prod-api --force-new-deployment
```

Generate the cryptographic values fresh — do not reuse anything from a local
`.env`:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"          # JWT_SECRET
python -c "import secrets; print(secrets.token_urlsafe(48))"          # OAUTH_STATE_SECRET
python -c "import secrets; print(secrets.token_urlsafe(32))"          # AUTH_SECRET
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"  # ENCRYPTION_KEY
```

`DATABASE_URL` and `REDIS_URL` live in their own Terraform-managed secrets and
need no manual step.

`ENCRYPTION_KEY` is the Fernet key protecting stored OAuth tokens. If it is ever
lost or changed, every platform connection must be reconnected — back it up
somewhere you control.

## Connecting the pieces after the first apply

`terraform output` gives you the values the rest of the setup needs:

- `github_actions_role_arn` — set as the `AWS_ROLE_ARN` repository **variable**
  in GitHub (Settings → Secrets and variables → Actions → Variables). A role ARN
  is an identifier, not a credential; keeping it a variable means it shows in the
  job log, which makes a mismatch diagnosable. The deploy job assumes it over
  OIDC, so no AWS keys are stored in GitHub.

  Copy it with `terraform output -raw` or from the AWS CLI with `--output text`.
  HCP's web UI renders string outputs wrapped in quotes, which are easy to paste
  in by accident.

**The OIDC subject claim uses immutable numeric IDs.** GitHub mints it as
`repo:owner@<owner_id>/name@<repo_id>:ref:refs/heads/main`, not
`repo:owner/name:...`, so that renaming a repository or account cannot transfer
cloud trust to whoever claims the freed-up name. `github_repository_id` and
`github_repository_owner_id` must therefore be set, or the trust policy matches
nothing and every assume fails with an unhelpful "Not authorized to perform
sts:AssumeRoleWithWebIdentity". Find them with:

```bash
gh api repos/OWNER/NAME --jq .id     # repository id
gh api users/OWNER --jq .id          # owner id
```

Or read them straight off the `Inspect the OIDC token claims` step in a deploy
run, which prints the subject GitHub actually sends.
- `api_url` — register OAuth redirect URIs against `<api_url>/connect/{platform}/callback`
  for LinkedIn, Google and Meta, and point the Stripe webhook at `<api_url>/webhooks/stripe`.
- `app_url` — the site itself, and the base for verification and billing links.

## Cost

Roughly **$82/month** at idle in us-east-1, computed from published on-demand
rates rather than an actual bill:

| | Monthly |
|---|---|
| Fargate — api (0.25 vCPU), web, beat, worker on Spot | $28 |
| ALB (hourly + ~1 LCU) | $22 |
| RDS `db.t4g.micro` + 20 GB gp3 | $14 |
| ElastiCache `cache.t4g.micro` | $12 |
| CloudWatch, ECR, Secrets Manager, Route 53 | $6 |

Three settings move this materially:

**`enable_nat_gateway`** defaults to `false`, which saves about $34/month. Tasks
then run in public subnets with public IPs, and the task security group — which
admits only the ALB — is the sole inbound control rather than one layer of two.
That is a reasonable trade pre-revenue and a one-variable reversal later. Set it
to `true` before there is meaningful user data.

**`api_cpu` / `api_memory`** default to 256/512. Adequate for launch traffic;
raise them before a load spike rather than after.

**`worker_use_fargate_spot`** defaults to `true`, saving roughly 70% on the
worker. Spot reclaims capacity with a two-minute warning; sync tasks simply
retry, and an interrupted publish is recovered by
`tasks.publish.reap_stalled_publishes` rather than being stranded in the
`publishing` state. The API, web and beat services stay on on-demand capacity.

`db_multi_az = true` adds about $13 and is worth it once you have paying users.

## Notes on a few decisions

**Deploys come from CI, not Terraform.** `.github/workflows/ci.yml` builds both
images on a push to `main`, pushes them to ECR tagged with the commit SHA,
registers new task definition revisions with only the image swapped, runs the
`migrate` task and waits for it, and only then updates the four services. A
failed migration aborts before any service is touched — shipping code against an
un-migrated schema is worse than not shipping. CI reads the network
configuration off the running API service rather than duplicating subnet and
security group IDs as repository variables.

**Services ignore `task_definition` and `desired_count`.** CI rolls forward by
registering a new task definition revision, and application autoscaling owns the
task count. Without `ignore_changes`, every `terraform plan` after a deploy would
try to revert both.

**Redis transit encryption is off by default.** The cluster is only reachable
from the task security group inside the VPC. Turning it on
(`redis_transit_encryption_enabled = true`) switches the generated URL to
`rediss://`, which additionally requires Celery's `ssl_cert_reqs` to be
configured before the worker will connect.

**RDS has `deletion_protection = true` and takes a final snapshot.** Destroying
this environment is deliberately a two-step operation.

**One NAT gateway, not one per AZ.** `single_nat_gateway = false` gives per-AZ
redundancy for about $35/month more.
