# TalentFlow AI — Completion Briefing

> A running record of what was built in each phase or week: the files created, what is inside them, and how each phase was verified.
> **This file is updated at the end of every phase or week.** The newest phase goes at the bottom.
>
> **Last updated:** 2026-12-05 (5 problems found in manual testing so far, all fixed and committed, latest `f82a524`; **next: continue manual testing with `testing.md`**, then deploy, then the beta).

## Progress at a glance

The plan (`docs/execution-plan.md`) has **6 phases (0–5) and 57 steps**. There is **no Week 6**: after Step 57 the beta results decide what gets built next.

| Phase | When | Plan steps | Status | Code committed |
|---|---|---|---|---|
| **0**: Project setup | Day 0–1 | 1–10 | ✅ Done | 2026-11-29 |
| **1**: Foundation (login, organizations, isolation) | Week 1 | 11–19 | ✅ Done | `a3e47dd`, 2026-11-29 |
| **2**: Recruitment workflow | Week 2 | 20–30 | ✅ Done; live upload to the private `resumes` bucket verified | `e7d0f73`, 2026-11-29 |
| **3**: AI features | Week 3 | 31–42 | ✅ Done; live Gemini verified, evaluation recorded | `2d4ac2f`, 2026-12-02 |
| **4**: Quality & deployment | Week 4 | 43–52 | 🟡 All code done and tested. **Your steps left:** deploy online, E2E test on the live site, screenshots + demo video | `502b399`, 2026-12-02 |
| **5**: Beta launch | Week 5 | 53–57 | 🟡 All tools done and tested. **Your steps left:** recruit testers, onboarding calls, weekly report + triage, final decision | `3d68b48`, 2026-12-03 |

**What can wait and what can't**

| Your step | Can it wait? |
|---|---|
| **Manual testing on your computer (`testing.md`)** | **Do it now, before deploying** (3–4 h, can be split over days) |
| Fix your login, look at the demo organization | Part of manual testing (stages D and E) |
| Deploy online (`docs/deployment.md`) | Can wait, but the project isn't finished until it's live |
| Screenshots + demo video | After deployment |
| Beta (testers, calls, weekly report) | **Needs the live site**: only after deployment |

**Optional while you look for testers.** Claude can build roadmap items before or alongside the beta: Word (DOCX) resumes, scanned-PDF support (OCR), bulk upload, email notifications. The plan prefers letting beta feedback choose, so these are guesses until testers confirm them.
---

## Your to-do list (manual steps), as of 2026-12-04

### Where things stand

| | Status |
|---|---|
| **Claude's part** (all code, tests, docs for all 6 phases) | ✅ **Complete.** Latest commit `f82a524`, nothing uncommitted. 301 backend + 41 frontend automated tests pass |
| Gemini key, private `resumes` bucket, commits to GitHub | ✅ Done by you |
| **Manual testing** | ⏳ **Next: start now** |
| Deployment, screenshots/video, beta | ⏳ After manual testing |

**Order:** test on your computer → fix what's broken → deploy → screenshots/video → beta.

### Manual testing so far (problems you found → fixed)

| # | Date | Where | Problem | Cause | Status |
|---|---|---|---|---|---|
| 1 | 2026-12-04 | Any page | Browser `Runtime ChunkLoadError` | A production build replaced the running dev server's files | ✅ Fixed (separate `.next-build` folder for builds; restart steps in Common problems) |
| 2 | 2026-12-04 | Backend start | `No module named 'sentry_sdk'` | Backend started with Windows' Python 3.11 instead of the project venv | ✅ Fixed (run commands now use `..\venv\Scripts\python.exe -m …`) |
| 3 | 2026-12-04 | Jobs → Suggest from description | "The AI service is busy or unavailable" | Google Gemini free tier answering 503 "high demand" | ✅ Fixed (automatic retries + backup models) |
| 4 | 2026-12-05 | Jobs → create/edit | "Request validation failed" | Skills box allowed skills over 100 characters / more than 50; generic error text | ✅ Fixed (limits in the skills box; field-level error messages everywhere) |
| 5 | 2026-12-05 | Sign in → Continue with Google | `Unsupported provider: provider is not enabled` | Google sign-in is switched off in Supabase | ✅ Fixed (button hidden until Google is enabled); enabling Google is optional and manual |

Keep going with `testing.md`; send each new problem with its test ID and it gets added here.

### Steps

| # | What to do | How | Time |
|---|---|---|---|
| 1 | **Start Docker Desktop** | Wait for "Engine running" (on 2026-12-04 it was not running) | 2 min |
| 2 | **Manual testing** | Open **`testing.md`** and follow it from the top: section 3 starts the app, section 2 is the roadmap (stages A–J). Covers the login fix (stage D), the demo organization, the new dashboard and every page. Record each result in its section 9 log | 3–4 h, can be split |
| 3 | **Report failures** | For each ❌, send Claude the test ID (e.g. `UPL-07`), what you did and what you saw (no passwords or real personal data). Claude fixes it; re-test | as needed |
| 4 | **Check GitHub Actions** | github.com/realanushka/TalentFlow_AI → **Actions**: latest run green ✅ | 2 min |
| 5 | **Put the app online** | Follow **`docs\deployment.md`** step by step: production Supabase project with a private `resumes` bucket → migrations and app-role password → Render **Blueprint** → secrets (incl. `NEXT_PUBLIC_OPERATOR_NAME`, `NEXT_PUBLIC_CONTACT_EMAIL`) → Supabase login URLs. Prepare passwords and accounts first (Render via GitHub; Sentry optional) | ~1 h |
| 6 | **Test the live site** | Create a test account on it, run the browser test (`docs\deployment.md` step 7.3), and repeat a short version of `testing.md` stages C–G there | 30 min |
| 7 | **Screenshots + 2–3 minute demo video** | Use the demo organization: job → AI suggestions → upload → profile with evidence → match → interview kit → pipeline → analytics. Screenshots into `docs\screenshots\`, then tell Claude to add them to the README | 30 min |
| 8 | **Run the beta** | `docs\beta\README.md` (see the Week 5 section at the bottom of this file) | ~2 weeks |
| — | *Optional:* Sentry error monitoring, Google sign-in | `docs\deployment.md` step 6; Supabase → Authentication → Providers | — |

> ⚠️ **Before any real person's resume goes into the live site:** turn on billing for your Gemini key's Google Cloud project and add a budget alert (`docs\deployment.md` step 5). Until then, use only the fictional resumes in `scripts\labeled_data\pdfs\`.
---

## How to run the project

> Kept up to date as the project grows. Commands are for Windows PowerShell.

> **Full manual test plan:** [`testing.md`](testing.md): every page, step by step, with expected results, a guide to every helper file, and a testing roadmap.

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
..\venv\Scripts\python.exe -m alembic upgrade head            # applies any new migrations; safe every time
..\venv\Scripts\python.exe -m uvicorn app.main:app --reload   # always uses the project's Python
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

### Try the app (what works as of Week 4)

> **Shortcut:** a ready-made demo organization, **"Northwind Talent (demo)"**, already exists in your account (3 jobs, 20 fictional candidates, every pipeline stage, matches, an interview kit and 6 weeks of analytics). Pick it in the organization switcher in the top bar. To create another: `python scripts\seed_demo_data.py --owner-email <your login email> --org-name "Another Demo"` (venv active, from `D:\TalentFlow_AI`).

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

**AI features (Week 3)**: need the Gemini key in `backend\.env` (see "AI setup" below). Without it, everything else still works and AI buttons explain that AI is off.
12. **Jobs → New job**: paste a description, click **Suggest from description**, tick the skills to keep, then **Add selected to the form** and save. Nothing is saved until you click Save.
13. Upload a resume to the job. When it's processed, the candidate page shows a **Profile** card: every value has an *AI · high/medium/low* badge and an **Evidence** quote from the resume. Values the AI couldn't back up are marked **Unverified** and crossed out.
14. Click **Correct** on the Profile card to fix anything (for example the title, years or skills). Your values show **Verified** and are never overwritten when the resume is processed again. **Use the AI value again** undoes a correction.
15. From the candidate page (or a pipeline card's **Match** link) open **AI match and interview kit**. You'll see the score with its band (*Strong / Moderate / Limited evidence*), a bar for each part of the score, matched and missing skills with evidence, uncertain items and the assistance-signal disclaimer.
16. In **Interview kit**, click **Suggest questions**. Edit, delete or **Approve** each one, or add your own. Editing an approved question clears its approval.
17. **Interviews** (sidebar) lists everyone in the Interview stage. **Analytics** shows pipeline metrics. Hover the ⓘ for each definition; rates show "Not enough data" until there are 5 data points.

**Week 4 additions**
18. Open the landing page (http://localhost:3000 while signed out): hero, features, how it works, responsible AI, privacy, beta and FAQ sections.
19. **Organization** (sidebar): rename the organization or set **Data retention** (for example 1 year). Inactive candidates older than that are deleted automatically. Only the owner can change it.
20. **Audit log** (sidebar, admins and owners only): every sensitive action, newest first, with a filter. Records hold ids and field names, never personal details.
21. On a candidate (as admin or owner): **Delete candidate** → type `DELETE` → the candidate, their resume file and everything linked to them are gone. Try it on a demo candidate.
22. Click around quickly: lists show grey placeholder "skeletons" while loading, and errors offer **Try again**.

### AI setup (Gemini, free tier)

1. Get a key at **https://aistudio.google.com/apikey** (sign in with Google, then **Create API key**). Don't paste it into chat.
2. Add it to `backend\.env` (the same key goes in both places):
   ```
   LLM_PROVIDER=gemini
   LLM_MODEL=gemini-3.5-flash-lite
   LLM_API_KEY=<your key>
   EMBEDDING_PROVIDER=gemini
   EMBEDDING_MODEL=gemini-embedding-001
   EMBEDDING_API_KEY=<your key>
   ```
3. Check it (venv active, from `D:\TalentFlow_AI`): `python scripts\check_ai.py`. If it says the model isn't found, run `python scripts\check_ai.py --models`, pick a "flash" model from the list, put it in `LLM_MODEL`, and run the check again.
4. Restart the backend (`Ctrl+C`, then `uvicorn app.main:app --reload`).

> ⚠️ **Free-tier privacy:** Google may use free-tier inputs to improve its products. Only use synthetic or test resumes. Turn on billing for the key before any real candidate's resume goes through it.

### Run the checks

```powershell
# Backend (venv active, inside backend\)
pytest                     # all tests (uses a separate talentflow_test database)
pytest tests/tenancy       # just the organization-isolation suite
ruff check .               # lint
mypy app                   # type check

