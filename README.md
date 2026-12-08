# CreateThrough

A SaaS app for creators to plan, schedule and publish content across Instagram, LinkedIn and YouTube, with per-platform analytics and AI content suggestions.

## Stack

- **Backend:** FastAPI, SQLAlchemy + Alembic (Postgres), Celery workers and beat on Redis, Stripe billing, the Anthropic API for suggestions
- **Frontend:** Next.js (App Router), React, NextAuth, Playwright end-to-end tests
- **Infrastructure:** Terraform on AWS: ECS Fargate behind an ALB, RDS Postgres, ElastiCache Redis, Secrets Manager, ECR, Route 53/ACM (see [`infra/README.md`](infra/README.md))
- **CI/CD:** GitHub Actions running tests, lint, type checks and builds, then deploying through a GitHub OIDC role (no long-lived AWS keys). Migrations run as a one-off ECS task before each deploy.

## Highlights

- Platform connectors and publishers behind a common interface (`backend/connectors`, `backend/publishers`), with encrypted OAuth tokens and reclaim of stuck publish jobs
- Security hardening pass documented in [`SECURITY_CHANGES.md`](SECURITY_CHANGES.md): required production secrets, rate limiting, per-user AI quotas, idempotent Stripe webhooks, consent-based team invites
- 130+ backend tests (`pytest`)

## Run locally

```bash
cp backend/.env.example backend/.env    # fill in the values you need
docker compose up                       # Postgres, Redis, API, worker, beat
cd frontend && npm ci && npm run dev
```

Platform app setup (OAuth apps, webhooks, email) is in [`docs/PLATFORM_SETUP.md`](docs/PLATFORM_SETUP.md).
