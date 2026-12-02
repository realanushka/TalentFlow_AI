# TalentFlow AI — Completion Briefing

> A running record of what was built in each phase or week: the files created, what is inside them, and how each phase was verified.
> **This file is updated at the end of every phase or week.** The newest phase goes at the bottom.
>
> **Last updated:** 2026-12-02 (Week 2 status check).

## Progress at a glance

| Phase | Plan steps | Status | Completed on |
|---|---|---|---|
| Phase 0: Project setup | Steps 1–10 | ✅ Done | 2026-11-29 |
| Week 1: Foundation (login, organizations, isolation) | Steps 11–19 | ✅ Done (browser sign-up test pending, see below) | 2026-11-29 |
| Week 2: Recruitment workflow | Steps 20–30 | ✅ Built and tested. Not committed yet; live upload waits for the service key | 2026-11-29 |
| Week 3: AI features | Steps 31–42 | ⏳ Next | — |
| Week 4: Quality & deployment | Steps 43–52 | ⬜ Not started | — |
| Week 5: Beta launch | Steps 53–57 | ⬜ Not started | — |

---

## How to run the project

> Kept up to date as the project grows. Commands are for Windows PowerShell.

### Every time: start the 3 parts

You need **Docker Desktop running** first (wait for "Engine running").

**Terminal 1: database**
```powershell
cd D:\TalentFlow_AI
docker compose up -d db
docker compose ps          # talentflow-db should be "Up (healthy)"
```