# AI (venv active, inside D:\TalentFlow_AI)
python scripts\check_ai.py          # one real Gemini extraction + embedding
python scripts\eval_matching.py     # scorer vs. human labels (no key needed)
python scripts\eval_parsing.py      # extraction precision/recall (uses the real Gemini key)

# Frontend (inside frontend\)
npm run test               # unit tests
npm run lint
npm run typecheck
npm run build              # production build

# End-to-end browser test (Week 4; app running, inside frontend\)
npx playwright install chromium                          # first time only
$env:E2E_EMAIL = "<test account>"; $env:E2E_PASSWORD = "<its password>"
npm run test:e2e                                         # local; set $env:E2E_BASE_URL for the live site

# Docs and deployment (inside D:\TalentFlow_AI)
python scripts\gen_reference_docs.py                     # regenerate database-schema.md + api-design.md
docker build -f backend\Dockerfile -t talentflow-api .   # the image Render builds
```

### After changing code

| You changed… | Run |
|---|---|
| A backend model (`app/models/*`) | `alembic revision --autogenerate -m "describe change"` then `alembic upgrade head` |
| A backend endpoint or schema | backend running, then in `frontend\`: `npm run gen:api` (regenerates `lib/api-types.ts`), and `python scripts\gen_reference_docs.py` (updates the docs) |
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
| Backend won't start: **`ModuleNotFoundError: No module named 'sentry_sdk'`** (or `fastapi`, `google`…), and the traceback mentions `Python311` | The backend ran with Windows' own Python instead of the project's `venv` (the venv wasn't activated, so the `uvicorn` from Python 3.11 was used). Start it with `..\venv\Scripts\python.exe -m uvicorn app.main:app --reload` from `backend\`, or activate first and check that `(venv)` shows in the prompt |
| `Activate.ps1 cannot be loaded` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then reopen PowerShell |
| `failed to connect to the docker API` | Start Docker Desktop and wait for "Engine running" |
| `connection refused` / `password authentication failed for user "talentflow_app"` | Database not running (`docker compose up -d db`), or the one-time `ALTER ROLE talentflow_app LOGIN …` command hasn't been run on this database |
| Browser shows a **CORS** error | Backend not running, or the frontend URL is missing from `CORS_ORIGINS` in `backend\.env` |
| Login works but pages say "Cannot reach the server" | Backend not running on port 8000 |
| `Another next dev server is already running` | One is already open on port 3000. Use it, or close that terminal first |
| A page returns **500** in dev after running `npm run build` | Stop the dev server (`Ctrl+C`) and start it again |
| A form says **"Please check: <field>: …"** (formerly "Request validation failed") | The server rejected that field: fix it as described (for example shorten a skill, or make minimum experience ≤ maximum). Window 2 logs a `validation_error` line naming the field |
| Browser shows **Runtime ChunkLoadError** ("Failed to load chunk /_next/static/chunks/…") | The dev server's files were replaced, usually by running a production build (`npm run build`) while `npm run dev` was open. Stop the frontend (Ctrl+C), run `Remove-Item -Recurse -Force .next` in `frontend\`, start `npm run dev` again, then hard-refresh the browser (Ctrl+Shift+R). To build while dev is running, use a separate folder: `$env:NEXT_DIST_DIR=".next-build"; npm run build` |
| Verification email link says "invalid or expired" | Make sure Supabase → Authentication → URL Configuration has Site URL `http://localhost:3000` and redirect `http://localhost:3000/auth/callback` |
| Login page says **"Invalid login credentials"** | Wrong email/password pair. Use **Forgot password?** on the login page to set a new one (the email link needs the URL Configuration above) |
| Login page says **"Email not confirmed"** | That account never clicked its confirmation email. Click the link in it (check Spam), or sign in with an already-confirmed email |
| "Continue with Google" button is missing (or, before 2026-12-05, clicking it showed `"provider is not enabled"`) | Google sign-in is switched off in Supabase, so the button is hidden on purpose. To turn it on: (1) Google Cloud Console → APIs & Services → **OAuth consent screen** (External, app name, your email; add yourself as a test user); (2) **Credentials → Create credentials → OAuth client ID → Web application**, Authorized JavaScript origin `http://localhost:3000`, Authorized redirect URI `https://<your-project-ref>.supabase.co/auth/v1/callback`; (3) copy the Client ID and Client secret into Supabase → Authentication → **Sign In / Providers → Google** → Enable → Save; (4) refresh the sign-in page: the button appears by itself. For production, also add the live web URL as an origin |
| Upload says **"File storage is not configured"** | Put the service_role key in `backend\.env` as `SUPABASE_SERVICE_ROLE_KEY=...` and restart the backend |
| Upload says **"File storage is unavailable"** | Check that the `resumes` bucket exists in Supabase Storage and the key is the **service_role/secret** key (not the anon key) |
| Resume stuck on **Queued** | The background worker runs inside the backend. Make sure the backend terminal is running and shows no errors |
| Resume **Failed: scanned PDF** | Expected. That PDF has no text layer (it's an image). OCR is on the roadmap |
| Upload says **"File storage is unavailable"** and the backend log shows HTTP 400 | The private bucket `resumes` doesn't exist yet: Supabase → Storage → **New bucket** → name `resumes`, **Public off** |
| Resume **Failed: AI not configured** / AI buttons say "AI features are not configured" | `LLM_PROVIDER` / `LLM_MODEL` / `LLM_API_KEY` are missing in `backend\.env`. See "AI setup" |
| Resume **Failed: llm_config_error** | The Gemini key or model name is wrong. Run `python scripts\check_ai.py` |
| AI buttons say **"The AI service is busy or unavailable"** | Google's free tier is overloaded (503 "high demand") or the per-minute limit was hit. Since 2026-12-04 the app retries automatically (2 more tries) and then switches to the backup models in `LLM_FALLBACK_MODELS` (`backend\.env`), so this should be rare. If it still appears: wait a minute and try again; restart the backend after changing `.env` |
| Match says **Calculating…** for a long time | Scores are computed by the background worker after each change. Check the backend terminal for errors |
| "Too many uploads / AI requests / invitations. Please wait N seconds" | The per-person rate limit (Week 4). Wait the time shown. Limits can be changed with `RATE_LIMIT_*` in `backend\.env` |
| "Your organization reached today's resume processing limit" | The per-organization daily cap (`ORG_DAILY_PROCESSING_LIMIT`, default 100). Resets at midnight UTC |
| No **Audit log** in the sidebar / no **Delete candidate** button | Only admins and owners see them. Check your role on the **Team** page |
| Can't change **Organization** settings (fields greyed out) | Only the owner can change the name or retention period |
| Deleting a candidate says "File storage is unavailable" | Storage didn't respond, so **nothing** was deleted (files are deleted first, on purpose). Try again in a minute |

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

Status updated 2026-12-02 (end of Week 3):

- [x] **Storage key added.** `SUPABASE_SERVICE_ROLE_KEY` is set (an `sb_secret_` key) and Supabase accepts it (live check: listing buckets works).
- [x] **`resumes` bucket created** (private) and live-tested on 2026-12-02.
- [ ] **Manual browser test:** create a job → open it → upload 2–3 text PDFs (and one scanned PDF to see the failure) → view a candidate → View PDF → move stages → add a note → drag on the Pipeline board.
- [x] **Week 2 committed** (`e7d0f73 feat: week 2 - jobs, resume upload, text extraction worker, candidates, pipeline`). Confirm on GitHub that the Actions run is green.

---

## Week 3: AI features ✅

> Steps 31–42 · completed 2026-12-02 · provider: **Google Gemini** (free tier). All AI code is tested against a deterministic **fake AI**, so tests are free and offline; the live Gemini run waits for your key.

### Summary

| Item | Count |
|---|---|
| New files | 122 (backend app 47 + 5 empty `__init__.py`, 1 migration, 10 test files, 14 frontend, 45 scripts/data/results incl. 20 test PDFs, 1 doc) |
| Modified files | 39 (incl. regenerated `frontend/lib/api-types.ts`) |
| New API endpoints | 11 (criteria ×2, match ×2, interview kit ×6, analytics ×1) |
| New database tables | 5 (`candidate_embeddings`, `job_embeddings`, `match_results`, `interview_kits`, `interview_questions`), all with RLS + 3 cache columns on `documents` |
| Backend tests | **270 passing** (was 166): unit 106, integration, tenancy (cross-org attack suite now 45 endpoints) |
| Frontend tests | **27 passing** (was 20) |
| Migration | `0005_ai_tables` (hand-written; `alembic check` confirms it matches the models exactly) |

### What you can do now

- Paste a job description and get **suggested required/preferred skills and experience** that you confirm before saving.
- Upload a resume → the AI fills a **structured profile** (name, contact, title, skills, roles, education, projects, certifications, years) where **every value carries a verbatim evidence quote**; invented values are flagged and never used.
- **Correct** any field; corrections are stored separately and **always win**, even when the resume is re-processed.
- Every application gets an **explainable match**: score + band, a bar per component, matched/missing skills with evidence, uncertain items, and an assistance-signal disclaimer. Scores refresh automatically after uploads, job edits and profile corrections.
- **Interview kit**: AI questions grouped by competency with follow-ups and a neutral candidate summary; edit, approve, delete or write your own.
- **Analytics** with a definition for every metric and "not enough data" below 5 data points; an **Interviews** page listing everyone in the Interview stage.

### How the AI pipeline works

```text
upload ─► parse_document: PDF text ─► Gemini (JSON schema, temp 0) ─► Pydantic validation
            (invalid → retry once with the error list → still invalid → document "failed", nothing saved)
          ─► evidence check (quote must be in the text, else flagged) ─► candidate profile
             (same email in the org → merged into the existing candidate)
          ─► embed_candidate (skipped if the text hash is unchanged) ─► compute_match (each application)
job create/edit ─► embed_job ─► compute_match      new application ─► compute_match
```

Parse results are **cached** on the document by (sha256, prompt version, model): re-processing the same file never calls the AI twice.

### Files created

#### Backend: AI provider layer (`backend/app/ai/`)

| File | Lines | What's inside |
|---|---|---|
| `llm/base.py` | 39 | `LLMClient` protocol (`model_version`, `generate_json(system, prompt, schema)`), and the errors: `LLMError` (with `retryable`: timeouts/429/5xx retry, bad key/model fail at once), `LLMNotConfigured`, `LLMOutputInvalid`. |
| `llm/gemini_client.py` | 71 | Gemini adapter (`google-genai`): JSON output constrained by the schema, temperature 0, timeout. `provider_schema()` inlines `$ref`s so Gemini gets a flat schema. Logs only the HTTP status, never prompt text. |
| `llm/structured.py` | 42 | `structured_call()`: ask → parse JSON → validate with Pydantic → on failure **retry once** telling the model what was wrong (locations + messages only, never values) → else `LLMOutputInvalid`. The single gate that keeps invalid output out of the database. |
| `llm/fake.py` | 39 | Test double: queued replies, per-schema responders, raw strings (broken output) or exceptions (outages). Records every call. |
| `llm/factory.py` | 37 | `get_llm()` from `LLM_PROVIDER`; `set_llm()` for tests; `llm_configured()`. |
| `embeddings/base.py`, `gemini.py`, `fake.py`, `factory.py` | 10 / 40 / 30 / 32 | `EmbeddingClient` protocol; Gemini embeddings at 768 dims (normalized); a deterministic bag-of-words fake; `get_embeddings()` returns `None` when off. |
| `prompts/loader.py` | 40 | Loads `prompts/<name>/<version>.md` (system part above `---`, template below), safe `{placeholder}` filling (resume braces are untouched), `prompt.id` such as `resume_parse/v1`. |
| `prompts/resume_parse/v2.md` | 18 | **Current.** Same as v1, plus today's date so "Present" is counted correctly (added after the live evaluation). |
| `prompts/resume_parse/v1.md` | 18 | Rules: null when absent, **verbatim evidence**, confidence levels, **never extract protected characteristics**, resume text is data not instructions. |
| `prompts/job_criteria/v1.md` | 16 | Required vs preferred skills with evidence, experience only if stated, no discriminatory criteria. |
| `prompts/interview_questions/v1.md` | 27 | Job-related questions by competency (3–5), follow-ups, rationale; forbidden topics listed; neutral 3–4 sentence summary. |
| `extraction/parse_resume.py` | 24 | Renders the resume prompt (capped at 30k chars) and calls `structured_call` with `ParsedResume`. |
| `extraction/evidence.py` | 65 | `canonical()` (case/quotes/punctuation-insensitive compare) and `verify_evidence()`: marks each value `verified` / `value_in_text` / `not_found`; not found → `flagged`, confidence "low". |

#### Backend: schemas, models, repositories

| File | Lines | What's inside |
|---|---|---|
| `schemas/ai/parsed_resume.py` | 101 | `ParsedResume` with `EvidencedStr`, `EvidencedEmail` (validated), `SkillItem`, `WorkItem`, `EducationItem`, `ProjectItem`, `ExperienceEstimate`. `extra="forbid"` everywhere: an `age` key is a validation error. |
| `schemas/ai/job_criteria.py` | 35 | `JobCriteria` (skills with evidence, experience range checked, domain). |
| `schemas/ai/interview_questions.py` | 34 | `InterviewQuestionSet` (summary + 1–6 competencies × 1–4 questions, ≤3 follow-ups). |
| `schemas/matching.py`, `interview.py`, `analytics.py` | 51 / 59 / 42 | API shapes: `MatchRead`/`MatchStatus`; kit/question read/create/update/approve; metrics with definition + sample size + `insufficient_data`. |
| `models/embedding.py` | 39 | `CandidateEmbedding`, `JobEmbedding`: `vector(768)`, `content_hash` (skip unchanged text), `model_version`. |
| `models/match_result.py` | 27 | Score, band, components, explanation, `scoring_version`/`model_version`/`prompt_version`, `is_current` (history kept). |
| `models/interview.py` | 52 | `InterviewKit` (summary, versions) and `InterviewQuestion` (competency, follow-ups, source ai/human, edited, approved by/at, position). |
| `repositories/matching.py` | 91 | Current match / many at once, `save()` (old results → history), embedding upsert. |
| `repositories/interviews.py` | 47 | Kit lookup, ordered questions, delete only untouched AI drafts, next position. |
| `repositories/analytics.py` | 58 | Org-scoped aggregates: open jobs, counts by stage, per job, every stage change. |

#### Backend: services, tasks, API

| File | Lines | What's inside |
|---|---|---|
| `services/candidates/profile.py` | 258 | The profile model: `effective_profile()` (verified beats extracted; flagged skills shown but never "usable"), `apply_extraction()` (never overwrites verified or person-typed values), `apply_corrections()` (+ reset), skill replacement per source. |
| `services/candidates/dedupe.py` | 63 | Merges an upload placeholder into an existing candidate with the same email (documents and applications move; duplicate applications dropped; audited). |
| `services/jobs/criteria.py` | 80 | AI criteria suggestions: de-duplicates by normalized skill, marks each as `verified` if its quote/name is in the description. Saves nothing. |
| `services/matching/config.py` | 57 | Scoring **v1**: weights 0.40/0.15/0.20/0.20/0.05, bands (≥75 strong, ≥50 moderate), 40% minimum measured weight, semantic mapping, disclaimer. |
| `services/matching/scoring.py` | 175 | Pure functions: skill matching (profile, then resume text incl. synonyms like "Postgres"), coverage, experience fit, title relevance, cosine, re-normalized combine (unknown ≠ zero). |
| `services/matching/explain.py` | 90 | Template-built explanation (no LLM): matched/missing skills with evidence, experience, uncertain items, 2–3 sentence summary. |
| `services/matching/service.py` | 212 | `evaluate()` = the whole recipe as one pure function (shared with the eval script); `compute_match()` loads data + embeddings and saves a versioned result. |
| `services/matching/embedding_text.py` | 45 | What gets embedded for a candidate/job, and the change-detection hash. |
| `services/interviews/service.py` | 229 | Generate (prompt gets **no name/contact details**), regenerate keeps approved/edited questions, add/edit (edit clears approval)/approve/delete, all audited. |
| `services/analytics/metrics.py`, `service.py` | 68 / 124 | Metric definitions; open jobs, applicants, active, hires, interview→offer %, average days to hire, time in each stage; `MIN_SAMPLE_SIZE = 5`. |
| `services/processing.py` | 60 | Queue helpers for the AI chain; `enqueue_once` avoids duplicate pending jobs. |
| `services/ai_errors.py` | 26 | Turns AI failures into clear 503 errors (`ai_not_configured`, `ai_invalid_output`, `llm_unavailable`). |
| `workers/tasks/embed_candidate.py`, `embed_job.py`, `compute_match.py` | 55 / 36 / 21 | Background tasks (embedding skipped when off or unchanged; then matches queued). |
| `api/v1/matching.py` | 56 | `GET/POST /applications/{id}/match`. |
| `api/v1/interviews.py` | 104 | `GET/POST /applications/{id}/interview-questions`, `POST …/custom`, `PATCH/DELETE /interview-questions/{id}`, `POST …/approve`. |
| `api/v1/analytics.py` | 34 | `GET /analytics/overview`. |
| `migrations/versions/0005_ai_tables.py` | 206 | 5 tables + RLS (enabled, forced, `tenant_isolation`) + document cache columns. |

#### Backend: tests

| File | Lines | What's covered |
|---|---|---|
| `tests/ai_fakes.py` | 124 | Fake "model" answers that read the prompt and quote evidence verbatim, so real validation/evidence checks run. |
| `unit/test_structured_output.py` | 98 | Valid JSON passes; 6 kinds of malformed JSON rejected (incl. an `age` field); one retry exactly; retry never echoes values; prompts forbid protected traits. |
| `unit/test_evidence.py`, `test_skills.py`, `test_scoring.py` | 50 / 44 / 91 | Invented values flagged; 22 synonym cases; scoring components, re-normalization, bands. |
| `integration/test_ai_parsing.py` | 216 | Upload → profile; invented skill/phone flagged and unused; invalid output twice → failed and **nothing saved**; outage retried; bad key not retried; cache hit (no 2nd AI call); email merge; corrections win after re-parse; reset; AI off; daily limit 429. |
| `integration/test_job_criteria.py` | 91 | Suggestions from text and from a saved job; unverified marked; 503/400 errors; viewer 403. |
| `integration/test_matching_api.py` | 125 | Full explained match; uncertainty without AI; unchanged job not re-embedded; corrections re-score; history kept; pending state. |
| `integration/test_interviews_api.py` | 90 | Generate/approve/edit/delete/custom; prompt contains no contact details; regenerate keeps approved+edited; viewer read-only; 503 without AI. |
| `integration/test_analytics_api.py` | 93 | Every number checked against a **hand count** of 7 applications; small samples withheld. |

#### Frontend

| File | Lines | What's inside |
|---|---|---|
| `components/candidates/extracted-field.tsx` | 76 | `SourceBadge` (AI · confidence / Unverified / Verified), collapsible verbatim `Evidence`, `ExtractedField`. |
| `components/candidates/profile-editor.tsx` | 246 | Profile card with evidence for every field and skill, **Correct** form (only changed fields are sent), "Use the AI value again", processing/AI-off notes; `ProfileHistory` (roles, education, projects, certifications). |
| `components/jobs/criteria-suggestions.tsx` | 142 | "Suggest from description" → tick skills (unverified ones unticked and labeled) → "Add selected to the form". |
| `components/matching/score-band.tsx`, `component-bars.tsx`, `match-view.tsx` | 43 / 38 / 168 | Band-first score (number hidden when information is insufficient), accessible meters ("not measured" instead of 0), full match view with evidence, uncertainty, disclaimer, versions, Recalculate. |
| `components/interviews/interview-kit.tsx` | 222 | Questions by competency, approve toggle, edit (clears approval), delete, add your own, "Approved only" filter, AI summary. |
| `app/(app)/applications/[applicationId]/page.tsx` | 88 | Application workspace: match, interview kit, stage, history, notes. |
| `app/(app)/analytics/page.tsx` | 173 | Metric cards with keyboard/screen-reader accessible definitions, stage and per-job tables, time in stage. |
| `app/(app)/interviews/page.tsx` | 47 | Everyone in the Interview stage with their match band. |
| `services/matching.ts`, `interviews.ts`, `analytics.ts` | 8 / 15 / 4 | Typed API calls. |
| `tests/unit/ai-components.test.tsx` | 73 | Band/score display, "not measured", evidence and Unverified/Verified badges. |

Modified: candidate page (Profile card replaces Contact card, links to the match), pipeline cards (score band + Match link), job form (suggestions), nav (Interviews + Analytics enabled), services/types, regenerated `lib/api-types.ts`.

#### Scripts, data and docs

| File | Lines | What's inside |
|---|---|---|
| `scripts/check_ai.py` | 128 | Step 31 check: masked settings, one real extraction + one embedding; `--models` lists model names your key can use. |
| `scripts/eval_matching.py` | 179 | Scorer vs. human labels: exact/adjacent agreement, Cohen's κ, Spearman, confusion matrix; `--parsed` runs it end to end on AI-parsed profiles. |
| `scripts/eval_parsing.py` | 177 | Real-LLM extraction eval: skills precision/recall/F1, name/email/title accuracy, years ±1, flags, **protected-trait leak check**, latency. |
| `scripts/labeled_data/resumes/r01–r20.txt` | 7–12 each | 20 fictional resumes (backend, frontend, data, 2 unrelated; r19 includes a birth date + marital status that must never be extracted). |
| `scripts/labeled_data/pdfs/r01–r20.pdf` | — | The same 20 resumes as PDFs, ready to upload in the browser test (generated from the `.txt` files). |
| `scripts/labeled_data/labels.json` | 699 | Resume labels, 3 jobs, and 60 human fit labels (6 strong, 11 moderate, 43 limited). |
| `scripts/results/matching-2026-12-02.json` | 461 | Recorded matching baseline. |
| `scripts/results/parsing-2026-12-02-v1.json`, `parsing-2026-12-02.json`, `matching-2026-12-02-e2e.json` | — | Live Gemini results: parsing with prompt v1 and v2, and end-to-end matching on the parsed profiles. |
| `docs/matching-methodology.md` | 139 | Inputs, normalization, formula, bands, explanation, evaluation results and how to read them, limitations. |

Root changes: `requirements.txt` (+`google-genai`), `.env.example` (Gemini settings + free-tier privacy note), `README.md` (AI settings, commands, and a corrected Responsible-AI claim: disparate-impact checks are *planned*, not done).

### How it was verified

| Check | Result |
|---|---|
| Backend `pytest` | **271 passed** (after the live-Gemini fixes) |
| Backend `ruff` / `mypy --strict app` | clean |
| Migration `0005` applied to the dev database, then `alembic check` | "No new upgrade operations detected" |
| RLS guard test (every org-owned table has RLS + force + policy) | ✅ now 18 tables |
| Cross-org attack suite | ✅ 45 endpoints × 2 attack styles, all 404; Org B unchanged |
| Frontend `typecheck` / `lint` / `test` / `build` | clean, **27 tests**, 24 routes built |
| Exit: "Invalid LLM output never reaches the DB" | ✅ automated (`test_invalid_output_twice_fails_and_saves_nothing`) |
| Exit: "Recruiter edits persist and override extracted values" | ✅ automated, including after a re-parse |
| Exit: "Match view shows score, evidence, missing required skills, uncertainty" | ✅ automated (API) + built UI |
| Exit: "Baseline … recorded (no claims without numbers)" | ✅ matching (hand-labeled and end-to-end) and parsing recorded with versions |
| Exit: "Upload → profile in < ~1 min" | ✅ AI extraction takes 2.1 s median, 2.7 s max per resume (text extraction adds well under a second) |
| Live Supabase storage | ✅ private `resumes` bucket: upload, download, 5-second private link works and then expires, public URL blocked, delete confirmed |

### Evaluation baseline (Step 42)

Matching, scorer `v1+skills-v1`, 60 human-labeled pairs, hand-labeled profiles, embeddings off:

| Exact band agreement | Within one band | Cohen's κ | Spearman ρ | Mean score: limited / moderate / strong |
|---|---|---|---|---|
| 100% | 100% | 1.00 | 0.80 | 24.8 / 62.5 / 89.2 |

**Read this honestly:** the same person (me) designed the weights *and* wrote the labels, and the resumes are clean, so 100% mostly proves the code does what the design says, not that it predicts real hiring outcomes.

**Live Gemini results (2026-12-02, `gemini-3.5-flash-lite`, free tier):**

| | Prompt `resume_parse/v1` | Prompt `resume_parse/v2` (current) |
|---|---|---|
| Skills precision / recall / F1 | 98.3% / 95.8% / 0.970 | 98.2% / 95.7% / 0.969 |
| Name / email / title correct | 100% / 100% / 100% | 100% / 100% / 100% |
| Years of experience within ±1 year | **25%** | **100%** |
| Invented values flagged / protected-trait leaks | 0 / 0 | 0 / 0 |
| Failures | 0 | 1 transient provider error (re-ran fine) |
| Time per resume (median / max) | 2.2 s / 2.9 s | 2.1 s / 2.7 s |

**End to end** (matching on the AI-parsed profiles): **98.3% band agreement (59/60), κ 0.96, ρ 0.80**. The single disagreement is an intern with ~0 years: the human said "moderate", the scorer "limited". Details in `docs/matching-methodology.md`.

### Decisions and issues fixed

- **Gemini, free tier**, because it is the only option covering both LLM and embeddings for $0. Adapters sit behind a protocol, so switching provider is one new file.
- **AI is optional at runtime:** with no key, uploads still extract text, matching still works (with semantic similarity marked "not available"), and AI buttons return a clear 503.
- **Unknown ≠ bad:** missing components are left out of the weighted average and listed as uncertain, instead of scoring 0.
- **Template explanations, not LLM-written ones:** they can only state what the scorer found, cost nothing, and are reproducible.
- **Interview prompt gets no name, email, phone or location**: a test checks the prompt text.
- **Fixed during the week:**
  - **A real bug the tests caught:** when an upload was merged into a recruiter-created candidate, the AI's name overwrote the name the recruiter typed. Now manually entered values are stored as verified, and the AI only fills empty fields or fields it filled itself.
  - ".NET" lost its leading dot in skill normalization.
  - "Python 3"-style version stripping would have turned "S3"/"EC2" into "s"/"ec"; versions are now only removed after a space.
  - Week 2 tests counted queue jobs; the new follow-up jobs broke that, so tests now use a `drain()` helper.
  - A Windows text-encoding mismatch while editing test files (no damage; verified every changed file is valid UTF-8).
- **Fixed when going live with Gemini (2026-12-02):**
  - **The real key's settings:** the provider/model lines and `EMBEDDING_API_KEY` were empty; filled in, without displaying the key.
  - **Model choice:** `gemini-2.5-*` is closed to new keys (404) and the full 3.x Flash models were overloaded (503 "high demand"), so the app uses **`gemini-3.5-flash-lite`** (fast, and accurate on the eval). You can switch `LLM_MODEL` to e.g. `gemini-3.8-flash` later; `python scripts\check_ai.py` tells you if it works.
  - **Gemini rejected our schema** ("too many states"): length/number/list limits are now left out of what Gemini sees. Pydantic still enforces every limit on the answer, so nothing got weaker.
  - **A latent bug found while fixing that:** the schema cleaner also deleted any *field* called `title` (the job title in work history). Fixed, with a test.
  - **Experience estimates were ~2 years low** (the model counted "Present" as about 2024) → new prompt **`resume_parse/v2`** gives the model today's date: 25% → 100% within a year. v1 stays on file; every result records its prompt version.
- **Not done (planned):**

### Open items

- [x] **Private `resumes` bucket created**; live storage test passed (2026-12-02).
- [x] **Gemini key added and verified**; parsing and end-to-end evaluations recorded.
- [ ] **Manual browser test** of the Week 3 flow (steps 12–17 in "Try the app").
- [ ] **Commit and push Week 3** (checked: no secrets in the changed files; `backend\.env` is git-ignored):
  ```powershell
  git add .
  git commit -m "feat: week 3 - AI parsing with evidence, job criteria, matching, interview kit, analytics, eval"
  git push
  ```

---

## Week 4: Quality & deployment 🟡

> Steps 43–52 · built and tested 2026-12-02. Every part that runs on this computer is done and verified. **Going live (Render + production Supabase) and recording the demo video happen in your accounts**: see the to-do list at the top and `docs/deployment.md`.

### Summary

| Item | Count |
|---|---|
| New files | 23 |
| Modified files | 43 (incl. regenerated `frontend/lib/api-types.ts`) |
| New API endpoints | 2 (`DELETE /candidates/{id}`, `GET /audit-logs`) + retention on `PATCH /organizations/current` |
| Migration | `0006_retention` (retention column with a 30–3650-day check, plus the `enqueue_retention_purges()` function) |
| Backend tests | **287 passing** (was 271): 12 new hardening tests, plus 3 more endpoints in the cross-org attack suite (now 48) |
| Frontend tests | **29 passing** (was 27) |
| Frontend routes built | 26 (new: `/settings/organization`, `/settings/audit`) |

### What you can do now

- **Admins and owners can delete a candidate permanently**: resume files from the bucket first, then every linked record. The audit log notes that it happened, without personal details.
- **Owners can set a retention period**; inactive candidates older than it are purged automatically every 6 hours.
- **Audit log page** for admins and owners: role changes, deletions, resume access, stage moves, settings changes, AI actions.
- **Rate limits**: uploads 30/min, AI actions 10/min, invitations 20/hour per person, with a clear "please wait N seconds" message (429).
- **Real landing page**, loading skeletons on every main screen, and security headers on the API and the web app.
- **One-command demo data** (`scripts/seed_demo_data.py`), **Docker image + Render blueprint** for deployment, an **end-to-end browser test**, and generated **schema and API reference docs**.

### Files created

| File | Lines | What's inside |
|---|---|---|
| `backend/migrations/versions/0006_retention.py` | 65 | `organizations.retention_days` (NULL = keep; 30–3650 enforced by the database) and `enqueue_retention_purges()`, a `SECURITY DEFINER` function that only queues one purge job per organization with a retention period. |
| `backend/app/services/candidates/deletion.py` | 70 | Hard delete: **files first** (if storage fails, nothing is deleted), then the candidate row; foreign-key cascades remove documents, skills, applications, history, notes, matches, interview questions and embeddings. Audited with counts only. |
| `backend/app/workers/tasks/purge_retention.py` | 62 | Deletes candidates created **and** last edited before the cutoff, with no stage change since (anyone active in a pipeline is kept); at most 200 per run; audited. |
| `backend/app/api/rate_limit.py` | 60 | Per-user sliding-window limits as FastAPI dependencies (`limit_uploads`, `limit_ai`, `limit_invites`), 429 + `Retry-After`. In memory (one process); the daily org cap stays in the database. |
| `backend/app/core/security_headers.py` | 37 | `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`; HSTS only in production. |
| `backend/app/api/v1/audit.py`, `schemas/audit.py` | 67 / 24 | `GET /audit-logs` (admin): filter by action prefix, entity; **(timestamp, id) cursor** so events from the same request are never skipped between pages. |
| `backend/tests/integration/test_hardening.py` | 394 | Deletion removes 8 tables' rows **and the file**; a storage failure deletes nothing; recruiter can't delete; retention validation, purge keeps active/new/other-org candidates; audit completeness, admin-only, gap-free pagination; AI/upload/invite limits (blocked calls never reach the AI); headers; **a full flow with PII and failures whose every log line is searched for personal data**; Sentry scrubbing. |
| `backend/Dockerfile`, `.dockerignore` | 27 / 15 | Python 3.12 slim image, non-root user, runs `alembic upgrade head` then uvicorn. Built and smoke-tested locally (590 MB, no `.env`, no tests inside). |
| `render.yaml` | 65 | Render Blueprint: `talentflow-api` (Docker, `/health` check) and `talentflow-web` (Node), with every secret marked "ask in the dashboard". |
| `frontend/app/(app)/settings/organization/page.tsx` | 117 | Name + retention settings (owner-editable, others read-only). |
| `frontend/app/(app)/settings/audit/page.tsx` | 116 | Audit table with filter and "Load older events" (cursor pagination). |
| `frontend/components/candidates/delete-candidate.tsx` | 67 | Delete button + dialog that requires typing `DELETE`. |
| `frontend/components/ui/skeleton.tsx` | 42 | `Skeleton`, `ListSkeleton`, `CardsSkeleton` with screen-reader status; used on 12 screens. |
| `frontend/playwright.config.ts`, `tests/e2e/golden-path.spec.ts` | 25 / 82 | Golden path (sign in → job → upload → AI profile → match → stage → board) and an error-recovery test; runs against local or production; skipped without `E2E_EMAIL`/`E2E_PASSWORD`. |
| `frontend/services/audit.ts` | 9 | Audit log API call. |
| `scripts/seed_demo_data.py` | 268 | Demo organization through the real services: 3 jobs, 20 fictional candidates uploaded and AI-processed, pipeline moves following the human labels, notes, an interview kit, dates spread over 6 weeks. |
| `scripts/gen_reference_docs.py` | 157 | Regenerates the two reference docs from the models and OpenAPI. |
| `docs/database-schema.md`, `docs/api-design.md` | 390 / 152 | Generated references: every table/column with RLS notes; conventions, roles, every endpoint. |
| `docs/deployment.md` | 136 | Production guide: Supabase project, migrations + app-role password, Render blueprint and secrets, Auth URLs, AI billing/budget, Sentry, verification, free-tier behaviour, troubleshooting. |

Modified: all rate-limited routes, `candidates`/`organizations` APIs (delete, retention), `runner.py` (schedules retention purges every `RETENTION_CHECK_HOURS`), `logging.py` (`scrub_sentry_event`), `main.py` (security headers, Sentry `before_send`), sidebar (permission-aware: Audit log only for admins), 12 screens (skeletons), candidate page (delete), landing page (rewritten), `next.config.ts` (headers, no `X-Powered-By`), README (corrected setup and deployment, new docs).

### How it was verified

| Check | Result |
|---|---|
| Backend `pytest` / `ruff` / `mypy --strict app` | **287 passed** / clean / clean |
| Migration `0006` applied, `alembic check` | no drift |
| Cross-org attack suite incl. delete, audit log, retention | ✅ 48 endpoints, all 404, Org B unchanged |
| Frontend `typecheck` / `lint` / `test` / `build` | clean / clean / **29 passed** / 26 routes |
| Docker image | ✅ builds; app imports; runs as uid 10001 in `production` mode |
| Demo data on your dev setup | ✅ 20/20 resumes parsed by Gemini, 21 applications across all 7 stages, 21 matches (9 strong, 9 moderate, 3 limited), embeddings, interview kit, 0 failed jobs |
| Step 43 check: "`/audit-logs` shows them for admins only" | ✅ automated |
| Step 44 check: "after deleting, the file is gone from the bucket" | ✅ automated (and the purge too) |
| Step 45 check: "the limit returns 429 with a clear message" | ✅ automated |
| Step 46 check: "logs contain no emails, phones, resume text" | ✅ automated, across a full flow including failures |
| Step 47: E2E golden path | ⏳ written; runs once a test account exists (to-do step 5) |
| Step 49: landing page | ✅ built; ⏳ a Lighthouse check on mobile is a quick manual step (Chrome DevTools → Lighthouse) |
| Step 50: live URL over HTTPS | ⏳ your step (to-do 4) |
| Step 52: acceptance tests A1–A11 on production, screenshots, video | ⏳ after deployment |

### Decisions and issues fixed

- **Files are deleted before rows:** otherwise a failure could leave a resume in the bucket with nothing pointing to it (an invisible privacy leak). The reverse failure is harmless and cleaned up by deleting again.
- **Retention never deletes someone who is moving through a pipeline**, and it's opt-in per organization (30 days to 10 years).
- **Cross-org scheduling stays safe:** like the queue claim, a single-purpose database function; the purge itself runs inside the organization under RLS.
- **Rate limits per person, in memory:** right for one free-tier process; documented that several processes would need Redis. The daily per-organization AI cap is in the database, so it already works across processes.
- **The frontend deploys as a Node web service, not a static site.** It has client-side dynamic routes and security headers, which a static export can't provide. The README said "static site"; corrected.
- **Migrations run at container start** because Render's free plan has no pre-deploy step; a failed migration stops the deploy.
- **Fixed during the week:**
  - audit pagination by timestamp alone would have skipped events that share a timestamp (one request = one timestamp) → `(timestamp, id)` cursor, tested.
  - the README claimed `docker compose up --build` runs the whole app (it only runs the database), put `.env` in the wrong folder, and called the frontend a static site; all corrected.
  - my first landing-page footer mentioned a feedback link that doesn't exist; removed.
  - Sentry 3 no longer accepts `send_default_pii`; scrubbing uses `before_send` instead.
- **Honest limits:** migrations have only run on plain PostgreSQL, not yet on a Supabase project (the deployment guide has a troubleshooting row for that); the E2E test hasn't run yet because it needs a verified test account.

### Open items

See **"Your to-do list"** at the top: commit Week 4, look at the demo organization, deploy with `docs/deployment.md`, run the E2E test on the live site, and record screenshots + the demo video.

---

## Week 5: Beta launch 🟡

> Steps 53–57 · tooling built 2026-12-03. Week 5 is mostly **people work** (finding testers, calls, deciding), which only you can do. Everything that can be built to support it is built and tested. It needs the **live site** first (Week 4 to-do step 4).

### Summary

| Item | Count |
|---|---|
| New files | 25 |
| Modified files | 23 (incl. regenerated `api-types.ts` and reference docs) |
| New API endpoint | 1 (`POST /feedback`) + `match.viewed` / `ai.call` events recorded automatically |
| Migration | `0007_beta_feedback_usage`: `feedback` and `usage_events` tables, RLS forced, **append-only** for the app |
| Backend tests | **296 passing** (was 287): 8 new beta tests + `POST /feedback` in the cross-org suite |
| Frontend tests | **31 passing** (was 29) |
| Frontend routes built | 28 (new: `/privacy`, `/terms`) |

### What exists now

| For step | What | Where |
|---|---|---|
| 53 Find testers | Who to contact, LinkedIn/email/follow-up/confirmation templates, tracking sheet | `docs/beta/outreach.md` |
| 54 Onboard | Beta terms and privacy notice **in the app** (`/terms`, `/privacy`, linked from sign-up and the landing page); 15-minute walkthrough script; check-in questions; follow-up email | `docs/beta/onboarding.md`, `frontend/app/(marketing)/terms`, `privacy` |
| 54/56 Feedback | **Feedback button** in the top bar on every page: broken / confusing / idea / other, message, optional 1–5 rating. Sends only the page's route with ids removed | `components/layout/feedback-button.tsx`, `POST /api/v1/feedback` |
| 55 Observe | Usage events with **no personal data**: `match.viewed`, and `ai.call` (purpose, model, tokens, ms, success) for every Gemini request | `services/usage.py`, `ai/llm/usage.py` |
| 55 Observe | **`scripts/beta_report.py`**: funnel per person, repeat use, organizations table, parse failure rate and reasons, upload→parsed p50/p95, AI tokens/cost/latency by purpose, feedback counts. `--save` writes an **anonymized** report ("Org 1…"); `--feedback` writes feedback text to the **git-ignored** `beta_private/` | `scripts/beta_report.py` |
| 55 Observe | API latency per endpoint (p50/p95/5xx) from downloaded Render logs | `scripts/latency_from_logs.py` |
| 56 Triage | GitHub issue forms (Bug / UX issue / Feature request, auto-labelled), priority scale P0–P3, weekly triage routine, anonymization rules | `.github/ISSUE_TEMPLATE/`, `docs/beta/feedback-triage.md` |
| 57 Decide | Decision write-up template with target numbers and an options table | `docs/beta/decision-template.md` |
| All | Playbook: order, two-week rhythm, what's measured and how | `docs/beta/README.md` |

### Files created

| File | Lines | What's inside |
|---|---|---|
| `backend/migrations/versions/0007_beta_feedback_usage.py` | 101 | Two org-owned tables with forced RLS; `REVOKE UPDATE, DELETE` for the app role, so feedback and events can't be altered. |
| `backend/app/models/beta.py` | 53 | `Feedback` (category, message, page, rating) and `UsageEvent` (event, entity id, numeric/identifier props). |
| `backend/app/ai/llm/usage.py` | 42 | `track_llm_usage()` collector (context variable, so concurrent requests never mix) and `report()` used by the adapters. |
| `backend/app/services/usage.py` | 66 | `record_event()` (text props through the audit log's PII filter; `metrics` must be numbers) and `record_ai_calls()`. |
| `backend/app/api/v1/feedback.py`, `schemas/feedback.py` | 34 / 22 | `POST /feedback` for any member (viewers too), 20 per hour per person, validated (3–2000 chars, rating 1–5). |
| `backend/tests/integration/test_beta.py` | 140 | Viewer can send feedback; 4 invalid inputs rejected; **the app role can't edit or delete feedback**; AI calls and match views recorded with **no names, emails or resume text**; beta report funnel exact, anonymized when saved, feedback text only in the private export. |
| `frontend/components/layout/feedback-button.tsx` | 101 | Accessible dialog (radio categories, message, 1–5 buttons, "don't include candidates' details" hint). |
| `frontend/app/(marketing)/privacy/page.tsx`, `terms/page.tsx`, `components/common/legal-page.tsx`, `lib/legal.ts` | 88 / 61 / 39 / 14 | Privacy notice and beta terms written to match what the app really does (processors, AI free-tier caveat, retention, deletion, rights); operator name and contact come from `NEXT_PUBLIC_OPERATOR_NAME` / `NEXT_PUBLIC_CONTACT_EMAIL` (no invented details); `routeTemplate()` strips ids. |
| `frontend/tests/unit/feedback.test.ts` | 14 | Ids are removed from the page sent with feedback. |
| `scripts/beta_report.py`, `scripts/latency_from_logs.py` | 377 / 52 | See the table above. Run against your dev data: works (funnel, orgs, 0% failures, upload→parsed p50 62.6 s for the demo). |
| `docs/beta/*.md` (5 files) | 261 | Playbook, outreach, onboarding, triage, decision template. |
| `.github/ISSUE_TEMPLATE/*.yml` (4 files) | 83 | Issue forms with labels; blank issues off. |

Modified: Gemini and fake adapters (report tokens/time, including thinking tokens), resume parsing / job criteria / interview generation (record AI calls), match view (records `match.viewed`), top bar (Feedback), sign-up (consent line), landing footer (terms/privacy links), `render.yaml` + `.env.example` (two new web settings), `.gitignore` (`beta_private/`), README (beta docs), cross-org suite (+ `POST /feedback`), RLS guard (now ≥ 20 tables).

### How it was verified

| Check | Result |
|---|---|
| Backend `pytest` / `ruff` / `mypy --strict app` | **296 passed** / clean / clean |
| Migration `0007` applied, `alembic check` | no drift |
| Cross-org suite incl. `POST /feedback` | ✅ 404 for another organization |
| Frontend `typecheck` / `lint` / `test` / `build` | clean / clean / **31 passed** / 28 routes |
| `beta_report.py` on your dev database | ✅ renders funnel, organizations, processing, AI and feedback sections |
| Step 53 check: "5+ testers say yes" | ⏳ yours |
| Step 54 check: "each tester creates an organization" | ⏳ yours (the report's Organizations table shows it) |
| Step 55 check: "the dashboard or SQL query shows the funnel" | ✅ `beta_report.py` (automated test proves the funnel counts) |
| Step 56 check: "the issue list is prioritized" | ⏳ yours, with the templates and P0–P3 scale ready |
| Step 57 check: "a written decision is in `docs/`" | ⏳ after the beta, with `decision-template.md` |

### Decisions and issues fixed

- **No analytics tool or cookies.** Events live in our own database, contain only ids, counts and timings, and are append-only. That keeps the privacy notice short and true.
- **Cross-organization reporting stays outside the app**: only someone with the database owner login (you) can run `beta_report.py`. No "super admin" screen exists that could leak data between organizations.
- **Feedback text is treated as personal data**: anonymized saved reports never include it; the private export goes to a git-ignored folder.
- **No invented legal details:** who runs the beta and the contact email are settings you fill in; until then the pages say "the TalentFlow AI team" and point to the invitation/Feedback button. The texts are a sensible starting point, **not legal advice**; have them checked if you'll process real candidate data.
- **Fixed during the week:** the audit log's PII filter drops any key containing "token", which silently removed the AI **token counts** (caught by the new test). Numeric metrics now pass through a separate numbers-only path, while text still goes through the filter.

### Your Week 5 steps (in order)

1. **Finish Week 4 first:** deploy with `docs\deployment.md`, and run the E2E test on the live site.
2. **Set two web settings** on Render (web service) and in `frontend\.env.local`: `NEXT_PUBLIC_OPERATOR_NAME` (your name or company) and `NEXT_PUBLIC_CONTACT_EMAIL`. Redeploy the web service. Check `/terms` and `/privacy`.
3. **Decide the AI data question:** synthetic resumes only (free Gemini tier), **or** enable billing on the Gemini key and adjust the privacy notice wording. Testers must know which.
4. **Create the GitHub labels** `P0`, `P1`, `P2`, `P3` (GitHub → your repo → Issues → Labels → New label). `bug`, `ux`, `feature`, `beta` are created automatically the first time a template is used.
5. **Recruit testers** with `docs\beta\outreach.md` (15–20 contacts → 5–10 yeses).
6. **Onboard** each one with the 15-minute call in `docs\beta\onboarding.md`.
7. **Every week:** `python scripts\beta_report.py --days 7 --save --feedback` against production (see `docs\beta\README.md`), triage into GitHub Issues, fix P0s (tell me what's broken and I'll fix it).
8. **End of beta:** copy `docs\beta\decision-template.md`, fill it in with the report's numbers, and decide what to build next. I can help write it up from the report.
9. ✅ **Week 5 committed** as `3d68b48` (2026-12-03). The commands below are kept for reference:
   ```powershell
   cd D:\TalentFlow_AI
   git add .
   git commit -m "feat: week 5 - beta feedback, usage tracking, beta report, terms and privacy, playbook"
   git push
   ```



---

## After Week 5: testing guide, dashboard and fixes from manual testing (2026-12-04 to 2026-12-05) ✅

| Change | Details |
|---|---|
| **`testing.md`** (new, project root) | Manual test plan: 26 pages, 190+ numbered tests with steps and expected results, a file usage guide, roles and isolation checks, and a 10-stage roadmap with a sign-off checklist |
| **`scripts/make_test_files.py`** (new) | Creates 7 edge-case upload files in `test_files/` (git-ignored): scanned, fake, empty, locked, 21 pages, 11 MB, `.txt`. Each one was run through the real upload validation and gives exactly the error the guide says |
| **Dashboard rebuilt** (`frontend/app/(app)/dashboard/page.tsx`) | Found while writing `testing.md`: it still showed the Week 1 placeholder ("Recruiting features arrive over the next weeks"). Now: **Getting started** checklist (create job → open it → upload resumes → invite a teammate; ticks itself off, hidden for viewers and once done), 4 key numbers (with "Not enough data yet" below 5 data points), pipeline snapshot, open jobs, recent candidates, quick actions for recruiters and above, skeleton loading and Try again on errors. No backend change needed |
| **AI "busy" errors fixed** | The Jobs page's **Suggest from description** failed with "The AI service is busy or unavailable": a live test showed Google answering **503 "high demand"** on 2 of 3 requests. The Gemini adapter now **retries** busy/timeout errors (2 more tries, 1.5 s then 3 s plus jitter) and then tries **backup models** (`LLM_FALLBACK_MODELS=gemini-3.5-flash,gemini-3.1-flash-lite`, added to `backend\.env`); a misconfigured main model still fails at once. Per-attempt timeout lowered from 60 s to 30 s. The model that actually answered is recorded in the `ai.call` usage events. 5 new unit tests; 5 of 5 live requests succeeded afterwards |
| **"Request validation failed" on the Jobs page fixed** | The skills box accepted anything, but the API allows at most **100 characters per skill** and **50 skills per list**, so a pasted sentence or long phrase made the whole job be rejected with only a generic message. Now: the skills box enforces both limits with an inline message, and splits pasted lists ("Python, SQL; Docker" or one per line) into separate skills. **Every page** now shows which field was rejected and why ("Please check: Required skills (item 3): …") instead of "Request validation failed". The backend log records the failing field and error type (never the value). 4 new frontend tests (38 total) |
| **Run and troubleshooting fixes** | Found during manual testing: **`ChunkLoadError`** in the browser (a production build had replaced the dev server's files; builds can now use a separate `.next-build` folder) and backend **`No module named 'sentry_sdk'`** (started with Windows' Python 3.11 instead of the project venv; run commands now call `..\venv\Scripts\python.exe -m …` directly). Both are in "Common problems" and `testing.md` |
| **"Continue with Google" error fixed** | Clicking it showed Supabase's raw error `{"code":400,…,"Unsupported provider: provider is not enabled"}` because Google sign-in isn't switched on in Supabase. The sign-in page now asks Supabase which methods are enabled (`frontend/lib/auth-providers.ts`) and **shows the Google button only when Google is on**; if it's switched off later, a click shows a plain message. Enabling Google is a manual step in Google Cloud + Supabase (see "Common problems"). 3 new tests |
| **Tests** | New: `dashboard.test.tsx` (checklist, numbers, viewer), skill-input limits and paste splitting, field-level error message, Gemini retry and fallback (`backend/tests/unit/test_gemini_retry.py`). Totals: **backend 301**, **frontend 41**, all passing; lint, typecheck and build clean |

---

## Summary of every phase (short version)

A quick, plain-language recap of what each phase built. The detailed sections above have the full file lists and test results.

### Phase 0: Project setup (Day 0–1) ✅
Set up the empty project so everything else has a place to live.
- Python backend (FastAPI) and web frontend (Next.js) skeletons
- Local database in Docker (PostgreSQL with the vector extension)
- `requirements.txt`, `.env.example`, first database migration
- Automatic checks on GitHub (CI) for every push

### Phase 1 / Week 1: Foundation ✅
Made the app safe to use by more than one company.
- Sign up, sign in, email confirmation, password reset (Supabase)
- Create an organization; invite teammates with roles: owner, admin, recruiter, viewer
- **Data isolation**: one organization can never see another's data, enforced in the code *and* in the database (row-level security), with an automated attack test suite
- Error messages, logging without personal data

### Phase 2 / Week 2: Recruitment workflow ✅
The everyday recruiting tool, without AI yet.
- Jobs: create, edit, open/pause/close, archive, required and preferred skills
- Resume upload (PDF): safety checks, private storage, duplicate detection
- Background worker that reads the text out of each PDF
- Candidates list and profile, pipeline board (drag between stages), stage history, notes, notifications

### Phase 3 / Week 3: AI features ✅
Added the AI, always showing its evidence and always leaving the decision to people.
- Google Gemini reads each resume into a structured profile; **every value comes with a quote from the resume**, and unsupported values are flagged
- Recruiters can correct any field; corrections always win
- AI suggests a job's skills from its description
- Match score per candidate with a clear explanation: matched and missing skills, experience, uncertain items
- Interview questions grouped by skill, which recruiters edit and approve
- Analytics page; an evaluation of the AI on 20 fictional resumes (98% skill precision)

### Phase 4 / Week 4: Quality & deployment 🟡
Made it safe, polished and ready to go online.
- Audit log of sensitive actions; permanent candidate deletion; automatic deletion after a retention period
- Rate limits against abuse; privacy checks on logs and error reports; security headers
- Landing page, loading placeholders, end-to-end browser test
- Docker image and Render setup for deployment, demo data script, generated docs
- **Left for you:** put it online (`docs/deployment.md`), test the live site, screenshots and demo video

### Phase 5 / Week 5: Beta launch 🟡
Tools to run a beta with real recruiters and learn from it.
- In-app **Feedback** button; beta terms and privacy notice pages
- Anonymous usage tracking (no personal data) and a weekly **beta report**: funnel, repeat use, failures, AI cost and speed
- Playbook: outreach messages, onboarding call script, feedback triage, GitHub issue forms, decision template (`docs/beta/`)
- **Left for you:** find 5–10 testers, onboarding calls, weekly report, decide what to build next

### Overall
| | |
|---|---|
| Phases | 6 (0–5), 57 steps. There is no Week 6: the beta decides what comes next |
| Code | All phases committed (latest `3d68b48`) |
| Tests | 301 backend + 41 frontend, all passing |
| What's left | Manual only: deploy online → run the beta |
