# Deployment (production beta)

TalentFlow AI runs on free tiers: **Render** hosts the API (Docker, with the background
worker inside) and the web app (Node), and **Supabase** provides Postgres, Auth and Storage.
The files that drive this are `render.yaml`, `backend/Dockerfile` and `.dockerignore`.

```text
GitHub (main) ──► Render web service  talentflow-api  (Docker: alembic upgrade head → uvicorn + worker)
              └─► Render web service  talentflow-web  (Node: next build → next start)
                         │
                         └─► Supabase (production project): Postgres + pgvector + RLS, Auth, private Storage
```

> Use a **separate Supabase project** for production. Never point production at your
> development project, and never copy development data into it.

Allow about an hour the first time. Keys and passwords go only into the Supabase, Render and
Google dashboards, never into Git or a chat.

---

## 1. Production Supabase project

1. supabase.com → **New project**. Name `talentflow-prod`, pick the region closest to your users, and choose a **strong database password** (save it in your password manager).
2. **Storage** → **New bucket** → name `resumes` → **Public bucket: OFF**.
3. **Authentication → URL Configuration**: fill in later (step 4) once you know the web URL.
4. **Project Settings → API Keys**: note the project URL, the **publishable/anon** key (for the web app) and the **secret / service_role** key (for the API only).
5. **Connect** (top bar) → **Session pooler** (port **5432**, IPv4, which Render needs). The connection string looks like:
   ```
   postgresql://postgres.<project-ref>:<db-password>@aws-0-<region>.pooler.supabase.com:5432/postgres
   ```
   For our app, change the scheme to `postgresql+asyncpg://`.

## 2. Create the tables (once, from your computer)

Migrations also run automatically on every deploy, but run them once by hand first so you can
create the app's database login before the API starts. In PowerShell, from `D:\TalentFlow_AI\backend` with the venv active:

```powershell
$env:MIGRATIONS_DATABASE_URL = "postgresql+asyncpg://postgres.<ref>:<db-password>@aws-0-<region>.pooler.supabase.com:5432/postgres"
$env:DATABASE_URL = $env:MIGRATIONS_DATABASE_URL
alembic upgrade head
Remove-Item Env:MIGRATIONS_DATABASE_URL, Env:DATABASE_URL   # don't leave secrets in the session
```

Then, in Supabase → **SQL Editor**, give the restricted app role a login (use a **new** strong password, not the database password):

```sql
ALTER ROLE talentflow_app LOGIN PASSWORD '<a-new-strong-password>';
```

The API connects as this role, which **cannot bypass Row Level Security**:

```
DATABASE_URL = postgresql+asyncpg://talentflow_app.<ref>:<app-password>@aws-0-<region>.pooler.supabase.com:5432/postgres
```

## 3. Render

1. render.com → **New → Blueprint** → connect your GitHub repository → Render reads `render.yaml` and shows two services: `talentflow-api` and `talentflow-web`.
2. Fill in the secret values it asks for:

   | Service | Variable | Value |
   |---|---|---|
   | api | `DATABASE_URL` | the `talentflow_app` URL from step 2 |
   | api | `MIGRATIONS_DATABASE_URL` | the `postgres` URL from step 1.5 |
   | api | `SUPABASE_URL` | `https://<ref>.supabase.co` |
   | api | `SUPABASE_JWKS_URL` | `https://<ref>.supabase.co/auth/v1/.well-known/jwks.json` |
   | api | `SUPABASE_SERVICE_ROLE_KEY` | the **secret** key (API only!) |
   | api | `FRONTEND_URL`, `CORS_ORIGINS` | `https://talentflow-web.onrender.com` (your web URL) |
   | api | `LLM_API_KEY`, `EMBEDDING_API_KEY` | your Gemini key (see step 5 about billing) |
   | api | `SENTRY_DSN` | from step 6, or leave empty |
   | web | `NEXT_PUBLIC_API_URL` | `https://talentflow-api.onrender.com` (your API URL) |
   | web | `NEXT_PUBLIC_SUPABASE_URL` | `https://<ref>.supabase.co` |
   | web | `NEXT_PUBLIC_SUPABASE_ANON_KEY` | the **publishable/anon** key |
   | web | `NEXT_PUBLIC_OPERATOR_NAME` | your name (shown on /terms and /privacy) |
   | web | `NEXT_PUBLIC_CONTACT_EMAIL` | a contact address for beta users (shown on /terms and /privacy) |

   Render URLs are `https://<service-name>.onrender.com`. If a name is taken, Render adds a suffix: copy the real URLs from the dashboard and update `FRONTEND_URL`, `CORS_ORIGINS` and `NEXT_PUBLIC_API_URL`. A change to a `NEXT_PUBLIC_*` value needs a **manual redeploy** of the web service, because it's baked in at build time.
