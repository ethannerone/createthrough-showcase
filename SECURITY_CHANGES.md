# CreateThrough — Phase 0 Security Patch Set

Applied June 10, 2026. All 134 backend tests pass (130 original + 4 new). Verified live: prod
secret-guard rejects defaults, weak passwords return 422, security headers present, app boots
with 48 routes.

## Critical — secrets & data exposure
- **C1** Removed committed databases: `createthrough.db` (176 KB, real user emails + bcrypt hashes) and
  `backend/createthrough.db`. Added root `.gitignore` that excludes `*.db`, `*.sqlite*`, and `.env*`.
- **C2** Removed the hardcoded Fernet `encryption_key` default. `ENCRYPTION_KEY` is now required in
  production and the app refuses to start with the old default. Same treatment for `JWT_SECRET` and
  `STRIPE_WEBHOOK_SECRET`. (`backend/config.py`)
- **C3** Removed committed `frontend/.env.local` (real `AUTH_SECRET`).
  > **Action required from you:** rotate the JWT secret, the Fernet `ENCRYPTION_KEY`, the NextAuth
  > `AUTH_SECRET`, and any real OAuth/Stripe tokens that were in those files — they should be
  > considered compromised. If these files were ever committed to git, scrub history (BFG/filter-repo).

## High
- **H1** Email verification is now wired: a verification email is sent on signup and resend (skipped
  cleanly when no email provider is configured, e.g. local/test). (`routers/auth.py`)
- **H2** Signup now enforces a minimum password length (`MIN_PASSWORD_LENGTH`, default 8; set 12 in
  prod via env). 1-character passwords are rejected with 422. (`routers/auth.py`, `config.py`)
- **H3** Added rate limiting (`services/ratelimit.py`; Redis-backed since Sept 2026, in-memory fallback) on `/auth/session`,
  `/auth/signup`, `/auth/resend-verification`, and `/ai/suggestions/refresh`. Auto-disabled under tests.
- **H4** `/ai/suggestions/refresh` now has a per-user daily quota (`DAILY_REFRESH_LIMIT`, default 10)
  plus an IP rate limit, closing the unbounded-Anthropic-spend vector. (`routers/ai.py`)
- **H5** Stripe webhook idempotency: processed `event.id`s are persisted; duplicate/replayed
  deliveries are no-ops. (`routers/webhooks.py`, new `models/webhook_event.py`)
- **H6** Team membership now requires consent: `add_member` creates an **invited** membership and does
  NOT change the invitee's tier. The invitee accepts via `POST /teams/{team_id}/members/accept`, which
  is the only path that activates membership and inherits the team tier. Team analytics and tier
  propagation only include **active** members. `role` is now a `TeamRole` enum. A member can remove
  (leave) only themselves; the owner can remove anyone. (`routers/teams.py`, `models/team.py`,
  `routers/team_analytics.py`, `routers/webhooks.py`)

## Medium
- **M1** OAuth `state` is now signed with a dedicated `OAUTH_STATE_SECRET` (falls back to `JWT_SECRET`
  only in dev). (`config.py`, `services/oauth_state.py`)
- **M2** CORS origins are env-driven (`CORS_ORIGINS`); hardcoded localhost origins no longer ship to
  prod, and methods/headers are restricted. (`main.py`, `config.py`)
- **M4** Security headers middleware (X-Content-Type-Options, X-Frame-Options, Referrer-Policy, CSP,
  and HSTS in prod). (`main.py`)
- **M5 (partial)** Default access-token lifetime cut from 7 days to 60 minutes. Refresh-token rotation
  + server-side revocation still recommended as a follow-up. (`config.py`)
- **M6** Verification tokens now expire after 24h (enforced via `verification_sent_at`).
  (`routers/auth.py`, `models/user.py`)

## Deployment scaffolding
- `backend/Dockerfile` (non-root user, healthcheck) + `backend/.dockerignore`
- `docker-compose.yml` (Postgres + Redis + api + Celery worker + beat)
- `.github/workflows/ci.yml` (pytest, backend image build, frontend lint + build)
- `psycopg2-binary` added to `requirements.txt` for the Postgres `DATABASE_URL`
- `backend/.env.example` refreshed with the new variables and key-generation commands

## Database migrations (added)
Alembic is now scaffolded (`backend/alembic.ini`, `backend/migrations/`):
- **0001_initial** — baseline of the schema as it shipped before today (all 13 tables).
- **0002_phase0_security** — the delta: `users.verification_sent_at`, `team_members.status`,
  and the `processed_webhook_events` table.

Verified on SQLite: `upgrade head` → `downgrade base` → re-`upgrade head` all clean, the stamp
path works, and the migrated schema has **zero drift** vs the models. Team `role`/`status` use
portable `native_enum=False` (VARCHAR) columns so no Postgres enum juggling is needed.

Usage:
- Fresh database (RDS): `alembic upgrade head`.
- A DB already created by the old `create_all`: `alembic stamp 0001_initial` then `alembic upgrade head`.
- Production no longer auto-creates tables on boot — migrations are the source of truth (`main.py`).

## Recommended follow-ups (not in this pass)
- Migrate `python-jose` → `pyjwt` (L1) and `passlib` → `bcrypt`/`argon2` directly (L2).
- Refresh-token rotation + revocation list (M5).
- Validate Instagram `media_url` scheme/host (M3).
- Wire Sentry using the new `SENTRY_DSN` setting.