**Terminal 2: backend API** (http://localhost:8000)
```powershell
cd D:\TalentFlow_AI\backend
..\venv\Scripts\Activate.ps1
alembic upgrade head       # applies any new migrations; safe to run every time
uvicorn app.main:app --reload
```

**Terminal 3: frontend web app** (http://localhost:3000)
```powershell
cd D:\TalentFlow_AI\frontend
npm run dev
```

Then open **http://localhost:3000**.

| URL | What it is |
|---|---|
| http://localhost:3000 | The web app (landing page → Sign in / Sign up) |
| http://localhost:8000/docs | Swagger: try every API endpoint |
| http://localhost:8000/health | Backend liveness check: `{"status":"ok"}` |

**Stop everything:** press `Ctrl+C` in terminals 2 and 3, then `docker compose stop` (your data is kept).

### Try the app (what works as of Week 2)

**Accounts and team (Week 1)**
1. Go to http://localhost:3000/signup, create an account, and click the link in the verification email.
2. Create your organization. You land on the dashboard as **owner**.
3. Open **Team**, enter a second email address and click **Create invite link**. Copy the link.
4. Open the link in a private/incognito window, sign up with **that same email**, verify it, and click **Accept invitation**.
5. Back in your first window, refresh **Team**: both people are listed. Try changing the role or removing them.

**Recruiting (Week 2)**
6. **Jobs → New job**: fill in the title, skills (press Enter after each one) and description. It's saved as **Draft**. On the job page, click **Open**.
7. **Upload resumes** on the job page: drag in one or more text-based PDFs. Each shows *Queued → Processing → Ready* within a few seconds. *(Needs `SUPABASE_SERVICE_ROLE_KEY` in `backend\.env`.)*
8. Click **View candidate**: you'll see the extracted resume text, a **View PDF** button (a private link that expires in 5 minutes), and the job they applied to.
9. Change the candidate's stage from the dropdown, open **History and notes**, and add a note. Rejecting or withdrawing asks for a reason.
10. **Pipeline**: drag cards between columns. Filter by job.
11. If a teammate moves a candidate, you get a notification (🔔 top right).

### Run the checks

```powershell
# Backend (venv active, inside backend\)
pytest                     # all tests (uses a separate talentflow_test database)
pytest tests/tenancy       # just the organization-isolation suite
ruff check .               # lint
mypy app                   # type check

# Frontend (inside frontend\)
npm run test               # unit tests
npm run lint
npm run typecheck
npm run build              # production build
```

### After changing code

| You changed… | Run |
|---|---|
| A backend model (`app/models/*`) | `alembic revision --autogenerate -m "describe change"` then `alembic upgrade head` |
| A backend endpoint or schema | backend running, then in `frontend\`: `npm run gen:api` (regenerates `lib/api-types.ts`) |
| `requirements.txt` | `pip install -r ..\requirements-dev.txt` (venv active) |
| `package.json` | `npm install` (inside `frontend\`) |

### First-time setup on a new machine

```powershell
git clone <your repo url> TalentFlow_AI
cd TalentFlow_AI
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
copy .env.example backend\.env              # then fill in the Supabase values
docker compose up -d db
cd backend
alembic upgrade head
docker compose exec db psql -U talentflow -c "ALTER ROLE talentflow_app LOGIN PASSWORD 'talentflow_app'"
cd ..\frontend
npm install
# create frontend\.env.local with NEXT_PUBLIC_API_URL, NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY
```

### Common problems

| Problem | Fix |
|---|---|
| `Activate.ps1 cannot be loaded` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then reopen PowerShell |
| `failed to connect to the docker API` | Start Docker Desktop and wait for "Engine running" |
| `connection refused` / `password authentication failed for user "talentflow_app"` | Database not running (`docker compose up -d db`), or the one-time `ALTER ROLE talentflow_app LOGIN …` command hasn't been run on this database |
| Browser shows a **CORS** error | Backend not running, or the frontend URL is missing from `CORS_ORIGINS` in `backend\.env` |
| Login works but pages say "Cannot reach the server" | Backend not running on port 8000 |
| `Another next dev server is already running` | One is already open on port 3000. Use it, or close that terminal first |
| A page returns **500** in dev after running `npm run build` | Stop the dev server (`Ctrl+C`) and start it again |
| Verification email link says "invalid or expired" | Make sure Supabase → Authentication → URL Configuration has Site URL `http://localhost:3000` and redirect `http://localhost:3000/auth/callback` |
| "Continue with Google" shows "provider is not enabled" | Expected until Google is enabled in Supabase → Authentication → Providers |
| Upload says **"File storage is not configured"** | Put the service_role key in `backend\.env` as `SUPABASE_SERVICE_ROLE_KEY=...` and restart the backend |
| Upload says **"File storage is unavailable"** | Check that the `resumes` bucket exists in Supabase Storage and the key is the **service_role/secret** key (not the anon key) |
| Resume stuck on **Queued** | The background worker runs inside the backend. Make sure the backend terminal is running and shows no errors |
| Resume **Failed: scanned PDF** | Expected. That PDF has no text layer (it's an image). OCR is on the roadmap |

---

## Phase 0: Project setup ✅

**Goal:** Every tool installed. The local database, backend, frontend and CI pipeline all start and pass their checks, but there are no product features yet.

### Summary

| Item | Count |
|---|---|
| Files written by hand (by us) | 24 |
| Files generated by tools (Next.js, shadcn, Alembic), then adjusted | 18 |
| Empty package/placeholder files (`__init__.py`, `.gitkeep`) | 17 |
| Backend tests | 1 passing |
| Frontend tests | 1 passing |
| Database migrations | 1 (`0001_enable_pgvector`) |

### What you can do now

- `docker compose up -d db` starts a local PostgreSQL 16 database with `pgvector`.
- `uvicorn app.main:app --reload` (in `backend/`) starts the API at http://localhost:8000. `/health` returns `{"status":"ok"}`, and `/docs` opens Swagger.
- `npm run dev` (in `frontend/`) starts the web app at http://localhost:3000 with the pages `/`, `/login` and `/dashboard`. The last two are placeholders.
- Every push to GitHub runs lint, type checks, migrations, tests and the build automatically.

### Files created

#### Root folder

| File | Lines | What's inside |
|---|---|---|
| `requirements.txt` | 38 | Backend runtime packages, grouped: web (FastAPI, Uvicorn, python-multipart), config (Pydantic, pydantic-settings, email-validator), database (SQLAlchemy async, asyncpg, Alembic, pgvector), auth (PyJWT), HTTP (httpx), PDF (PyMuPDF, pdfplumber), security and monitoring (slowapi, Sentry). The AI provider SDKs are listed but commented out until Week 3. |
| `requirements-dev.txt` | 7 | Includes `requirements.txt`, plus pytest, pytest-asyncio, ruff (linter) and mypy (type checker). |
| `docker-compose.yml` | 20 | One service, `db`: the `pgvector/pgvector:pg16` image, user/password/database all `talentflow`, port 5432, a `pgdata` volume so data survives restarts, and a health check that runs `pg_isready`. |
| `.env.example` | 28 | Template with every environment variable (database, Supabase, LLM, embeddings, limits, CORS, Sentry), plus the frontend variables as comments. Safe to commit because it has no real values. |
| `.gitignore` | 24 | *(already existed)* Keeps `.env`, `venv/`, caches, `node_modules/`, `.next/` and uploads out of Git. |
| `completion_briefing.md` | — | This file. |

#### `docs/`

| File | What changed |
|---|---|
| `docs/architecture.md` | Moved from the root, so the README links work. |
| `docs/execution-plan.md` | Moved from the root. |

#### `backend/`: FastAPI server

| File | Lines | What's inside |
|---|---|---|
| `app/main.py` | 27 | `create_app()` builds the FastAPI app, adds the CORS middleware (allowed origins come from settings) and defines `GET /health`. It exports `app` for uvicorn. |
| `app/core/config.py` | 55 | The `Settings` class (pydantic-settings) reads `backend/.env`. `DATABASE_URL` is **required**, and a clear error appears if it's missing. Supabase, LLM and Sentry are optional for now. It also holds the limits (`MAX_UPLOAD_MB`, `ORG_DAILY_PROCESSING_LIMIT`) and `cors_origins_list`, which splits the comma-separated origins. This is the only file that reads environment variables. |
| `app/core/db.py` | 20 | The async SQLAlchemy `engine` (with `pool_pre_ping`), the `SessionLocal` factory and `get_db()`, which opens one transaction per request: commit on success, rollback on error. Step 14 adds the RLS `SET LOCAL` here. |
| `app/models/base.py` | 49 | `Base` (the declarative base with a naming convention, so constraint names stay stable in migrations), plus three mixins: `UUIDPrimaryKey` (`id`), `Timestamps` (`created_at`, `updated_at`) and `OrgOwned` (an indexed `organization_id` foreign key with cascade delete). |
| `app/models/__init__.py` | 5 | Imports every model so that Alembic autogenerate can find the tables. It holds only `Base` for now. |
| `app/{core,api,api/v1,models,schemas,schemas/ai,repositories,services,ai,storage,workers,workers/tasks}/__init__.py` | 0 | Empty files that turn each folder into a Python package. This is the layered structure from architecture §4. |
| `pyproject.toml` | 20 | Tool settings only (dependencies live in `requirements.txt`): pytest (`asyncio_mode = auto`), ruff (line length 100, rule sets E/F/I/B/UP/ASYNC) and mypy (`strict`). |
| `alembic.ini` | 150 | *(generated)* Alembic configuration. The database URL is intentionally left blank, because `env.py` sets it. |
| `migrations/env.py` | 91 | *(generated, then edited)* Reads `DATABASE_URL` from settings and points `target_metadata` at `Base.metadata`. Runs migrations asynchronously. |
| `migrations/script.py.mako` | 28 | *(generated)* Template for new migration files. |
| `migrations/versions/0001_enable_pgvector.py` | 25 | First migration. It enables the `vector` extension (for embeddings) and `pgcrypto` (for UUIDs and hashing), and has a matching downgrade. |
| `tests/test_health.py` | 10 | An async test that calls `/health` through httpx's ASGI transport and asserts 200 with `{"status":"ok"}`. |
| `.env` | — | **Not committed.** Your local settings, already pointing at the Docker database. |

#### `frontend/`: Next.js 16 web app

| File | Lines | What's inside |
|---|---|---|
| `app/layout.tsx` | 32 | *(generated, then edited)* Root HTML layout: Geist fonts, the title "TalentFlow AI", and every page wrapped in `<Providers>`. |
| `app/providers.tsx` | 18 | A client component that creates one TanStack Query `QueryClient` per browser session (30 s stale time, 1 retry, no refetch on window focus). |
| `app/(marketing)/page.tsx` | 20 | Placeholder landing page at `/`: product name, tagline, the "AI assists, never decides" line, and a **Sign in** link styled as a button. The full landing page comes in Step 49. |
| `app/(auth)/login/page.tsx` | 8 | Placeholder at `/login`. The real Supabase login comes in Step 17. |
| `app/(app)/dashboard/page.tsx` | 8 | Placeholder at `/dashboard`. The real app shell comes in Step 18. |
| `app/globals.css` | 129 | *(generated by Next.js, then shadcn)* Tailwind 4 import and the theme colour variables (light and dark). |
| `lib/env.ts` | 7 | Public settings read from `NEXT_PUBLIC_*` variables: API URL, Supabase URL and anon key. Never holds secrets. |
| `lib/utils.ts` | 1 | *(generated by shadcn)* Re-exports the `cn()` class-name helper. |
| `components/ui/button.tsx` | 57 | *(generated by shadcn)* A Button component built on Base UI, with variants (default, outline, secondary, ghost, destructive, link) and sizes. |
| `components.json` | 25 | *(generated)* shadcn settings: base-nova style, neutral colours, lucide icons, path aliases. |
| `vitest.config.mts` | 16 | Unit-test setup: React plugin, the `@/` path alias, the jsdom browser environment and the test file pattern. |
| `tests/setup.ts` | 1 | Loads the jest-dom matchers (`toBeInTheDocument`, `toHaveAttribute`, and so on). |
| `tests/unit/landing.test.tsx` | 12 | Renders the landing page and checks the heading plus that "Sign in" is a real **link** to `/login`. |
| `package.json` | 49 | Dependencies (Next 16, React 19, Supabase JS, TanStack Query) and scripts: `dev`, `build`, `lint`, `typecheck`, `test`, `test:watch`, `test:e2e`, `format`, `gen:api`. |
| `tsconfig.json`, `next.config.ts`, `eslint.config.mjs` | 34 / 17 / 18 | *(generated)* TypeScript, Next.js and ESLint configuration. |
| `AGENTS.md` | 9 | *(generated by Next.js)* A note that Next 16 has breaking changes. Keep it committed. |
| `hooks/`, `services/`, `tests/e2e/` | — | Empty folders (each holds a `.gitkeep`) for upcoming steps. |
| `.env.local` | — | **Not committed.** `NEXT_PUBLIC_API_URL` is set, and the Supabase values are blank until you fill them in. |

#### `.github/`

| File | Lines | What's inside |
|---|---|---|
| `.github/workflows/ci.yml` | 73 | Runs on every push to `main` and on every pull request. **Backend job:** Python 3.12, starts a pgvector Postgres service, installs `requirements-dev.txt`, then runs `ruff`, `mypy`, `alembic upgrade head` and `pytest`. **Frontend job:** Node 22, `npm ci`, then `lint`, `typecheck`, `test` and `build`. |

### How it was verified

| Check | Result |
|---|---|
| `docker compose ps` | `talentflow-db` is up (healthy) |
| `alembic upgrade head`, then `\dx` | `vector 0.8.7` and `pgcrypto` installed |
| `GET /health` and `/docs` | `{"status":"ok"}`, 200 |
| Backend `ruff` / `mypy` / `pytest` | all pass, 1 test |
| Missing `DATABASE_URL` | clear "Field required" error |
| Frontend `lint` / `typecheck` / `test` / `build` | all pass, 1 test |
| `GET /`, `/login`, `/dashboard` | all 200 |

### Decisions and issues fixed

- **Dependencies live in `requirements.txt` at the root** (your choice), not in `pyproject.toml` in `backend/`. The virtual environment is `venv/` at the root.
- **Local Docker Postgres for development.** The Supabase database is used only in production (Week 4). The Supabase pooler URLs need rewriting to `postgresql+asyncpg://` and the session pooler (port 5432) before use.
- **`@types/node` bumped to v22** to fix a peer-dependency conflict with vitest 5. This matches your Node 22.
- **Accessibility fix:** the unit test caught "Sign in" being announced as a button. It's now a real link styled as a button.
- **`sentry-sdk[fastapi]` changed to `sentry-sdk`**, because the extra no longer exists and the integration is built in.
- **Next.js 16 changes to keep in mind:** `middleware.ts` is renamed `proxy.ts`, page `params` are async, `next lint` is removed (we call `eslint` directly) and Turbopack is the default.

### Open items before Week 1

- [x] Fill `SUPABASE_URL` and `SUPABASE_JWKS_URL` into `backend/.env` (needed for Step 12).
- [x] Fill `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY` into `frontend/.env.local` (needed for Step 17). Checked: one line had the key instead of the URL, and some lines had stray spaces. Both fixed.
- [x] Commit and push the frontend and CI files (commit `db93d68`). Still to confirm: the GitHub Actions run is green.

---

## Week 1: Foundation (login, organizations, data isolation) ✅

**Goal:** A user can sign up, create or join an organization, and only ever see that organization's data.

### Summary

| Item | Count |
|---|---|
| New files | 66 (38 backend, 28 frontend) |
| Modified files | 9 |
| Database tables added | 5: `users`, `organizations`, `memberships`, `invitations`, `audit_logs` |
| Migrations added | 2 (`0002_identity_tables`, `0003_rls_and_app_role`) |
| API endpoints added | 12 |
| Backend tests | 57 passing (was 1) |
| Frontend tests | 13 passing (was 1) |
| New web pages | 9 |

### What you can do now

- Sign up, verify your email, log in, log out, and reset a forgotten password (Supabase Auth).
- Create an organization. You become its **owner** and land on the dashboard.
- Invite a teammate from **Team**. You get a single-use link valid for 7 days, which you send yourself because there is no email provider yet. The teammate opens it, signs in, and joins with the role you picked.
- Change roles and remove members. Switch between organizations from the top bar.
- Every sensitive action (organization created, invite created/accepted/revoked, role changed, member removed) is written to the audit log.

### How a request is protected (three layers)

```text
Browser ──Bearer JWT + X-Org-Id──► FastAPI
  1. security.py     JWT signature/expiry/audience/issuer checked against Supabase's public keys → 401 if bad
  2. deps.py         membership lookup for (user, X-Org-Id) → 404 if not a member (never reveals the org exists)
                     role → permission check → 403 if not allowed
  3. PostgreSQL RLS  app connects as `talentflow_app` (cannot bypass RLS);
                     SET LOCAL app.org_id → the database itself hides other orgs' rows
```

### API endpoints (all under `/api/v1`)

| Method | Path | Who | What |
|---|---|---|---|
| GET | `/me` | signed in | Your profile plus every organization and role you have |
| POST | `/organizations` | signed in | Create an organization (you become owner) |
| GET | `/organizations/current` | any member | The active organization |
| PATCH | `/organizations/current` | owner | Rename it |
| GET | `/organizations/members` | any member | Member list |
| PATCH | `/organizations/members/{user_id}` | owner/admin | Change a role |
| DELETE | `/organizations/members/{user_id}` | owner/admin | Remove a member |
| POST | `/organizations/invitations` | owner/admin | Create an invite, returns `accept_url` once |
| GET | `/organizations/invitations` | owner/admin | Pending invitations |
| DELETE | `/organizations/invitations/{id}` | owner/admin | Revoke an invitation |
| GET | `/invitations/{token}` | signed in | Preview (organization name, role, expiry) |
| POST | `/invitations/{token}/accept` | signed in (matching email) | Join the organization |

### Files created and changed

#### Backend: database (Step 11 and Step 14)

| File | Lines | What's inside |
|---|---|---|
| `app/models/enums.py` | 10 | `Role` enum: owner, admin, recruiter, viewer. |
| `app/models/user.py` | 18 | `User`: `id` (the same id as in Supabase), `email` (unique), `full_name`, timestamps. Global, so it has no `organization_id`. |
| `app/models/organization.py` | 62 | `Organization` (name, unique slug), `Membership` (user, org and role, unique per org+user) and `Invitation` (lowercase email, role, **sha256 hash** of the token, expiry, accepted/revoked times, who invited). A partial unique index allows only one pending invitation per email per organization. |
| `app/models/audit_log.py` | 31 | `AuditLog`: actor, action (for example `member.role_changed`), entity type/id, JSON metadata (never PII), IP and time. Append-only. |
| `app/models/__init__.py` | 8 | *(modified)* Imports every model so Alembic can see them. |
| `migrations/versions/0002_identity_tables.py` | 108 | Creates the 5 tables with foreign keys, indexes, unique constraints and role check constraints. |
| `migrations/versions/0003_rls_and_app_role.py` | 134 | Creates the **`talentflow_app`** role (not a superuser, cannot bypass RLS), grants it CRUD (audit_logs: insert and read only), and adds the helper SQL functions `app_current_org()`, `app_current_user()` and `app_current_email()`. Turns on **RLS (enabled and forced)** for organizations, memberships, invitations and audit_logs, and creates a `tenant_isolation` policy on each. Future tables get grants automatically, but must add their own policy. |
| `migrations/env.py` | 94 | *(modified)* Uses `MIGRATIONS_DATABASE_URL` (the owner account), and no longer disables app loggers. |

#### Backend: core infrastructure (Steps 12, 13 and 16)

| File | Lines | What's inside |
|---|---|---|
| `app/core/config.py` | 70 | *(modified)* Adds `MIGRATIONS_DATABASE_URL`, `FRONTEND_URL`, `INVITE_EXPIRY_DAYS`, plus the helpers `migrations_database_url` and `supabase_issuer`. |
| `app/core/db.py` | 43 | *(modified)* Adds `set_rls_user()` (sets `app.user_id` and `app.user_email`) and `set_rls_org()` (sets `app.org_id`), both lasting one transaction. Tests use a NullPool. |
| `app/core/security.py` | 75 | `verify_token()`: fetches and caches Supabase's public keys (JWKS), checks the ES256/RS256 signature, expiry, audience `authenticated` and issuer, and returns `AuthUser(id, email)`. Clear 401 codes: `missing_token`, `invalid_token`, `token_expired`. |
| `app/core/tenancy.py` | 13 | `TenantContext(user_id, org_id, role)`, the "who, where, what role" object every service receives. |
| `app/core/permissions.py` | 49 | 11 permissions (`jobs:write`, `members:manage`, `audit:read`, …) and the role → permission map from architecture §6.3. Each role includes everything the role below it has. |
| `app/core/errors.py` | 116 | Error classes (`BadRequest` 400, `Unauthorized` 401, `Forbidden` 403, `NotFound` 404, `Conflict` 409, `Gone` 410) and handlers. **Every** error, including validation and unexpected crashes, becomes `application/problem+json` with `type`, `title`, `status` and a stable `code`. Validation errors never echo what was submitted. |
| `app/core/logging.py` | 120 | One JSON log line per event. Scrubs emails, phone numbers (10–15 digits, so dates are kept), JWTs, Bearer tokens and Supabase keys, and drops fields named `email`, `token`, `password` and similar. A middleware adds `X-Request-ID` to every response and logs method, **route template** (never the raw URL, which could contain an invite token), status and duration. |
| `app/main.py` | 62 | *(modified)* Wires logging, error handlers, the request-ID middleware, a tighter CORS header list, Sentry (only if `SENTRY_DSN` is set, with user info, bodies, SQL data and local variables switched off) and the `/api/v1` router. |

#### Backend: data access, business logic and routes (Steps 13 and 15)

| File | Lines | What's inside |
|---|---|---|
| `app/repositories/base.py` | 58 | `TenantScopedRepository`: `scoped()`, `get()`, `list()`, `count()`, `add()` and `delete()`, which **always** filter by the caller's org. `add()` throws away any client-supplied `organization_id`. |
| `app/repositories/users.py` | 34 | Get a user, and an upsert (insert on first login, update email if it changed in Supabase). |
| `app/repositories/organizations.py` | 91 | `MembershipLookup` (the lookups needed before an org is chosen: membership check, the user's orgs, invitation by token hash), plus `MembershipRepository`, `InvitationRepository` and `OrganizationRepository`. |
| `app/repositories/audit.py` | 15 | Audit inserts and reads. `delete()` is blocked. |
| `app/services/audit/service.py` | 44 | `record()` writes an audit event. `strip_pii()` drops metadata keys that look personal (email, name, phone, token, …). |
| `app/services/organizations/service.py` | 123 | Create an organization plus its owner membership in one transaction (random slug suffix, retried on collision), rename, list members, change role, remove member. Rules: only owners can create, change or remove owners, and an org can never lose its last owner. |
| `app/services/organizations/invitations.py` | 114 | Invitations: a 32-byte random token, **only the sha256 stored**, 7-day expiry, no duplicate pending invites, no inviting existing members. Accepting requires the signed-in email to match, the invitation to be unused, unrevoked and unexpired, and it works only once. |
| `app/schemas/organization.py` | 76 | Request/response shapes: `OrganizationCreate` (whitespace-normalised name), `MemberRead`, `RoleUpdate`, `InvitationCreate` (lowercased email), `InvitationCreated` (with the one-time `accept_url`), `InvitationPreview`. |
| `app/schemas/user.py` | 21 | `MeResponse` and `MembershipSummary`. |
| `app/schemas/common.py` | 16 | `Problem`, the error body shape shown in Swagger. |
| `app/api/deps.py` | 73 | `get_current_user` (verify the JWT, set the RLS user, create the local user on first login), `get_tenant_context` (`X-Org-Id` → membership lookup → **404 if not a member** → set the RLS org) and `require_permission()` (403). |
| `app/api/v1/me.py` | 32 | `GET /me`. |
| `app/api/v1/organizations.py` | 96 | The 9 organization, member and invitation endpoints above. |
| `app/api/v1/invitations.py` | 25 | Invitee side: preview and accept. |
| `app/api/v1/router.py` | 10 | Combines the route modules, mounted at `/api/v1`. |

#### Backend: tests (Step 19)

| File | Lines | What's inside |
|---|---|---|
| `tests/conftest.py` | 207 | Creates a **separate `talentflow_test` database**, runs migrations, and connects the app as `talentflow_app`. Replaces Supabase with a locally generated ES256 key (`make_token()`). Provides `user_a`/`user_b`/`org_a`/`org_b` fixtures plus `create_org()`, `add_member()` and `owner_sql()` helpers, and truncates the tables after every test. |
| `tests/unit/test_permissions.py` | 32 | Role/permission matrix (11 cases) and the "each role includes the one below" check. |
| `tests/unit/test_logging.py` | 46 | Email/phone/token scrubbing, dates kept, sensitive fields redacted, audit PII stripping, slug format. |
| `tests/integration/test_auth.py` | 59 | `/me`: 401 for no token, garbage, expired, wrong audience, wrong issuer or wrong key; first login creates the user; email changes sync. |
| `tests/integration/test_organizations.py` | 246 | Creator becomes owner (audited). Member 200, non-member 404, missing header 400, viewer write 403. Full invitation flow (hash stored, preview, accept, single-use), someone else's invite 404, expired 410, duplicate/member 409, revoked unusable. Role rules (admin vs owner, last owner, removal revokes access). Problem+json shape. |
| `tests/tenancy/test_cross_org_access.py` | 100 | **The key suite.** For every organization endpoint: user A sending Org B's id → 404, and user A using Org B's member/invitation ids inside Org A → 404. Org B unchanged after all the attacks, and `/me` lists only your own orgs. New endpoints must be added to its `ENDPOINTS` list. |
| `tests/tenancy/test_rls.py` | 100 | Talks to PostgreSQL **directly as `talentflow_app` with no app filters** (a simulated buggy query): the role isn't privileged, unfiltered `SELECT` only sees the current org, no org selected means nothing visible, inserting into another org is blocked, and audit logs can't be updated or deleted. |
| `tests/integration/test_health.py` | 10 | *(moved from `tests/`)* |

#### Frontend: auth pages (Step 17)

| File | Lines | What's inside |
|---|---|---|
| `lib/supabase.ts` | 39 | `getSupabase()` (created lazily, so builds work without keys, using PKCE), `authCallbackUrl()`, and `safeNext()`, which only allows same-site redirects and blocks open redirects. |
| `hooks/use-session.ts` | 30 | `useSession()`: the current Supabase session, updated live on login, logout and refresh. |
| `components/auth/auth-card.tsx` | 43 | Card layout for auth screens, plus `FormMessage` (error/success with the right ARIA role). |
| `components/auth/field.tsx` | 14 | Label + input pair. |
| `app/(auth)/layout.tsx` | 12 | Centered layout with the logo. |
| `app/(auth)/login/page.tsx` | 88 | *(replaced the placeholder)* Email/password sign-in, "Continue with Google", forgot-password link, and a redirect back to `?next=`. |
| `app/(auth)/signup/page.tsx` | 101 | Sign-up with password confirmation (8+ characters), then "check your email". |
| `app/(auth)/forgot-password/page.tsx` | 61 | Sends a reset email. Shows the same message whether or not the account exists. |
| `app/(auth)/reset-password/page.tsx` | 65 | Sets a new password (reached through the email link), or "link expired". |
| `app/auth/callback/page.tsx` | 65 | Where Supabase sends users back: exchanges the one-time code for a session, then redirects safely. |
| `app/invite/[token]/page.tsx` | 110 | Asks you to sign in if needed, previews "Join {org} as {role}", accepts, and handles the wrong account, expired and used cases. |

#### Frontend: app shell and organizations (Step 18)

| File | Lines | What's inside |
|---|---|---|
| `lib/api-client.ts` | 74 | `api()` attaches `Authorization: Bearer <JWT>` and `X-Org-Id` to every request and turns problem+json into `ApiError(status, code, title, detail)`. Also `errorMessage()` and the network-error message. |
| `lib/org-context.tsx` | 70 | `OrgProvider` / `useOrg()`: loads `/me`, picks the active org (the stored choice is only used if you really are a member), and `switchOrg()` clears cached data. |
| `lib/api-types.ts` | 1270 | **Generated** from the backend's OpenAPI schema (`npm run gen:api`). Never edit by hand. |
| `services/types.ts` | 13 | Friendly names for the generated types (`Me`, `Member`, `Role`, …). |
| `services/organizations.ts` | 42 | One typed function per endpoint (`getMe`, `createOrganization`, `createInvitation`, `acceptInvitation`, …). |
| `app/(app)/layout.tsx` | 62 | Guards every app page: no session → `/login?next=…`; no organization → `/onboarding`; otherwise the sidebar + top bar shell. Shows loading and error-with-retry states. |
| `app/(app)/onboarding/page.tsx` | 66 | Create your first (or another) organization. |
| `app/(app)/dashboard/page.tsx` | 52 | *(replaced the placeholder)* Org name, your role, and what's coming in Weeks 2–3. |
| `app/(app)/settings/team/page.tsx` | 226 | Team page: invite form (shows the link once, with a copy button), member list with role dropdowns and remove, pending invitations with revoke. Controls appear only for roles that may use them. |
| `components/layout/sidebar.tsx` / `nav.ts` | 48 / 10 | Sidebar. Features not built yet show "soon". |
| `components/layout/topbar.tsx` | 34 | Org switcher, your email, sign out (also clears cached data). |
| `components/layout/org-switcher.tsx` | 37 | Dropdown of your organizations, a role badge, and a "New org" link. |
| `components/layout/states.tsx` | 25 | `FullPageMessage` and `ErrorState` (message plus "Try again"). |
| `components/ui/card.tsx`, `input.tsx`, `label.tsx` | 102 / 19 / 19 | *(generated by shadcn)* UI building blocks. |
| `tests/unit/safe-next.test.ts` | 17 | Open-redirect guard: 7 cases. |
| `tests/unit/api-client.test.ts` | 84 | Token and org headers sent, opting out of the org header, problem+json → `ApiError`, network error, 204. |

#### Root

| File | What changed |
|---|---|
| `.env.example` / `backend/.env` | `DATABASE_URL` now uses `talentflow_app`. Added `MIGRATIONS_DATABASE_URL` (owner) and `FRONTEND_URL`. |
| `README.md` | New environment variables, the `requirements-dev.txt` install, the one-time `ALTER ROLE talentflow_app LOGIN …` command, and the separate test database. |

### How it was verified

| Check | Result |
|---|---|
| Backend `pytest` | **57 passed** (unit, integration, tenancy, RLS) |
| Backend `ruff` / `mypy --strict` | clean |
| Migrations `downgrade 0001` → `upgrade head` | clean round trip |
| **Mutation test:** membership check deliberately removed | 4 tenancy tests **failed** (the suite catches it). The other 14 attacks were still blocked by PostgreSQL RLS (defence in depth), then the file was restored. |
| Live backend: `/api/v1/me` with no token | 401 `application/problem+json`, `X-Request-ID` header |
| Live backend: forged token against the **real** Supabase JWKS | 401 `invalid_token` |
| CORS preflight from `http://localhost:3000` | allowed |
| Frontend `lint` / `typecheck` / `test` / `build` | clean, **13 tests passed**, 13 routes built |
| Every page on the production build | 200 |
| Week 1 exit criterion: "User of Org A gets 404 on every Org B resource (automated)" | ✅ `tests/tenancy/test_cross_org_access.py` |
| Week 1 exit criterion: "RLS blocks cross-org rows even with a buggy query" | ✅ `tests/tenancy/test_rls.py` |
| Week 1 exit criteria: register/verify/login/reset, and invite a teammate in the browser | ⏳ **Needs your manual test** (real emails). See below. |

### Decisions and issues fixed

- **Two database accounts.** The app uses `talentflow_app`, which can't bypass RLS. Alembic uses the owner. Locally, the one-time `ALTER ROLE talentflow_app LOGIN PASSWORD 'talentflow_app'` command enables the app account (already done on your machine). On Supabase this will need a strong password in Week 4.
- **RLS policy design.** Memberships are visible for the active org **or** your own rows, so `/me` and the membership check work before an org is chosen. Invitations are visible to the active org **or** the invited email, so invitees can accept. `users` has no RLS (global table).
- **404, not 403, for other organizations**, so attackers can't tell which organization ids exist.
- **Invite links are shown once**, because there's no email provider yet. Only a hash is stored, so a database leak can't be used to join.
- **Separate `talentflow_test` database**, so running tests never wipes your dev data.
- asyncpg can't run several SQL statements in one call, so the RLS migration was split into single statements. The migration is transactional, so nothing was half-applied.
- **Sentry 3** renamed `send_default_pii` to `data_collection`. User info, request bodies, SQL data and local variables are now off.
- The phone-number scrubber was tightened so it no longer redacts dates like `2026-11-29`.
- **Next.js 16 Cache Components** require `<Suspense>` around URL hooks (`useSearchParams`, `useParams`). Added to the login, signup, callback and invite pages.
- Repeated the "link styled as a button" accessibility fix on the reset-password page.
- **Deployment note for Week 4:** `/invite/[token]` is a dynamic route, so a pure *static* site on Render won't serve it. Either deploy the frontend as a Node web service, or switch invite links to `/invite?token=…`. To decide in Step 50.

### Open items

- [ ] **Manual browser test (your turn):** sign up → verify email → log in → create an org → Team → create an invite link → open it in a private window → sign up as the invited email → accept → both members appear. Also try "Forgot password".
- [ ] **Restart your frontend dev server.** The one running since before this week (PID 13384) has a crashed internal worker, which made `/invite/...` return 500 in dev. The production build serves it fine.
- [ ] Optional: enable Google sign-in in Supabase (Authentication → Providers → Google) if you want that button to work. Otherwise it shows "provider is not enabled".
- [x] Commit and push (commit `a3e47dd`). Still to confirm: GitHub Actions is green.

---

## Week 2: Recruitment workflow ✅

**Goal:** Recruiters create jobs, upload resumes, see the extracted text, and move candidates through a pipeline.

### Summary

| Item | Count |
|---|---|
| New files | 86 (61 backend, 25 frontend) |
| Modified files | 24 (some only reformatted by `ruff format`) |
| Database tables added | 10: `jobs`, `job_skills`, `candidates`, `candidate_skills`, `documents`, `applications`, `stage_history`, `notes`, `processing_jobs`, `notifications` |
| Migrations added | 1 (`0004_recruitment_tables`, with RLS on all 10 tables and the worker's claim function) |
| API endpoints added | 27 (39 in total) |
| Backend tests | **166 passing** (was 57) |
| Frontend tests | **20 passing** (was 13) |
| New web pages | 8 |

### What you can do now

- **Jobs:** create, edit, open / pause / close / re-open, archive and restore, with required and preferred skills. Search by title, department or location, and filter by status.
- **Resume upload:** drag-and-drop PDFs onto a job, or upload to the talent pool without one. Each file is checked (real PDF, ≤ 10 MB, ≤ 20 pages, not password-protected), stored **privately** under your organization's folder, and the same file uploaded twice is **reused, not re-processed**.
- **Background text extraction:** a worker inside the backend turns each PDF into clean text within seconds. Status updates live: *Queued → Processing → Ready* (or a clear failure, e.g. "scanned PDF").
- **Candidates:** a searchable list (name, email, skill or file name), a profile with the extracted text, a **View PDF** button (a private link that expires in 5 minutes, logged in the audit trail), contact editing, and "Add to job".
- **Pipeline:** Applied → Screening → Shortlisted → Interview → Offer → Hired, plus Rejected / Withdrawn (a reason is required). A kanban board with drag-and-drop, a full **history** (who, when, why), and **notes** per application.
- **Safe concurrent edits:** if two recruiters move the same candidate at once, the second gets "moved by someone else, refresh" instead of silently overwriting.
- **Notifications** (🔔): teammates are told about new applications, stage changes and new members joining.

### How a resume flows through the system

```text
Browser ── drag PDF ──► POST /documents/upload
  1. validation.py   extension .pdf, starts with %PDF-, ≤ 10 MB, ≤ 20 pages, not encrypted → else 413/422
  2. sha256 dedupe   same file already in THIS org? reuse it (no new storage, no new processing)
  3. DB rows         candidate + document (status "uploaded") [+ application if a job was chosen]
  4. storage         org/{org}/candidates/{candidate}/{document}.pdf in the private bucket
  5. queue           processing_jobs row "parse_document"  ──►  202 Accepted
                                    │
worker loop (inside the API process, every 2 s):
  claim_processing_job()  ← the only cross-org step; a narrow SECURITY DEFINER function
  set RLS org = the job's org  → status "processing" (committed, so the UI sees it)
  download PDF → PyMuPDF (fallback pdfplumber) → normalize → status "parsed"
  ├─ scanned PDF → "failed: no_text_layer" (no retries: they wouldn't help)
  └─ other error → retry after 10 s, 20 s… then "failed" (only the error *type* is stored, never its message)
Browser polls GET /documents/{id}/status every 2 s until Ready/Failed
```

### API endpoints added (all under `/api/v1`)

| Method | Path | Who | What |
|---|---|---|---|
| GET / POST | `/jobs` | viewer / recruiter | List (search, status, archived) / create (draft) |
| GET / PATCH | `/jobs/{id}` | viewer / recruiter | Detail / update (only the fields you send) |
| PATCH | `/jobs/{id}/status` | recruiter | draft → open → paused ⇄ open → closed (re-openable) |
| POST | `/jobs/{id}/archive`, `/jobs/{id}/restore` | recruiter | Hide / un-hide a job |
| GET / POST | `/candidates` | viewer / recruiter | Search (name, email, skill, file name; job; stage) / create manually |
| GET / PATCH | `/candidates/{id}` | viewer / recruiter | Profile (documents, applications, extracted text) / edit contact |
| POST | `/documents/upload` | recruiter | Multipart upload (+ optional `job_id`). Returns **202** |
| GET | `/documents/{id}/status` | viewer | Processing status (polled by the UI) |
| GET | `/documents/{id}/url` | viewer | Private PDF link, valid ≤ 5 minutes (audited) |
| GET / POST | `/applications` | viewer / recruiter | List (by job, candidate, stage) / link candidate ↔ job |
| GET | `/applications/{id}` | viewer | One application |
| PATCH | `/applications/{id}/stage` | recruiter | Move stage. Needs `expected_stage` (409 if it changed), and a reason for reject/withdraw |
| GET | `/applications/{id}/history` | viewer | Stage timeline (who, when, why) |
| GET | `/pipeline/board` | viewer | Kanban columns (optional `job_id`) |
| GET / POST | `/applications/{id}/notes` | viewer / recruiter | Notes |
| PATCH / DELETE | `/notes/{id}` | author (delete: author or admin) | Edit / delete a note |
| GET | `/notifications` | any member | Your notifications + unread count |
| POST | `/notifications/{id}/read`, `/notifications/read-all` | any member | Mark read |

### Files created and changed

#### Backend: database (Step 20)

| File | Lines | What's inside |
|---|---|---|
| `app/models/enums.py` | 55 | *(modified)* Added `JobStatus`, `EmploymentType`, `PipelineStage` (8 stages), `DocumentStatus`, `ProcessingStatus`, `SkillSource`. |
| `app/models/types.py` | 17 | `str_enum()`: stores an enum as VARCHAR + CHECK constraint (easy to extend later). |
| `app/models/job.py` | 55 | `Job` (title, department, location, type, experience min/max, description, status, archived_at, created_by) and `JobSkill` (display name, normalized name, required or preferred, unique per job). |
| `app/models/candidate.py` | 60 | `Candidate` (name, email, phone, plus `profile_json` / `profile_verified_json` / `extraction_meta` for Week 3 AI). Unique **case-insensitive email per organization**. `CandidateSkill` (with source and evidence) for Week 3. |
| `app/models/document.py` | 41 | `Document`: storage path, original file name, size, page count, **sha256 (unique per org)**, status, error code, extracted text, parser version. |
| `app/models/application.py` | 77 | `Application` (job ↔ candidate, unique pair, current stage, when it changed), `StageHistory` (from, to, who, reason, when) and `Note`. |
| `app/models/processing_job.py` | 35 | The background queue: type, payload, status, attempts / max attempts, run-after time, lock time, last error (short code only). |
| `app/models/notification.py` | 32 | Per-user notification: type, message, ids-only payload, read time. |
| `app/models/base.py` | 51 | *(modified)* `eager_defaults`: server-set timestamps come back immediately (fixes an async lazy-load crash). |
| `migrations/versions/0004_recruitment_tables.py` | 300 | Creates the 10 tables with keys, indexes and constraints. **RLS enabled + forced + `tenant_isolation` policy on every one.** Adds `claim_processing_job()`: a `SECURITY DEFINER` function that atomically claims the next due job from any organization (`FOR UPDATE SKIP LOCKED`, and it also recovers jobs whose worker died more than 15 minutes ago). Only `talentflow_app` may run it. |

#### Backend: storage, upload and text extraction (Steps 23, 24, 26)

| File | Lines | What's inside |
|---|---|---|
| `app/storage/base.py` | 23 | `StorageClient` protocol (upload, download, delete, signed_url) and `StorageError` / `StorageNotConfigured`. |
| `app/storage/supabase_storage.py` | 72 | Supabase Storage over its REST API with the server-only key (supports both legacy JWT keys and new `sb_secret_` keys). Errors report the HTTP status only. |
| `app/storage/memory.py` | 28 | In-memory storage used by tests. |
| `app/storage/factory.py` | 25 | `get_storage()`: builds the Supabase client from settings (clear 503 if the key is missing). Tests swap it with `set_storage()`. |
| `app/storage/paths.py` | 7 | `org/{org_id}/candidates/{candidate_id}/{document_id}.pdf`. |
| `app/services/documents/validation.py` | 77 | `validate_pdf()`: `.pdf` only, `%PDF-` magic bytes (a renamed `.exe` is caught), empty, size ≤ `MAX_UPLOAD_MB` (413), opens with PyMuPDF (damaged → `invalid_pdf`), password-protected → rejected, page cap, sha256. `clean_filename()` strips folders and control characters. |
| `app/services/documents/service.py` | 117 | Upload flow: validate → check the job → **dedupe by sha256** → create candidate + document → store the file → queue `parse_document` → audit → create the application if a job was chosen. Also the signed-URL lookup (tenant-scoped first, then audited). |
| `app/ai/extraction/pdf_text.py` | 61 | `extract_text()`: PyMuPDF first, pdfplumber as fallback. Fewer than 30 characters → `NoTextLayer` (scan); both libraries crash → `UnreadablePdf`. |
| `app/ai/extraction/normalize.py` | 23 | Cleans text: unicode (ligatures), control characters, mid-word hyphen breaks, all bullet styles → "- ", spaces and blank lines. |
| `app/api/v1/documents.py` | 68 | Upload (reads at most limit+1 bytes into memory), status, signed URL. |

#### Backend: background worker (Step 25)

| File | Lines | What's inside |
|---|---|---|
| `app/repositories/processing_jobs.py` | 55 | `enqueue()`, `mark_done()`, `mark_retry_or_failed()` (backoff or final failure) and `claim_next()` (calls the database function). |
| `app/workers/runner.py` | 119 | `run_once()`: claim → switch to that job's organization → `on_start` (committed) → `run` → done / retry / fail, each outcome in a fresh transaction. `retry_delay()`: 10 s, 20 s, 40 s. `Worker` class: the loop that never dies on errors, with a clean stop. |
| `app/workers/tasks/base.py` | 29 | `TaskSpec` (run, on_start, on_failure) and `PermanentTaskError` (fail now, no retries). |
| `app/workers/tasks/parse_document.py` | 65 | Week 2 stage of the resume pipeline: status "processing" → download → extract (in a thread, so the API stays responsive) → normalize → save text, page count and parser version → "parsed". On failure: document "failed" with the code. |
| `app/workers/tasks/__init__.py` | 8 | *(modified)* Task registry: `parse_document`. |
| `app/core/tenancy.py` | 19 | *(modified)* `user_id` can be `None`, plus `system_context(org_id)` for the worker. |
| `app/main.py` | 79 | *(modified)* Starts the worker when the API starts and stops it cleanly on shutdown. |
| `app/core/config.py` | 77 | *(modified)* `MAX_PDF_PAGES`, `SIGNED_URL_TTL_SECONDS`, `WORKER_ENABLED`, `WORKER_POLL_SECONDS`, `WORKER_RETRY_BASE_SECONDS`. |

#### Backend: jobs, candidates, pipeline, notes, notifications (Steps 21, 27, 28)

| File | Lines | What's inside |
|---|---|---|
| `app/repositories/jobs.py` | 59 | Job search with applicant counts (one query). `like_pattern()` escapes `%` and `_` so user input is searched literally. |
| `app/repositories/candidates.py` | 110 | Candidate search (name, email, **skill**, **file name**; job; stage), find by email, skills, and batch-loaded "latest document" and application counts (no N+1 queries). |
| `app/repositories/documents.py` | 33 | Find by sha256, documents for a candidate, latest document for many candidates in one query. |
| `app/repositories/applications.py` | 96 | Applications joined with candidate + job (each filtered by org), search, history with actor, notes with author. |
| `app/repositories/notifications.py` | 45 | Your notifications, unread count, mark read. |
| `app/services/jobs/service.py` | 170 | Create/update (only sent fields), **skill sync** (first spelling wins, required beats preferred, rows updated in place), experience-range check, **status lifecycle** rules, archive/restore. All audited. |
| `app/services/matching/skills.py` | 15 | `clean_skill()` / `normalize_skill()`. Week 3 adds the synonym map. |
| `app/services/candidates/service.py` | 113 | `display_name()` (name → file name → "Unnamed"), profile detail, create/update with **email dedupe**. The audit records *which fields* changed, never the values. |
| `app/services/pipeline/transitions.py` | 42 | The stage rules: active stages move freely, any active → rejected/withdrawn (reason required), closed → re-open, **hired is final**. |
| `app/services/pipeline/service.py` | 176 | Create an application (+ history + audit + notification), **move stage with the `expected_stage` lock**, history, board. The free-text reason is kept out of the audit log. |
| `app/services/pipeline/notes.py` | 60 | Notes: authors edit their own; delete = author or admin/owner. |
| `app/services/notifications/service.py` | 33 | `notify_members()`: everyone in the org except the person who acted. |
| `app/services/organizations/invitations.py` | 126 | *(modified)* "X joined as recruiter" notification when an invite is accepted. |
| `app/schemas/job.py`, `candidate.py`, `application.py` | 92 / 99 / 94 | Request/response shapes, with validation (lengths, experience 0–60, min ≤ max, up to 50 skills, emails lowercased). |
| `app/api/v1/jobs.py`, `candidates.py`, `applications.py`, `notifications.py` | 104 / 117 / 199 / 58 | The routes in the table above. Skills are returned alphabetically. |
| `app/api/v1/router.py` | 24 | *(modified)* Registers the new route modules. |

#### Backend: tests (Step 30)

| File | Lines | What's inside |
|---|---|---|
| `tests/factories.py` | 95 | `make_pdf()` (a real text PDF generated in memory), `make_scanned_pdf()`, and helpers for jobs, uploads, candidates and applications. All synthetic. |
| `tests/conftest.py` | 221 | *(modified)* In-memory storage per test, worker loop off (tests call `run_once()`), zero retry delay. |
| `tests/unit/test_upload_validation.py` | 66 | Valid PDF; wrong extension, renamed `.exe`, empty, damaged; too large; too many pages; same file = same hash; filename cleaning. |
| `tests/unit/test_pdf_text.py` | 44 | Extraction, scanned → `NoTextLayer`, garbage → `UnreadablePdf`, normalization. |
| `tests/unit/test_transitions.py` | 52 | 7 allowed and 5 forbidden stage moves, the reason rule, the job status lifecycle. |
| `tests/integration/test_jobs_api.py` | 114 | Create (skill dedupe), partial update, invalid range, status lifecycle, archive/restore, search (`%` treated literally), viewer read-only. |
| `tests/integration/test_documents_flow.py` | 181 | **Upload → org-prefixed storage → worker → parsed**; duplicates reused; duplicate to a second job adds an application; rejections store nothing; 413; scanned → failed with no retries; **retry ×3 then failed, with the PII message not stored**; backoff 10/20/40; signed URL ≤ 300 s and audited; one worker, two orgs. |
| `tests/integration/test_candidates_api.py` | 82 | Email dedupe (allowed across orgs), search by name/email/file/job/stage, update + audit without values, 404. |
| `tests/integration/test_pipeline_api.py` | 206 | Every stage in order + history who/when + hired is final + audit count; `expected_stage` → 409; reason required, re-open, reason kept out of audit; duplicate application; board; notifications (others only, mark read, can't mark someone else's); note author rules; viewer can't move. |
| `tests/tenancy/test_cross_org_access.py` | 202 | *(extended)* Now **34 endpoints**, including bodies carrying Org B ids, upload into Org B / to Org B's job, the same file in two orgs not shared, and Org B unchanged after all attacks. |
| `tests/tenancy/test_rls.py` | 126 | *(extended)* **Guard rail: any table with `organization_id` but without RLS fails the test**, and the queue stays hidden without an org. |

#### Frontend (Steps 22 and 29)

| File | Lines | What's inside |
|---|---|---|
| `app/(app)/jobs/page.tsx` | 97 | Jobs table: search, status filter, show archived, applicant counts, empty states. |
| `app/(app)/jobs/new/page.tsx` | 33 | Create job. |
| `app/(app)/jobs/[jobId]/page.tsx` | 172 | Job detail: status buttons (only allowed moves), archive/restore, description, requirements, applicants with stage. |
| `app/(app)/jobs/[jobId]/edit/page.tsx` | 52 | Edit job (pre-filled form). |
| `app/(app)/jobs/[jobId]/upload/page.tsx` | 51 | Upload resumes to this job. |
| `app/(app)/candidates/page.tsx` | 104 | Candidate table (search, stage filter, resume status) + upload dialog without a job. |
| `app/(app)/candidates/[candidateId]/page.tsx` | 247 | Profile: applications with the stage dropdown, history and notes; extracted text (auto-refreshes while processing); resume files with **View PDF**; contact edit; add to an open job. |
| `app/(app)/pipeline/page.tsx` | 129 | Kanban: 8 columns with counts, drag-and-drop (only allowed targets light up), job filter, days in stage. |
| `components/jobs/job-form.tsx` | 122 | Shared create/edit form with validation. |
| `components/jobs/skill-input.tsx` | 66 | Tag input: Enter or comma adds, × or Backspace removes, ignores duplicates. |
| `components/jobs/job-status-badge.tsx` | 21 | Coloured status pill (or "Archived"). |
| `components/candidates/upload-dropzone.tsx` | 132 | Drag-and-drop + file picker, quick browser checks, uploads one by one, a live status row per file, duplicate notice. |
| `components/candidates/processing-status.tsx` | 27 | Queued / Processing / Ready / Failed pill with a plain-language failure reason. |
| `components/pipeline/stage-mover.tsx` | 107 | `useStageMove()` (asks for a reason when rejecting/withdrawing, sends `expected_stage`, refreshes on a 409) and the `StageSelect` dropdown. |
| `components/pipeline/stage-history.tsx` | 31 | Timeline: from → to, by whom, when, why. |
| `components/notes/note-list.tsx` | 77 | Notes with author/time, add, delete (author or admin). |
| `components/layout/notification-bell.tsx` | 107 | 🔔 with unread badge, dropdown, mark one/all read, links to the candidate, refreshes every 30 s. |
| `components/common/modal.tsx`, `empty-state.tsx`, `page-header.tsx` | 43 / 19 / 21 | Accessible dialog (native `<dialog>`), "nothing here yet" box, page title row. |
| `components/ui/badge.tsx`, `textarea.tsx` | 51 / 17 | *(generated by shadcn)* |
| `services/jobs.ts`, `candidates.ts`, `applications.ts` | 22 / 37 / 42 | One typed function per endpoint. |
| `services/types.ts` | 37 | *(modified)* Friendly names for the new generated types. |
| `hooks/use-document-status.ts` | 18 | Polls status every 2 s and stops at Ready/Failed. |
| `hooks/use-permissions.ts` | 21 | `can("jobs:write")`: mirrors the backend roles to hide buttons (the backend still enforces them). |
| `lib/constants.ts` | 60 | Stage/status labels and order, allowed moves (mirroring the backend), upload limit, friendly error messages. |
| `lib/api-client.ts` | 92 | *(modified)* Shared `send()` plus `api()` (JSON) and `apiUpload()` (files). |
| `lib/api-types.ts` | 4054 | *(regenerated)* Types for all 39 endpoints. |
| `app/(app)/layout.tsx` | 71 | *(modified)* Wrapped in `<Suspense>` (needed for the new dynamic pages). |
| `components/layout/nav.ts`, `topbar.tsx` | 10 / 36 | *(modified)* Jobs/Candidates/Pipeline enabled, bell added. |
| `tests/setup.ts` | 7 | *(modified)* Cleans up rendered components between tests. |
| `tests/unit/constants.test.ts`, `skill-input.test.tsx` | 27 / 44 | Stage/status rules match the backend; skill input add/dedupe/remove; scanned-PDF message. |

#### Root

| File | What changed |
|---|---|
| `.env.example`, `README.md` | Documented `MAX_PDF_PAGES`, `SIGNED_URL_TTL_SECONDS`, `WORKER_*`, and that `SUPABASE_SERVICE_ROLE_KEY` is required for uploads. |

### How it was verified

| Check | Result |
|---|---|
| Backend `pytest` | **166 passed** (unit 47, integration, tenancy 66) |
| Backend `ruff` / `mypy --strict` | clean |
| Migration `downgrade 0003` → `upgrade head`, then `alembic check` | clean round trip; models and database match |
| All 13 organization-owned tables have RLS enabled + forced + policy | ✅ (and now a permanent test) |
| **Mutation test:** membership check removed | **13 tenancy tests failed** (caught). The other 46 attacks were still blocked by RLS. Restored exactly. |
| Live backend: worker starts with the API and polls the real database | ✅ `worker_started`, no loop errors |
| Live backend: new endpoints without a login | 401 |
| Frontend `lint` / `typecheck` / `test` / `build` | clean, **20 tests passed**, 21 routes built |
| Week 2 exit: "upload → uploaded → processing → parsed → text visible" | ✅ automated (`test_upload_to_parsed`) |
| Week 2 exit: "re-uploading the same PDF does not reprocess it" | ✅ automated |
| Week 2 exit: "non-PDF / oversized / spoofed files rejected with a clear error" | ✅ automated |
| Week 2 exit: "move through all stages; history shows who and when" | ✅ automated |
| Week 2 exit: "tenancy suite green for all Week 2 endpoints" | ✅ 34 endpoints |
| **Real** upload to your Supabase bucket | ⏳ **Waiting for `SUPABASE_SERVICE_ROLE_KEY`** (see below) |

### Decisions and issues fixed

- **Cross-organization queue, safely.** The worker must find work in every organization, but the app's database account only sees one at a time. Instead of giving it a bypass, a narrow `SECURITY DEFINER` database function can *only* claim the next job. Everything the task then reads or writes happens inside that job's organization under RLS.
- **Candidates are created at upload** with no name yet (shown by file name). Week 3's AI parsing fills in the name and email and will merge duplicates by email.
- **Same file, same org = reused** (sha256). **Same file, different org = separate copy**: deduplication never crosses organizations.
- **Rows first, file second:** if storage fails, the whole upload rolls back and nothing is left behind.
- **Permanent vs temporary failures:** scanned PDFs fail immediately (retrying can't help); network errors retry with backoff. Only the error *type* is stored, because messages can contain personal data (a test proves it).
- **Free-text reasons and contact values never enter the audit log**, only stage names and *which fields* changed.
- **Fixed during the week:**
  - a duplicate CHECK-constraint name on `stage_history` (two stage columns). The migration rolled back cleanly and was fixed.
  - async SQLAlchemy crashing when reading `updated_at` after an update → `eager_defaults`.
  - skill de-duplication keeping the *last* spelling → now the first spelling wins, sorted alphabetically.
  - the board would have run one query per card → batched into one.
  - my own tenancy-test filter bug (it misclassified normal create requests as attacks). Not a security issue; the test was corrected.
  - a stage dropdown inside `<summary>` toggled the panel; it was moved out.
  - Next.js 16 needed `<Suspense>` around the app layout for the new dynamic pages.
- **Not done this week (planned):** the per-org daily processing cap and rate limits (Week 4, Step 45), candidate deletion (Week 4, Step 44), cursor-based pagination (lists use `limit`/`offset` for now).

### Open items

Status on 2026-12-02: none of these are done yet.

- [ ] **Add the storage key (your turn):** `SUPABASE_SERVICE_ROLE_KEY` in `backend\.env` is still **empty**, so real uploads return "File storage is not configured". Supabase → Project Settings → API Keys → copy the **service_role** (or **secret**, `sb_secret_...`) key → paste into `backend\.env` as `SUPABASE_SERVICE_ROLE_KEY=...` (no spaces) → restart the backend. Never put it in `frontend\.env.local`.
- [ ] **Manual browser test:** create a job → open it → upload 2–3 text PDFs (and one scanned PDF to see the failure) → view a candidate → View PDF → move stages → add a note → drag on the Pipeline board.
- [ ] **Commit and push Week 2** (91 changed files as of 2026-12-02; checked: no secrets included):
  ```powershell
  git add .
  git commit -m "feat: week 2 - jobs, resume upload, text extraction worker, candidates, pipeline"
  git push
  ```
  Then confirm GitHub Actions is green.