3. **Apply**. The first build takes several minutes. Open `https://talentflow-api.onrender.com/health`: it should return `{"status":"ok"}`.

## 4. Finish Supabase Auth

Supabase → **Authentication → URL Configuration**:

- **Site URL:** `https://talentflow-web.onrender.com`
- **Redirect URLs:** `https://talentflow-web.onrender.com/auth/callback`

Optional: **Authentication → Providers → Google** for "Continue with Google".

## 5. AI provider and spending

- The free Gemini tier may use submitted text to improve Google's products. **Before any real candidate's resume is uploaded**, enable billing on the key's Google Cloud project (that switches it to paid-tier terms), then set a **budget alert** in Google Cloud → Billing → Budgets & alerts (for example $10/month, alerts at 50/90/100%).
- `ORG_DAILY_PROCESSING_LIMIT` (default 100 resumes per organization per day) and the per-user rate limits cap the damage from abuse.
- Check the model: `python scripts\check_ai.py` locally with the same key and model.

## 6. Monitoring (optional, recommended)

sentry.io → create a **FastAPI** project → copy the DSN into the API's `SENTRY_DSN`. Events
are scrubbed of emails, phone numbers, request bodies and auth headers before they leave
the server (`scrub_sentry_event` in `backend/app/core/logging.py`).

## 7. Verify on production

1. Sign up on the live site, confirm the email, and create an organization.
2. Optional demo data, run locally against production with **synthetic data only**:
   ```powershell
   # the session vars from step 2, plus the production SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY / LLM_*,
   # then (from D:\TalentFlow_AI):
   python scripts\seed_demo_data.py --owner-email <the account you just created>
   ```
3. Run the end-to-end test against production:
   ```powershell
   cd D:\TalentFlow_AI\frontend
   $env:E2E_BASE_URL = "https://talentflow-web.onrender.com"
   $env:E2E_EMAIL = "<a test account>"; $env:E2E_PASSWORD = "<its password>"
   npx playwright install chromium   # first time only
   npm run test:e2e
   ```
4. Walk through the beta acceptance tests A1–A11 (`docs/execution-plan.md` §8).

## Free-tier behavior to expect

- **Cold starts:** a free Render service sleeps after ~15 minutes without traffic. The first request then takes ~30–60 seconds. The web app shows its loading state; the E2E timeouts allow for it.
- **The worker only runs while the API is awake.** Queued jobs are stored in Postgres, so nothing is lost: they resume when the next request wakes the service.
- **Supabase pauses** free projects after a week of inactivity; resume it from the dashboard.
- Retention purges run every 6 hours *while the API is awake*.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Deploy fails during `alembic upgrade head` | `MIGRATIONS_DATABASE_URL` wrong (scheme must be `postgresql+asyncpg://`, user `postgres.<ref>`, port 5432 session pooler) |
| `/health` OK but every API call returns 500 and logs show `password authentication failed for user "talentflow_app"` | The `ALTER ROLE talentflow_app LOGIN PASSWORD …` step was skipped, or `DATABASE_URL` uses a different password or omits `.<ref>` after the user name |
| Browser console shows CORS errors | `CORS_ORIGINS` doesn't exactly match the web URL (scheme included, no trailing slash) |
| Login redirects to localhost | Supabase Auth Site URL / redirect URL not updated (step 4) |
| Uploads fail "File storage is unavailable" | The `resumes` bucket is missing in the **production** project, or the anon key was used instead of the secret key |
| A migration needs a privilege Supabase doesn't grant | Run that migration's SQL in the SQL Editor (as `postgres`) and report it. Migrations were developed against plain PostgreSQL 16 and haven't been run on Supabase yet |
