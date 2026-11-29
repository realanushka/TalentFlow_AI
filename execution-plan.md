# TalentFlow AI — Execution Plan

> Step-by-step build plan for the MVP and controlled beta. Derived from [`details.md`](../details.md);
> structure decisions are in [`architecture.md`](architecture.md).
>
> **Timeline:** 4 focused weeks + 1 buffer week. Estimates assume one developer; adjust to available hours.
> **North-star outcome:** 5 real users complete a real recruitment workflow (not 10 sign-ups).
>
> **How to read this file**
> 1. **Start with the [Step-by-step execution guide](#step-by-step-execution-guide-start-here).** It lists everything to do in order, with commands and checks.
> 2. Sections 1–12 are the **reference**: task tables, acceptance tests, risks. The guide links to them.
> 3. For what each file does, see [`architecture.md` → File-by-file reference](architecture.md#file-by-file-reference).

---

## 0. Scope

### In scope (MVP / beta)

- Landing page, signup/login, password reset, optional Google OAuth
- Organizations, memberships, invitations, roles, strict tenant isolation
- Job CRUD with status lifecycle and skill requirements
- PDF resume upload → private storage → text extraction → LLM structured parsing → recruiter review/correction
- Candidate profiles and applications
- Explainable candidate–job matching (rule-based + semantic)
- Pipeline with stage history, notes, reject/withdraw
- Interview question suggestions (editable, human-approved)
- Basic analytics with metric definitions
- In-app notifications
- Audit logging, candidate deletion, file validation, rate limiting
- Tests for auth, tenancy, critical workflows; deployment; docs

### Out of scope (post-beta)

DOCX, bulk processing at scale, billing/payments, email provider integration, calendar integration, public job pages, candidate portal, HR/CRM integrations.

---

## Step-by-step execution guide (start here)

Do the steps **in order**. Every step has:

- **Why**: what the step is for
- **Do**: the actions and commands (Windows PowerShell; macOS/Linux differences noted)
- **✅ Check**: how you know it worked. Don't move on until the check passes.

```text
PART 1  Prepare        Steps 1–3    (½ day)   tools, accounts, repo
PART 2  Skeleton       Steps 4–10   (1 day)   backend, database, frontend, CI running
PART 3  Week 1         Steps 11–19            login, organizations, data isolation
PART 4  Week 2         Steps 20–30            jobs, upload, candidates, pipeline
PART 5  Week 3         Steps 31–42            AI parsing, matching, interviews, analytics
PART 6  Week 4         Steps 43–52            hardening, tests, deploy, docs
PART 7  Week 5         Steps 53–57            beta users and feedback
```

---

### PART 1: Prepare

#### Step 1: Install the tools

**Why:** You need these to write, run and version the code.

**Do:** Install each tool, then open a **new** PowerShell window and check it.

| Tool | Download | Check command | Expected |
|---|---|---|---|
| Git | git-scm.com | `git --version` | 2.x |
| Node.js 20 LTS or newer | nodejs.org | `node -v` and `npm -v` | v20+ |
| Python 3.12+ | python.org (tick **"Add python to PATH"**) | `python --version` | 3.12+ |
| Docker Desktop | docker.com | `docker --version` and `docker compose version` | any recent version |
| VS Code | code.visualstudio.com | n/a | n/a |
| GitHub CLI (optional) | cli.github.com | `gh --version` | any |

Recommended VS Code extensions: Python, Pylance, ESLint, Tailwind CSS IntelliSense, Docker.

If PowerShell blocks Python virtual environments later, run this once:
```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

**✅ Check:** All the check commands print versions, and Docker Desktop shows "Engine running".

#### Step 2: Create accounts and collect keys

**Why:** Login, file storage and AI run on hosted services.

**Do:**

1. **GitHub:** sign up, then create an empty repo named `talentflow-ai`. Don't add a README; you already have one.
2. **Supabase** (supabase.com), then **New project**:
   - Save the database password somewhere safe.
   - **Project Settings → API**: copy the **Project URL**, the **anon public key** and the **service_role key**. The service_role key is secret and must never go in the frontend.
   - **Authentication → Providers**: make sure Email is enabled.
   - **Authentication → URL Configuration**: set Site URL to `http://localhost:3000` and add `http://localhost:3000/auth/callback` to Redirect URLs.
   - **Storage → New bucket**: name it `resumes` and leave **Public turned OFF**.
   - **Database → Extensions**: enable `vector`.
3. **LLM provider**: pick one, for example Groq (free tier), OpenAI or Anthropic. Create an API key and **set a monthly spending limit** in its dashboard. You won't need it until Week 3.
4. **Render** (render.com) and **Sentry** (sentry.io): create accounts now; you'll use them in Week 4.

Store every key in a password manager or a private note. **Never paste keys into code files.**

**✅ Check:** You have the Supabase URL, anon key and service_role key, and the `resumes` bucket is private.

#### Step 3: Turn the folder into a Git repository

**Why:** Version history, and backups on GitHub.

**Do** (in `D:\TalentFlow`):
```powershell
git init
git branch -M main
```
Create `.gitignore` in the project root with at least:
```gitignore
# secrets
.env
.env.*
!.env.example
# python
.venv/
__pycache__/
*.pyc
.pytest_cache/
.mypy_cache/
.ruff_cache/
# node
node_modules/
.next/
out/
# misc
*.log
.DS_Store
# never commit real resumes
backend/uploads/
```
Then:
```powershell
git add .
git commit -m "docs: project specification, architecture, execution plan"
git remote add origin https://github.com/<your-username>/talentflow-ai.git
git push -u origin main
```

**✅ Check:** Your GitHub repo shows `README.md`, `details.md` and `docs/`.

---

### PART 2: Project skeleton (Phase 0)

#### Step 4: Create the backend skeleton

**Why:** You need a running FastAPI server before adding features.

**Do:**
```powershell
mkdir backend
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1          # macOS/Linux: source .venv/bin/activate
```
Create `backend/pyproject.toml`:
```toml
[project]
name = "talentflow-backend"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
  "fastapi", "uvicorn[standard]", "pydantic-settings", "email-validator",
  "sqlalchemy[asyncio]", "asyncpg", "alembic", "pgvector",
  "pyjwt[crypto]", "httpx", "python-multipart",
  "pymupdf", "pdfplumber", "slowapi", "sentry-sdk[fastapi]",
]

[project.optional-dependencies]
dev = ["pytest", "pytest-asyncio", "ruff", "mypy"]

[tool.setuptools.packages.find]
include = ["app*"]

[tool.pytest.ini_options]
asyncio_mode = "auto"
```
Install the dependencies and create the folders described in [architecture.md §4](architecture.md#4-repository-structure):
```powershell
pip install -e ".[dev]"
mkdir app, app\core, app\api, app\api\v1, app\models, app\schemas, app\repositories, app\services, app\ai, app\storage, app\workers, tests
```
Add an empty `__init__.py` to every folder inside `app\`. Then create `app/main.py`:
```python
from fastapi import FastAPI

app = FastAPI(title="TalentFlow AI API", version="0.1.0")

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```
Run it:
```powershell
uvicorn app.main:app --reload
```

**✅ Check:** http://localhost:8000/health shows `{"status":"ok"}` and http://localhost:8000/docs opens Swagger.

#### Step 5: Start a local database with Docker

**Why:** You develop against a local Postgres that has pgvector. Supabase is used only for Auth and Storage during development.

**Do:** Create `docker-compose.yml` in the project root:
```yaml
services:
  db:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_USER: talentflow
      POSTGRES_PASSWORD: talentflow
      POSTGRES_DB: talentflow
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
volumes:
  pgdata:
```
```powershell
docker compose up -d db
docker compose ps
```

**✅ Check:** The `db` container shows status `running`.

#### Step 6: Configure backend settings and environment

**Why:** Keys and URLs come from environment variables, never from code.

**Do:**
1. Create `.env.example` in the root, listing every variable from the README with empty values. This file **is** committed.
2. Copy it to `backend/.env` and fill in the real values. This file is **never** committed.
   ```env
   DATABASE_URL=postgresql+asyncpg://talentflow:talentflow@localhost:5432/talentflow
   SUPABASE_URL=https://<project>.supabase.co
   SUPABASE_JWKS_URL=https://<project>.supabase.co/auth/v1/.well-known/jwks.json
   SUPABASE_SERVICE_ROLE_KEY=...
   STORAGE_BUCKET=resumes
   CORS_ORIGINS=http://localhost:3000
   MAX_UPLOAD_MB=10
   ```
3. Create `app/core/config.py`, a `Settings` class (pydantic-settings) that reads these variables.
4. Create `app/core/db.py`, which sets up the async SQLAlchemy engine and a `get_db` session dependency.
5. In `app/main.py`, add CORS middleware that uses `settings.CORS_ORIGINS`.

**✅ Check:** The server still starts, and a deliberately missing required variable produces a clear error.

#### Step 7: Set up database migrations (Alembic)

**Why:** Every database change is a versioned, repeatable migration file.

**Do** (inside `backend/`, with the venv active):
```powershell
alembic init -t async migrations
```
- In `migrations/env.py`, read the URL from `settings.DATABASE_URL` and set `target_metadata = Base.metadata`, importing `app.models`.
- Create `app/models/base.py` with `Base`, a UUID primary-key mixin, a timestamps mixin and an `OrgOwnedMixin`.
- Create a first migration that runs `CREATE EXTENSION IF NOT EXISTS vector;`.
```powershell
alembic revision -m "enable pgvector"
alembic upgrade head
```

**✅ Check:** `alembic current` shows the revision, and running `docker compose exec db psql -U talentflow -c "\dx"` lists `vector`.

#### Step 8: Create the frontend skeleton

**Why:** You need a running Next.js app before building screens.

**Do** (from the project root):
```powershell
npx create-next-app@latest frontend --ts --tailwind --eslint --app --no-src-dir --import-alias "@/*" --use-npm
cd frontend
npm install @supabase/supabase-js @tanstack/react-query
npm install -D openapi-typescript vitest @testing-library/react jsdom @playwright/test prettier
npx shadcn@latest init
```
Create `frontend/.env.local`:
```env
NEXT_PUBLIC_SUPABASE_URL=https://<project>.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=...
NEXT_PUBLIC_API_URL=http://localhost:8000
```
Create the empty folders `components/`, `hooks/`, `lib/` and `services/`, plus the route groups `app/(marketing)`, `app/(auth)` and `app/(app)`. See [architecture.md §4](architecture.md#4-repository-structure).
```powershell
npm run dev
```

**✅ Check:** http://localhost:3000 loads the starter page.

#### Step 9: Add continuous integration (GitHub Actions)

**Why:** Every push is automatically linted and tested, which catches breakage early.

**Do:** Create `.github/workflows/ci.yml` with two jobs:
- **backend:** set up Python 3.12, `pip install -e ".[dev]"`, then run `ruff check .`, `mypy app` and `pytest`. Add a `pgvector/pgvector:pg16` service container for the tests.
- **frontend:** set up Node 20, `npm ci`, then run `npm run lint`, `npx tsc --noEmit` and `npm run test`.

**✅ Check:** After pushing, the **Actions** tab on GitHub shows a green tick.

#### Step 10: Commit the skeleton

```powershell
git checkout -b chore/project-skeleton
git add .
git commit -m "chore: backend, frontend, docker and CI skeleton"
git push -u origin chore/project-skeleton
```
Open a Pull Request on GitHub, wait for CI to pass, then merge it. From now on, **every step happens on its own branch** (see [Daily workflow](#daily-workflow-repeat-for-every-step)).

**✅ Check:** `main` contains the skeleton and CI is green. **Phase 0 is done.**

---

### PART 3: Week 1, Foundation (login, organizations, isolation)

Detailed task list: [§3 Phase 1](#3-phase-1--foundation-week-1).

#### Step 11: Create the identity tables
**Why:** Store users, organizations, memberships, invitations and audit logs.
**Do:** Write the models `app/models/user.py`, `organization.py` (Organization, Membership, Invitation) and `audit_log.py`, then:
```powershell
alembic revision --autogenerate -m "identity tables"
alembic upgrade head
```
**✅ Check:** The tables exist in the database, with unique constraints on `memberships(organization_id, user_id)` and `users(email)`.

#### Step 12: Verify Supabase logins on the backend
**Why:** The backend must trust only valid Supabase tokens.
**Do:** Write `app/core/security.py`, which fetches and caches the JWKS, verifies the token's signature, expiry and audience, and returns the user id. Write `app/api/deps.py::get_current_user`, which also creates the local `users` row on first login. Add `GET /api/v1/me`.
**✅ Check:** `/me` returns `401` with no token or a bad token, and returns your user with a token copied from a logged-in frontend session.

#### Step 13: Add tenant context and roles
**Why:** Every request must know which organization the user is acting in and what they're allowed to do.
**Do:**
- `app/core/tenancy.py`: reads `X-Org-Id`, looks up the membership and returns `TenantContext(user_id, org_id, role)`. If there's no membership it returns **404**.
- `app/core/permissions.py`: holds the role-to-permission map from [architecture §6.3](architecture.md#63-roles-initial) and provides `require_permission("jobs:write")`.
- `app/repositories/base.py`: `TenantScopedRepository`, which adds `organization_id` to every query.

**✅ Check:** Unit tests cover these cases: member gets 200, non-member gets 404, viewer attempting a write gets 403.

#### Step 14: Turn on Row Level Security
**Why:** It's a second safety net in case application code forgets a filter.
**Do:** In a migration:
- Create a database role `talentflow_app` without `BYPASSRLS`. The backend connects as this role.
- For each organization-owned table, run `ENABLE ROW LEVEL SECURITY`, then `FORCE ROW LEVEL SECURITY`, then create the policy from [architecture §6.2](architecture.md#62-defense-in-depth).
- In `core/db.py`, run `SET LOCAL app.org_id = '<org>'` at the start of each request's transaction.

**✅ Check:** A test that queries `audit_logs` without the `organization_id` filter still returns only the current organization's rows.

#### Step 15: Build the organization and invitation APIs
**Do:** Write `api/v1/organizations.py` and `api/v1/invitations.py`, with `services/organizations/service.py` and `invitations.py`. Endpoints: create org (the caller becomes owner), get current org, invite, accept, list members, remove member and change role. Store invite tokens **hashed**, with a 7-day expiry. Write an audit event for every membership or role change.
**✅ Check:** In Swagger, create an org, invite a second user, accept the invite as that user, and see both in the member list.

#### Step 16: Add error handling and logging
**Do:** Write `core/errors.py` (problem+json responses with a stable `code`) and `core/logging.py` (JSON logs that never include emails, phone numbers, tokens or resume text). Initialize Sentry only if `SENTRY_DSN` is set.
**✅ Check:** Calling an unknown job id returns `{"type":…, "title":…, "status":404, "code":"not_found"}`.

#### Step 17: Build the frontend auth pages
**Do:** Write `lib/supabase.ts`, then the pages `app/(auth)/login`, `signup`, `forgot-password` and `reset-password`, the route `auth/callback`, and the page `invite/[token]`.
**✅ Check:** You can sign up, receive the verification email, log in, log out and reset your password.

#### Step 18: Build the app shell and organization setup
**Do:**
- `app/(app)/layout.tsx`: redirects to `/login` when there's no session, then loads `/me`.
- `lib/org-context.tsx` and `lib/api-client.ts`: the client attaches `Authorization` and `X-Org-Id` to every request.
- `app/(app)/onboarding/page.tsx`: lets a user with no organization create one.
- Sidebar, topbar, organization switcher and an empty dashboard.
- Add the npm script `"gen:api": "openapi-typescript http://localhost:8000/openapi.json -o lib/api-types.ts"`.

**✅ Check:** A new user lands on onboarding, creates an org and sees the dashboard. Switching organizations reloads the data.

#### Step 19: Write the cross-organization isolation tests
**Why:** This is the most important test suite in the project.
**Do:** Write `tests/conftest.py` with fixtures for `org_a`, `org_b`, `user_a` and `user_b`, then `tests/tenancy/test_cross_org_access.py`, parametrized over every endpoint: user A attempts to read, update and delete org B's ids and must get **404**.
**✅ Check:** `pytest tests/tenancy` passes and CI is green. **The Week 1 exit criteria ([§3](#3-phase-1--foundation-week-1)) are met.**

---

### PART 4: Week 2, Recruitment workflow

Detailed task list: [§4 Phase 2](#4-phase-2--recruitment-workflow-week-2).

#### Step 20: Create the recruitment tables
**Do:** Write the models `job.py`, `candidate.py`, `document.py`, `application.py` (Application, StageHistory, Note), `processing_job.py` and `notification.py`. Each one gets `organization_id`, foreign keys, indexes and an RLS policy in the same migration.
**✅ Check:** `alembic upgrade head` works and the tenancy RLS test covers the new tables.

#### Step 21: Build job CRUD
**Do:** Write `api/v1/jobs.py`, `services/jobs/service.py` and `repositories/jobs.py`. Support list (search and status filter), create, get, update, change status (draft, open, paused or closed) and archive. Required and preferred skills are stored in `job_skills`.
**✅ Check:** Swagger supports the full lifecycle, and the tenancy tests are extended to jobs.

#### Step 22: Build the jobs screens
**Do:** Write `app/(app)/jobs/page.tsx`, `jobs/new`, `jobs/[jobId]` and `jobs/[jobId]/edit`, plus `components/jobs/*`.
**✅ Check:** You can create, edit and close a job from the browser.

#### Step 23: Build the file storage adapter
**Do:** Write `storage/supabase_storage.py` (upload, delete and a signed URL that expires in 5 minutes or less) and `storage/paths.py`, which builds `org/{org_id}/candidates/{candidate_id}/{document_id}.pdf`.
**✅ Check:** A test file uploaded through it shows up in the private bucket, and its signed URL stops working after it expires.

#### Step 24: Build the upload endpoint with validation
**Do:** Write `services/documents/validation.py`. It accepts only the `.pdf` extension, requires the first bytes to be `%PDF-`, enforces size ≤ `MAX_UPLOAD_MB` and a page cap, and computes a sha256 hash. `POST /documents/upload` stores the file, creates a `documents` row with status `uploaded`, queues processing and returns **202**. A duplicate sha256 in the same organization reuses the existing document.
**✅ Check:** A `.exe` renamed to `.pdf` is rejected, an 11 MB file is rejected, and uploading the same PDF twice creates one document.

#### Step 25: Build the background worker
**Do:** Write `workers/queue.py` (enqueue, and claim with `FOR UPDATE SKIP LOCKED`), `workers/runner.py` (an asyncio loop started at app startup, with retries and exponential backoff) and `workers/tasks/__init__.py` (the task registry).
**✅ Check:** A queued dummy task runs, and a failing task retries and then ends as `failed` with `last_error` set.

#### Step 26: Extract text from PDFs
**Do:** Write `ai/extraction/pdf_text.py` (PyMuPDF first, pdfplumber as fallback), `ai/extraction/normalize.py` and `workers/tasks/parse_document.py` (stage 1: text only). A PDF with no text layer fails with `no_text_layer`.
**✅ Check:** After uploading a synthetic resume, the status moves `uploaded → processing → parsed` and the text is stored.

#### Step 27: Build candidates, applications and the pipeline APIs
**Do:** Write `api/v1/candidates.py` (search by name, email or skill), `api/v1/applications.py` and `api/v1/pipeline.py`. A stage change requires `expected_stage`, writes `stage_history` and an audit event, and lets you reject or withdraw with a reason. Add `api/v1/notes.py`.
**✅ Check:** You can move an application through every stage, and the history shows who made each change and when.

#### Step 28: Add in-app notifications
**Do:** Write `services/notifications/service.py`, which creates notifications for invitations, new applications and stage changes, plus `api/v1/notifications.py`.
**✅ Check:** Moving a candidate creates a notification for the other members of the organization.

#### Step 29: Build the upload, candidate and pipeline screens
**Do:** Write `jobs/[jobId]/upload` (drag-and-drop, with per-file status via `hooks/use-document-status.ts`), `candidates/page.tsx`, `candidates/[candidateId]` (resume viewer through a signed URL, text, notes and history) and `pipeline/page.tsx` (a kanban board with drag-and-drop).
**✅ Check:** The full manual flow works in the browser.

#### Step 30: Extend the isolation tests and close Week 2
**Do:** Add every new endpoint to the tenancy suite, including the signed-URL and upload endpoints.
**✅ Check:** CI is green. **The Week 2 exit criteria ([§4](#4-phase-2--recruitment-workflow-week-2)) are met.**

---

### PART 5: Week 3, AI features

Detailed task list: [§5 Phase 3](#5-phase-3--ai-features-week-3).

#### Step 31: Build the AI provider adapters
**Do:** Write `ai/llm/base.py` (the `LLMClient` protocol), one real adapter such as `ai/llm/groq_client.py` or `openai_client.py`, and `ai/llm/fake.py` for tests. Write the matching embedding files in `ai/embeddings/`. Install the provider's SDK and add `LLM_*` and `EMBEDDING_*` to `.env`.
**✅ Check:** A small script returns a structured response from the real provider, and the tests use the fake one.

#### Step 32: Write the resume schema and prompt
**Do:** Write `schemas/ai/parsed_resume.py` (see [architecture §8.2](architecture.md#82-resume-parsing-pipeline)) and `ai/prompts/resume_parse/v1.md`. The prompt must:
- use null for missing values
- quote the resume verbatim as evidence
- **never** extract protected characteristics

**✅ Check:** Unit tests confirm that valid JSON passes and malformed JSON raises a validation error.

#### Step 33: Plug parsing into the worker
**Do:** Write `ai/extraction/parse_resume.py`: call the LLM, validate with Pydantic, retry once with the validation errors, and otherwise fail. Write `ai/extraction/evidence.py`, which flags any value whose evidence isn't found in the text. Extend `parse_document` to save the profile and skills with `source='extracted'` and the prompt and model versions. Cache results by sha256, prompt version and model.
**✅ Check:** Uploading a synthetic resume produces a structured profile, and an invented value with no evidence is flagged.

#### Step 34: Let recruiters review and correct fields
**Do:** Add `PATCH /candidates/{id}`, which writes to `profile_verified_json` with `source='recruiter'`. In the frontend, write `components/candidates/profile-editor.tsx` and `extracted-field.tsx`, which show evidence and confidence.
**✅ Check:** An edited field persists and takes precedence over the extracted value.

#### Step 35: Extract job criteria
**Do:** Write `schemas/ai/job_criteria.py`, `ai/prompts/job_criteria/v1.md` and `POST /jobs/{id}/criteria/extract`. The recruiter confirms the suggestions, which are then saved into `job_skills`.
**✅ Check:** Pasting a job description shows suggested required and preferred skills that the recruiter can edit.

#### Step 36: Normalize skills
**Do:** Write `services/matching/skills.py` with lowercasing, trimming and a synonym map (js → javascript, k8s → kubernetes, and so on).
**✅ Check:** Unit tests for the synonym cases pass.

#### Step 37: Generate embeddings
**Do:** Add the embedding tables and columns (`vector(N)`) in a migration. Write `workers/tasks/embed_candidate.py` and `embed_job.py`, which run only when the text has changed.
**✅ Check:** Embedding rows exist, and re-saving an unchanged job doesn't call the embedding API.

#### Step 38: Build scoring and explanations
**Do:** Write `services/matching/config.py` (the v1 weights), `scoring.py`, `explain.py`, `service.py` and `workers/tasks/compute_match.py`. Add `POST` and `GET /applications/{id}/match`. A match is queued automatically when an application is created. Store `scoring_version`, `model_version` and `prompt_version`.
**✅ Check:** A match result includes the score, the breakdown by part, matched skills with evidence, missing required skills and uncertain items.

#### Step 39: Build the match view
**Do:** Write `app/(app)/applications/[applicationId]/page.tsx` and `components/matching/*`. It shows a score band, a bar for each part of the score, skill lists, evidence and an "assistance signal" disclaimer.
**✅ Check:** A recruiter can see *why* a candidate matched and what's missing.

#### Step 40: Add the interview assistant
**Do:** Write `schemas/ai/interview_questions.py`, `ai/prompts/interview_questions/v1.md`, `services/interviews/service.py`, `api/v1/interviews.py` and the `interviews/` screens. Questions are grouped by competency and can be edited and approved.
**✅ Check:** You can generate questions, edit them, approve them and see them in the interview workspace.

#### Step 41: Add basic analytics
**Do:** Write `services/analytics/metrics.py`, `api/v1/analytics.py` and `app/(app)/analytics/page.tsx`. Each metric has its definition in a tooltip, and any metric with fewer than 5 data points shows "not enough data".
**✅ Check:** The numbers match a hand count on the demo data.

#### Step 42: Run the first AI evaluation
**Do:** Create about 20 synthetic resumes and 3 jobs with hand-written labels in `scripts/labeled_data/`. Run `scripts/eval_parsing.py` and `scripts/eval_matching.py`, and record the results in `docs/matching-methodology.md`.
**✅ Check:** Baseline numbers are recorded with their versions. **The Week 3 exit criteria ([§5](#5-phase-3--ai-features-week-3)) are met.**

---

### PART 6: Week 4, Quality and deployment

Detailed task list: [§6 Phase 4](#6-phase-4--quality--deployment-week-4).

| Step | Do | ✅ Check |
|---|---|---|
| **43. Audit everything sensitive** | Add audit events for stage changes, deletions, document access and role changes | `/audit-logs` shows them for admins only |
| **44. Candidate deletion** | Write `services/candidates/deletion.py` (deletes the candidate's rows, embeddings, matches and storage file) and `workers/tasks/purge_retention.py` | After deleting, the file is gone from the bucket |
| **45. Rate limits and caps** | Add `core/rate_limit.py` for upload, AI and invite endpoints, plus `ORG_DAILY_PROCESSING_LIMIT` | The limit returns 429 with a clear message |
| **46. Privacy review** | Check logs and Sentry for emails, phone numbers and resume text | A test that searches captured logs finds none |
| **47. Test coverage** | Add unit, integration and tenancy tests, plus `frontend/tests/e2e/golden-path.spec.ts` (Playwright: sign up, create a job, upload, view the match, move the stage) | CI is green |
| **48. UX polish** | Add empty states, error states with Retry, and loading skeletons | Every failure shows a message and a way forward |
| **49. Landing page** | Write `app/(marketing)/page.tsx` with hero, problem, features, how it works, beta, privacy and FAQ sections | Lighthouse check looks reasonable on mobile |
| **50. Production setup** | Create a production Supabase project with a private bucket, RLS and the vector extension. On Render, deploy the backend as a Docker web service with `alembic upgrade head` as the pre-deploy command and the frontend as a static site. Set production environment variables, the CORS allowlist and provider spend alerts | The live URL works over HTTPS |
| **51. Demo data** | Write `scripts/seed_demo_data.py` (synthetic only) | The demo organization looks realistic |
| **52. Docs and demo video** | Finish the README, screenshots, `database-schema.md`, `api-design.md` and `matching-methodology.md`; record a 2–3 minute video of the full workflow | Acceptance tests A1–A11 ([§8](#8-beta-acceptance-tests)) pass **on production** |

---

### PART 7: Week 5, Beta launch

| Step | Do | ✅ Check |
|---|---|---|
| **53. Find testers** | Contact 15–20 independent recruiters, small agencies, startup HR people and placement consultancies, aiming for 5–10 testers across 2–3 organizations | 5+ testers say yes |
| **54. Onboard** | Send the demo video, beta terms, privacy notice and a feedback form, and run a 15-minute walkthrough call | Each tester creates an organization |
| **55. Observe** | Track workflow completion: job created, resume parsed, match viewed, stage moved | The dashboard or SQL query shows the funnel |
| **56. Collect feedback** | Hold weekly calls and sort feedback into bugs, UX issues and feature requests (GitHub Issues) | The issue list is prioritized |
| **57. Decide what's next** | Look at completions, repeat use, failure rate, AI cost per resume and p95 latency, then pick the next roadmap items | A written decision is in `docs/` |

---

### Daily workflow (repeat for every step)

```powershell
# 1. start from fresh main
git checkout main
git pull

# 2. one branch per step
git checkout -b feat/step-21-jobs-crud

# 3. run things locally
docker compose up -d db
cd backend; .venv\Scripts\Activate.ps1; uvicorn app.main:app --reload    # terminal 1
cd frontend; npm run dev                                                  # terminal 2

# 4. build, then test
pytest                     # backend
npm run test               # frontend

# 5. commit and push
git add .
git commit -m "feat(jobs): job CRUD with status lifecycle"
git push -u origin feat/step-21-jobs-crud
# 6. open a PR, wait for CI to pass, merge
```

Rules:
- Every new organization-scoped endpoint ships with a tenancy test **in the same PR**.
- Every new organization-owned table ships with its RLS policy **in the same migration**.
- After changing backend models, run `alembic revision --autogenerate` and then `alembic upgrade head`.
- After changing backend endpoints, run `npm run gen:api` in the frontend.
- Commit only synthetic data. Never commit `.env` files, keys or real resumes.

### Common problems

| Problem | Fix |
|---|---|
| `Activate.ps1 cannot be loaded` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `connection refused` to Postgres | Start Docker Desktop, then `docker compose up -d db` |
| Browser shows a CORS error | Add the frontend URL to `CORS_ORIGINS` and restart the backend |
| `/me` returns 401 with a valid login | Check `SUPABASE_JWKS_URL` and that the frontend sends `Authorization: Bearer <access_token>` |
| Migration says the table already exists | You edited the DB by hand. Reset the local DB with `docker compose down -v`, then `alembic upgrade head` |
| PDF parsed but text is empty | It's a scanned PDF with no text layer. This is expected (OCR is on the roadmap) |
| Free Render backend slow on first request | It's a cold start after sleeping, which is expected on the free tier |

---

## 1. Phase overview

| Phase | Week | Theme | Exit deliverable |
|---|---|---|---|
| 0 | Day 0–1 | Setup | Repo, tooling, CI, local stack running |
| 1 | Week 1 | Foundation | Users securely access an org workspace; tenancy enforced & tested |
| 2 | Week 2 | Recruitment workflow | Jobs, resume upload, text extraction, candidates, pipeline |
| 3 | Week 3 | AI features | Parsing, matching with explanations, interview questions, analytics |
| 4 | Week 4 | Quality & launch | Hardened, tested, deployed, documented MVP |
| 5 | Week 5 | Buffer + beta | Fixes, beta onboarding, feedback loop |

```text
Wk:   0    1         2         3         4         5
      ├Setup┤
           ├──Foundation──┤
                     ├──Workflow──┤
                               ├───AI────┤
                                         ├─Quality/Deploy─┤
                                                   ├─Beta & feedback─┤
```

---

## 2. Phase 0 — Project setup (Day 0–1)

| # | Task | Done when |
|---|---|---|
| 0.1 | `git init`, create GitHub repo `talentflow-ai`, add `.gitignore`, `LICENSE`, `README.md` | Repo pushed |
| 0.2 | Scaffold `frontend/` (Next.js + TS + Tailwind + ESLint + Prettier) | `npm run dev` works |
| 0.3 | Scaffold `backend/` (FastAPI, `pyproject.toml`, ruff, mypy, pytest) with `/health` | `uvicorn` serves `/health` |
| 0.4 | `docker-compose.yml` with `pgvector/pgvector:pg16`, backend, frontend | `docker compose up` runs all |
| 0.5 | Create Supabase project (Auth + private `resumes` bucket); enable `vector` extension | Keys in local `.env` |
| 0.6 | `.env.example` for both apps | All vars documented |
| 0.7 | GitHub Actions CI: lint, typecheck, test for FE and BE | CI green on PR |
| 0.8 | Create `docs/` skeletons (`database-schema.md`, `api-design.md`, `matching-methodology.md`) | Files committed |

---

## 3. Phase 1 — Foundation (Week 1)

**Goal:** A user can sign up, create/join an organization, and only ever see that organization's data.

| # | Task | Module | Notes |
|---|---|---|---|
| 1.1 | `core/config.py`, `core/db.py` (async SQLAlchemy), Alembic init | core | |
| 1.2 | Migrations: `users`, `organizations`, `memberships`, `invitations`, `audit_logs` | models | UUID PKs, FKs, indexes, unique constraints |
| 1.3 | JWT verification against Supabase JWKS; upsert local `users` on first call | auth | `GET /me` |
| 1.4 | `TenantContext` dependency (JWT user + `X-Org-Id` → membership lookup) | core/tenancy | 404 when not a member |
| 1.5 | Role → permission map, `require_permission()` dependency | core/permissions | owner/admin/recruiter/viewer |
| 1.6 | `TenantScopedRepository` base class | repositories | No unscoped methods |
| 1.7 | RLS policies migration + `SET LOCAL app.org_id` per request; non-bypass DB role | migrations/core | |
| 1.8 | Org endpoints: create, get current, invite, accept invite, list/remove members, change role | organizations | Invite tokens hashed, expiring |
| 1.9 | Audit service + events for membership/role changes | audit | No PII in metadata |
| 1.10 | Error handling (problem+json), structured logging, Sentry hook | core | |
| 1.11 | FE: Supabase auth pages (signup, login, reset, accept-invite) | frontend | |
| 1.12 | FE: `(app)` layout guard, `OrgProvider`, `api-client.ts`, org setup screen, sidebar shell, empty dashboard | frontend | |
| 1.13 | OpenAPI → `api-types.ts` generation script | tooling | |
| 1.14 | **Tenancy test harness**: fixtures for Org A / Org B users; parametrized cross-org tests | tests/tenancy | Grows with every new endpoint |

**Exit criteria**

- [ ] Register, verify email, login, reset password work
- [ ] Create org; invite a teammate; teammate accepts and sees the org
- [ ] User of Org A gets 404 on every Org B resource (automated)
- [ ] RLS blocks cross-org rows even with a buggy query (test by disabling app filter in a test)

---

## 4. Phase 2 — Recruitment workflow (Week 2)

**Goal:** Recruiters create jobs, upload resumes, see extracted text, and move candidates through a pipeline.

| # | Task | Module | Notes |
|---|---|---|---|
| 2.1 | Migrations: `jobs`, `job_skills`, `candidates`, `candidate_skills`, `documents`, `applications`, `stage_history`, `notes`, `processing_jobs`, `notifications` | models | `organization_id` on all, RLS on all |
| 2.2 | Job CRUD + status lifecycle (draft/open/paused/closed) + archive | jobs | |
| 2.3 | Candidate CRUD + search (name/email/skill) + filters | candidates | dedupe on `(org_id, lower(email))` |
| 2.4 | Storage adapter: upload to `org/{org}/candidates/{cand}/{doc}.pdf`, signed URLs ≤ 5 min | storage | |
| 2.5 | Upload endpoint: extension + magic bytes + size ≤ 10 MB + page cap; sha256 dedupe | documents | Returns `202` + status |
| 2.6 | DB-backed queue (`SKIP LOCKED`), worker loop with retries/backoff, started on app startup | workers | Concurrency 1 |
| 2.7 | `parse_document` task stage 1: PyMuPDF text extraction (+ pdfplumber fallback), normalization, store `extracted_text` | ai/extraction | Mark `no_text_layer` failures clearly |
| 2.8 | Applications + stage transitions with `expected_stage`, stage history, reject/withdraw with reason | pipeline | Audit every change |
| 2.9 | Notes on applications | notes | |
| 2.10 | In-app notifications: invitation, new application, stage change | notifications | |
| 2.11 | FE: jobs list (search/filter) + create/edit + job detail with applicants | frontend | |
| 2.12 | FE: upload screen (drag-drop, per-file status polling) | frontend | |
| 2.13 | FE: candidate list + profile (resume viewer via signed URL, raw text, notes, history) | frontend | |
| 2.14 | FE: pipeline kanban (filter by job, drag between stages) | frontend | |
| 2.15 | Extend tenancy tests to all new endpoints, incl. signed-URL and upload paths | tests | |

**Exit criteria**

- [ ] Create job → upload PDF → status goes `uploaded → processing → parsed` → text visible
- [ ] Re-uploading the same PDF does not reprocess it
- [ ] Non-PDF / oversized / spoofed-MIME files rejected with clear error
- [ ] Move candidate through all stages; history shows who and when
- [ ] Tenancy suite green for all Week 2 endpoints

---

## 5. Phase 3 — AI features (Week 3)

**Goal:** Core AI-assisted workflow works end to end, with evidence and human override.

| # | Task | Module | Notes |
|---|---|---|---|
| 3.1 | `LLMClient` + `EmbeddingClient` protocols and one provider adapter each; fake adapters for tests | ai | Choose provider after checking current pricing/terms |
| 3.2 | Versioned prompt `prompts/resume_parse/v1` (no protected traits, null when absent, verbatim evidence) | ai/prompts | |
| 3.3 | `ParsedResume` Pydantic schema; parse → validate → one retry with validation errors → fail | ai/extraction | |
| 3.4 | Evidence verification: drop/flag values whose evidence snippet isn't in the text | ai/extraction | |
| 3.5 | Persist candidate profile + skills (`source='extracted'`) with prompt/model versions; cache by sha256+prompt+model | candidates | |
| 3.6 | Recruiter correction endpoint/UI → `profile_verified_json`, `source='recruiter'` | candidates/frontend | Verified always wins |
| 3.7 | Job criteria extraction (`JobCriteria` schema) → recruiter confirms into `job_skills` | jobs | |
| 3.8 | Skill normalization + synonym map | matching/skills | Unit-tested |
| 3.9 | Embeddings for job & candidate (on create/change only); pgvector columns | matching | |
| 3.10 | Scoring v1 (weights in config, versioned) + explanation builder (matched, missing required, experience evidence, uncertain items, summary) | matching | Store `scoring_version` |
| 3.11 | Match endpoints + auto-enqueue on application creation | matching | |
| 3.12 | FE: AI match view (band + score, component bars, matched/missing skills, evidence, uncertainty, "assistance signal" disclaimer) | frontend | |
| 3.13 | FE: candidate profile evidence highlighting + edit fields | frontend | |
| 3.14 | Interview question suggestions grouped by competency, follow-ups, candidate summary; edit + approve | interviews | Job-related only |
| 3.15 | Analytics overview: open jobs, applicants, by stage, per job, interview→offer, time-in-stage; sample-size guards (`n < 5` → "not enough data") | analytics | Metric definitions shown in UI tooltips |
| 3.16 | `scripts/eval_parsing.py` + `scripts/eval_matching.py` with synthetic labeled set (≥ 20 resumes, ≥ 3 jobs) | scripts | Record results in `matching-methodology.md` |

**Exit criteria**

- [ ] Upload → structured profile with evidence in < ~1 min for a typical resume
- [ ] Invalid LLM output never reaches the DB
- [ ] Recruiter edits persist and override extracted values
- [ ] Match view shows score, evidence, missing required skills, and uncertainty
- [ ] Baseline parsing precision/recall and matching agreement recorded (no claims without numbers)

---

## 6. Phase 4 — Quality & deployment (Week 4)

| # | Task | Notes |
|---|---|---|
| 4.1 | Audit events for all sensitive actions (stage change, delete, document access, role change) | |
| 4.2 | Candidate hard-delete cascading to documents, embeddings, matches, storage objects; retention setting | Test that storage object is gone |
| 4.3 | Rate limiting on upload, AI, invite endpoints; per-org daily processing cap | |
| 4.4 | Log/Sentry PII scrubbing review | grep logs in tests for emails/phones |
| 4.5 | Test coverage: auth, tenancy (every endpoint), upload validation, parsing schema, scoring, stage transitions; Playwright E2E for the golden path | CI gate |
| 4.6 | UX hardening: empty states, error states with retry, loading skeletons | "Errors are visible and recoverable" |
| 4.7 | Landing page: hero, problem/solution, features, how it works, free beta, privacy & security, FAQ, contact | |
| 4.8 | Production config: env vars on Render, CORS allowlist, HTTPS, Supabase prod project, provider spend alerts | |
| 4.9 | Deploy backend (Docker on Render, Alembic pre-deploy), frontend (Render static), verify cold start behavior | |
| 4.10 | `scripts/seed_demo_data.py` with synthetic orgs/jobs/resumes | No real PII |
| 4.11 | Docs: README, architecture, API design, DB schema, matching methodology & limitations | |
| 4.12 | Screenshots + 2–3 min demo video of the golden path | |

**Exit criteria** = Beta acceptance tests (§8) all pass on production.

---

## 7. Phase 5 — Beta launch & feedback (Week 5)

| # | Task |
|---|---|
| 5.1 | Recruit 5–10 testers (independent recruiters, small agencies, startup HR, placement consultancies) across 2–3 orgs |
| 5.2 | Onboarding: short demo, beta terms, privacy notice, feedback form |
| 5.3 | Instrument (privacy-respecting) workflow completion: job created → resume parsed → match viewed → stage moved |
| 5.4 | Weekly feedback calls; triage into bugs / UX / feature requests |
| 5.5 | Track: workflow completions, repeat usage, parsing failure rate, avg AI cost per resume, p50/p95 latency |
| 5.6 | Decide next roadmap items based on evidence (DOCX, email, bulk upload, billing) |

---

## 8. Beta acceptance tests

| # | Test | Verified by |
|---|---|---|
| A1 | User can register and sign in | E2E |
| A2 | User can create or join an organization | E2E |
| A3 | Two organizations work independently | E2E + tenancy suite |
| A4 | Recruiter can create a job | E2E |
| A5 | Recruiter can upload a resume | E2E |
| A6 | System extracts and validates candidate information | Integration + manual |
| A7 | Recruiter can review an AI match explanation | E2E |
| A8 | Recruiter can move an application through the pipeline | E2E |
| A9 | Users cannot access another organization's records | Tenancy suite |
| A10 | Candidate + resume deletion per retention policy | Integration |
| A11 | Errors are visible and recoverable | Manual + E2E failure cases |

---

## 9. Definition of done (portfolio-quality beta)

- [ ] Public landing page deployed
- [ ] Signup and login work
- [ ] Organization creation and invitations work
- [ ] Tenant isolation tested
- [ ] Recruiters can create and manage jobs
- [ ] Recruiters can upload and process resumes
- [ ] Candidate profiles generated and reviewable
- [ ] AI matching produces evidence-backed explanations
- [ ] Recruiters can manage pipeline stages
- [ ] Basic analytics work
- [ ] Sensitive files private
- [ ] Error handling and audit logging implemented
- [ ] Automated tests cover critical workflows
- [ ] README, screenshots, architecture docs complete
- [ ] Live demo available
- [ ] Small group of real beta users has tested the product

---

## 10. Measurement plan

| Area | Metric | How |
|---|---|---|
| Resume parsing | Field-level precision / recall | `eval_parsing.py` vs. hand-labeled synthetic set |
| Matching | Agreement with recruiter relevance labels (e.g. Spearman / top-k agreement) | `eval_matching.py` |
| Explainability | % of displayed evidence that supports the claim | Manual review sample |
| API performance | p50 / p95 latency | Request timing middleware |
| Reliability | Processing success / failure rate by error code | `processing_jobs` stats |
| Tenant security | Cross-org test pass rate (must be 100%) | CI |
| Cost | Avg AI cost per processed resume | Token usage logged per job |
| UX | Time to complete golden-path workflow | Beta observation |

Record model, prompt and scoring versions alongside every evaluation result.

---

## 11. Risks & mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Cross-tenant data leak | Critical | Scoped repos + RLS + mandatory tenancy test per endpoint |
| LLM hallucinated fields | High | Pydantic validation, evidence verification, nulls allowed, recruiter review |
| Biased matching | High | No protected traits/proxies, evidence-based scoring, disparate-impact check, human decision |
| LLM/embedding cost overrun | Medium | Local text extraction first, caching, sha256 dedupe, per-org caps, spend alerts |
| Free-tier sleep / pause | Medium | Postgres-backed queue survives restarts; communicate "beta, no SLA" |
| Scanned PDFs (no text layer) | Medium | Clear failure state; OCR deferred to roadmap |
| Malicious uploads | Medium | Magic-byte check, size/page caps, no execution, private storage |
| Scope creep | Medium | Out-of-scope list above; validate core workflow before adding features |
| Provider terms change | Low–Med | Adapter pattern; check terms before deploy |

---

## 12. Working conventions

- Branch per task (`feat/jobs-crud`), PR into `main`, CI must pass.
- Every new org-scoped endpoint ships with a tenancy test in the same PR.
- Every migration that adds an org-owned table includes its RLS policy.
- Commit synthetic data only; never `.env`, keys, or real resumes.
- Update `docs/` in the same PR as structural changes.
