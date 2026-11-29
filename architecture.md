# TalentFlow AI — Architecture

> Source of truth for system structure, module boundaries, data flow, and security design.
> Derived from [`details.md`](../details.md). Update this file whenever a structural decision changes.

---

## 1. Architectural principles

| Principle | What it means in practice |
|---|---|
| **Modular monolith** | One FastAPI service, one Next.js app. Clear internal module boundaries; no microservices until usage justifies them. |
| **Tenant isolation first** | Every org-owned row carries `organization_id`. The active org is derived from the authenticated user's membership — never trusted from the client. Enforced in the API layer **and** by PostgreSQL RLS. |
| **AI assists, humans decide** | AI output is a suggestion with evidence. No auto-reject, no auto-ranking without review, no protected-trait inference. |
| **Async for slow work** | Parsing, embedding and matching run in the background. The API returns a status; the UI polls. |
| **Validated AI output** | Every LLM response is parsed into a Pydantic schema. Invalid output is a failed job, not silently "fixed". |
| **Versioned AI logic** | Prompt version, model name, and scoring-weight version are stored with every extraction and match result. |
| **Private by default** | Resumes live in a private bucket; access only via short-lived signed URLs. No PII in logs. |
| **Free-tier aware** | Architecture must run on Render free + Supabase free for a 5–10 user beta. No mandatory paid worker/queue. |

---

## 2. System context

```text
                    ┌──────────────────────────────┐
                    │ Recruiter / Org Admin (web)  │
                    └──────────────┬───────────────┘
                                   │ HTTPS
                    ┌──────────────▼───────────────┐
                    │ Next.js (TypeScript, Tailwind)│  Render Static Site
                    │  - Landing page (public)      │
                    │  - App dashboard (auth)       │
                    └───────┬──────────────┬────────┘
              Supabase Auth │              │ REST + Bearer JWT
              (login/signup)│              │
                    ┌───────▼──────┐ ┌─────▼───────────────────────────┐
                    │ Supabase Auth│ │ FastAPI backend (modular monolith)│ Render Web Service
                    └──────────────┘ │  Auth → Tenant ctx → RBAC → API   │
                                     │  In-process job worker            │
                                     └──┬──────────┬──────────┬──────────┘
                                        │          │          │
                         ┌──────────────▼┐  ┌──────▼──────┐ ┌─▼───────────────┐
                         │ PostgreSQL     │  │ Supabase    │ │ AI providers     │
                         │ + pgvector     │  │ Storage     │ │ (LLM, embeddings)│
                         │ + RLS          │  │ (private)   │ │ behind adapters  │
                         └────────────────┘  └─────────────┘ └──────────────────┘
```

---

## 3. Technology decisions

| Layer | Choice | Rationale |
|---|---|---|
| Frontend | Next.js (App Router) + TypeScript | Typed UI, file-based routing, static export for landing |
| Styling | Tailwind CSS + a small component kit (e.g. shadcn/ui) | Fast, consistent UI |
| Data fetching | TanStack Query + typed API client generated from OpenAPI | Caching, polling for job status, type safety end-to-end |
| Backend | Python 3.12 + FastAPI | Async, OpenAPI out of the box, Pydantic-native |
| Validation | Pydantic v2 | Request/response + LLM output schemas |
| ORM / migrations | SQLAlchemy 2.0 (async) + Alembic | Mature, explicit, migration history |
| Database | PostgreSQL (Supabase) + `pgvector` | Relational + vector in one store |
| Auth | Supabase Auth; backend verifies JWT (JWKS) | Managed password hashing, email verification, reset, Google OAuth |
| File storage | Supabase Storage, private bucket | Signed URLs, no public objects |
| Background jobs | **Phase 1:** DB-backed `processing_jobs` table + in-process worker loop. **Later:** Celery/RQ + Redis | Works on free hosting; same interface allows swapping |
| PDF extraction | PyMuPDF (primary), pdfplumber (fallback) | Local extraction before any LLM call |
| LLM | Provider adapter (OpenAI / Groq / Anthropic) | Swap providers without touching business logic |
| Embeddings | Provider adapter (hosted or local sentence-transformers) | Dimension fixed per `embedding_model_version` |
| Testing | Pytest (+ httpx, testcontainers/Postgres), Vitest + Playwright | Unit, integration, tenant-isolation, E2E |
| Observability | Sentry (FE + BE), structured JSON logs | PII-scrubbed error tracking |
| Containers | Docker + docker-compose | Reproducible local dev |

---

## 4. Repository structure

```text
talentflow-ai/
├── frontend/
│   ├── app/
│   │   ├── (marketing)/              # Public: landing, privacy, FAQ
│   │   │   └── page.tsx
│   │   ├── (auth)/                   # login, signup, reset-password, accept-invite
│   │   ├── (app)/                    # Authenticated workspace (layout enforces session)
│   │   │   ├── dashboard/
│   │   │   ├── jobs/
│   │   │   │   ├── [jobId]/
│   │   │   │   └── new/
│   │   │   ├── candidates/
│   │   │   │   └── [candidateId]/
│   │   │   ├── applications/[applicationId]/   # match view, notes, history
│   │   │   ├── pipeline/                       # kanban by stage
│   │   │   ├── interviews/
│   │   │   ├── analytics/
│   │   │   └── settings/ (team, account, usage)
│   │   └── layout.tsx
│   ├── components/
│   │   ├── ui/                       # primitives (button, dialog, table…)
│   │   ├── jobs/  candidates/  pipeline/  matching/  analytics/
│   │   └── layout/                   # sidebar, topbar, org switcher
│   ├── hooks/                        # useCurrentOrg, useJobStatus (polling)…
│   ├── lib/
│   │   ├── supabase.ts               # auth client only (no direct DB access)
│   │   ├── api-client.ts             # fetch wrapper: attaches JWT + X-Org-Id
│   │   └── api-types.ts              # generated from backend OpenAPI
│   ├── services/                     # thin typed wrappers per backend module
│   ├── public/
│   └── tests/                        # vitest unit + playwright e2e
│
├── backend/
│   ├── app/
│   │   ├── main.py                   # app factory, middleware, router mount
│   │   ├── core/
│   │   │   ├── config.py             # pydantic-settings, env vars
│   │   │   ├── db.py                 # async engine, session, RLS session vars
│   │   │   ├── security.py           # JWT verification (Supabase JWKS)
│   │   │   ├── tenancy.py            # TenantContext dependency
│   │   │   ├── permissions.py        # role → permission map, require_permission()
│   │   │   ├── errors.py             # error types + handlers (problem+json)
│   │   │   ├── logging.py            # JSON logs, PII scrubbing
│   │   │   └── rate_limit.py
│   │   ├── api/
│   │   │   └── v1/
│   │   │       ├── router.py
│   │   │       ├── me.py  organizations.py  invitations.py
│   │   │       ├── jobs.py  candidates.py  documents.py
│   │   │       ├── applications.py  matching.py  pipeline.py
│   │   │       ├── interviews.py  notes.py
│   │   │       ├── analytics.py  notifications.py  audit_logs.py
│   │   ├── models/                   # SQLAlchemy ORM models (one file per aggregate)
│   │   ├── schemas/                  # Pydantic request/response DTOs
│   │   │   └── ai/                   # ParsedResume, JobCriteria, MatchExplanation
│   │   ├── repositories/             # All DB access; every query tenant-scoped
│   │   │   └── base.py               # TenantScopedRepository
│   │   ├── services/                 # Business logic per module
│   │   │   ├── organizations/  jobs/  candidates/  documents/
│   │   │   ├── matching/
│   │   │   │   ├── skills.py         # normalization + synonym map
│   │   │   │   ├── scoring.py        # versioned weighted formula
│   │   │   │   └── explain.py        # evidence + explanation builder
│   │   │   ├── pipeline/  interviews/  analytics/  notifications/  audit/
│   │   ├── ai/
│   │   │   ├── llm/                  # LLMClient protocol + provider adapters
│   │   │   ├── embeddings/           # EmbeddingClient protocol + adapters
│   │   │   ├── prompts/              # versioned prompt templates (v1/, v2/…)
│   │   │   └── extraction/           # pdf_text.py, normalize.py, parse_resume.py
│   │   ├── storage/                  # StorageClient (Supabase), signed URLs
│   │   └── workers/
│   │       ├── queue.py              # enqueue/claim (SELECT … FOR UPDATE SKIP LOCKED)
│   │       ├── runner.py             # worker loop, retries, backoff
│   │       └── tasks/                # parse_document, embed_candidate, compute_match
│   ├── migrations/                   # Alembic (incl. RLS policies, pgvector)
│   ├── tests/
│   │   ├── unit/  integration/
│   │   ├── tenancy/                  # cross-org access test suite (must stay green)
│   │   └── fixtures/                 # synthetic resumes only
│   ├── pyproject.toml
│   └── Dockerfile
│
├── docs/
│   ├── architecture.md               # this file
│   ├── execution-plan.md
│   ├── database-schema.md
│   ├── api-design.md
│   └── matching-methodology.md       # formula, weights, eval results, limitations
├── .github/workflows/ci.yml          # lint, typecheck, tests on every push/PR
├── scripts/                          # seed_demo_data.py, eval_matching.py, eval_parsing.py
├── .env.example
├── docker-compose.yml                # postgres+pgvector, backend, frontend
├── README.md
└── LICENSE
```

### Layering rules (backend)

```text
api/v1 (HTTP, auth deps, DTOs)
   └─► services/ (business rules, transactions, audit events)
          └─► repositories/ (SQL, tenant scoping)   ai/ storage/ workers/queue
                 └─► models/
```

- `api` never touches the DB session directly; it calls services.
- `services` never build raw SQL; they call repositories.
- Repositories **require** a `TenantContext`; there is no unscoped method for org-owned tables.
- `ai/` and `storage/` are adapters behind protocols — mockable in tests.

---

### File-by-file reference

The tree above is the overview. This section lists **every file** the project will contain and **what work each one does**. When you create a file, check its description here. If you add a file that isn't listed, add a row.

**How a request travels through the files.** Example: a recruiter creates a job.

```text
frontend/app/(app)/jobs/new/page.tsx         page shows the form
  └► components/jobs/job-form.tsx            collects + validates input
      └► services/jobs.ts                    createJob(data)
          └► lib/api-client.ts               adds JWT + X-Org-Id, sends POST /api/v1/jobs
───────────────────────────── network ─────────────────────────────
backend/app/main.py                          receives request, middleware (CORS, logging)
  └► api/v1/jobs.py                          route: create_job()
      ├► api/deps.py                         get_current_user → get_tenant_context
      ├► core/permissions.py                 require_permission("jobs:write")
      ├► schemas/job.py                      validates body (JobCreate)
      └► services/jobs/service.py            business rules, transaction, audit event
          ├► repositories/jobs.py            INSERT with organization_id from context
          │    └► models/job.py              table definition
          └► services/audit/service.py       writes audit_logs row
      ◄─ schemas/job.py (JobRead)            response shape returned to the browser
```

---

#### Root files

| File | What it does |
|---|---|
| `README.md` | Front page of the repo: overview, features, setup, environment variables, testing, deployment, security. |
| `details.md` | Original product and technical specification. Requirements come from here. |
| `LICENSE` | Legal terms for using the code (e.g. MIT). Add before making the repo public. |
| `.gitignore` | Tells Git which files never to commit: `.env`, `.venv/`, `node_modules/`, `.next/`, caches, real resumes. |
| `.env.example` | Template listing every environment variable with empty or sample values. Committed so others know what to configure. Real values go in `.env` files that are never committed. |
| `docker-compose.yml` | Starts local services with one command: Postgres + pgvector (`db`), and optionally the backend and frontend containers. |
| `.github/workflows/ci.yml` | GitHub Actions pipeline. On every push/PR it installs dependencies and runs lint, type checks, backend tests (including the tenancy suite) and frontend tests. A red result blocks merging. |

#### `docs/`

| File | What it does |
|---|---|
| `architecture.md` | This file: system design, structure, file purposes, data model, security. |
| `execution-plan.md` | Step-by-step build guide, phase task lists, acceptance tests, risks. |
| `database-schema.md` | Column-by-column description of every table, its constraints, indexes and RLS policy. |
| `api-design.md` | Contract for every endpoint: method, path, permission, request body, response body, error codes. |
| `matching-methodology.md` | How the match score is calculated, current weights and versions, evaluation results, fairness checks and known limitations. |

#### `scripts/`

| File | What it does |
|---|---|
| `seed_demo_data.py` | Fills a database with **synthetic** organizations, users, jobs, candidates and applications for demos and screenshots. Never uses real people. |
| `eval_parsing.py` | Runs the resume parser over labeled synthetic resumes and reports field-level precision/recall, with the model and prompt versions used. |
| `eval_matching.py` | Runs matching over labeled job–candidate pairs and reports agreement with human relevance labels, plus a breakdown used for disparate-impact checks. |
| `labeled_data/` | Synthetic resumes (PDF), job descriptions and the hand-written "correct answers" used by the eval scripts. |

---

#### `backend/` — project files

| File | What it does |
|---|---|
| `pyproject.toml` | Python project definition: dependencies (FastAPI, SQLAlchemy, Alembic, PyMuPDF…), dev tools (pytest, ruff, mypy) and their settings. `pip install -e ".[dev]"` reads it. |
| `Dockerfile` | Builds the production backend image: installs dependencies, copies `app/`, runs `uvicorn app.main:app`. Used by Render. |
| `alembic.ini` | Alembic configuration: where migrations live and logging setup. |
| `.env` | Local secrets and settings (DB URL, Supabase keys, LLM keys). **Never committed.** |

#### `backend/app/main.py`

| File | What it does |
|---|---|
| `main.py` | Entry point. Creates the FastAPI app, sets up CORS, request logging, Sentry, the rate limiter and error handlers. Mounts `api/v1/router.py` under `/api/v1` and starts/stops the background worker on app startup/shutdown. |

#### `backend/app/core/` — shared infrastructure (no business logic)

| File | What it does |
|---|---|
| `config.py` | `Settings` class (pydantic-settings) that reads all environment variables once, validates them (types, required values) and exposes them as `settings.X`. Nothing else reads `os.environ` directly. |
| `db.py` | Creates the async SQLAlchemy engine and session factory. Provides the `get_db` dependency that opens a transaction per request and runs `SET LOCAL app.org_id / app.user_id` so PostgreSQL RLS policies know the current tenant. |
| `security.py` | Verifies Supabase JWT access tokens: downloads and caches the JWKS public keys, checks signature, expiry, issuer and audience, and returns the user id (`sub`) and email. Raises 401 on any failure. |
| `tenancy.py` | Defines `TenantContext(user_id, org_id, role)` and the dependency that builds it. Reads the `X-Org-Id` header, looks up the user's membership in that organization and returns 404 if none exists. This is the core of tenant isolation. |
| `permissions.py` | Maps each role (owner, admin, recruiter, viewer) to permissions such as `jobs:write` or `candidates:delete`. Provides `require_permission(...)`, which returns 403 when the role lacks it. |
| `errors.py` | Custom exception classes (`NotFound`, `Forbidden`, `Conflict`, `ValidationFailed`…) and handlers that turn them into RFC 7807 `application/problem+json` responses with a stable `code`. |
| `logging.py` | Structured JSON logging setup with a filter that removes emails, phone numbers, tokens and resume text from log records. Adds a request id to every log line. |
| `rate_limit.py` | Rate-limiter configuration (slowapi) and per-user or per-org limit decorators for upload, AI and invitation endpoints. |

#### `backend/app/api/` — HTTP layer (routes only)

Routes are thin. They parse input, check auth and permissions, call a service and return a schema. They contain no SQL and no business rules.

| File | What it does |
|---|---|
| `deps.py` | Shared FastAPI dependencies used by every route: `get_db`, `get_current_user` (wraps `core/security.py` and creates the local user on first login), `get_tenant_context`, pagination parameters. |
| `v1/router.py` | Collects all v1 route modules into one `APIRouter` that `main.py` mounts. |
| `v1/health.py` | `GET /health`: liveness check used by Render and uptime monitors. Optionally checks DB connectivity. |
| `v1/me.py` | `GET /me`: the logged-in user's profile plus the organizations they belong to and their role in each. The frontend calls it after login. |
| `v1/organizations.py` | Create organization, get current organization, update its settings, list members, change a member's role, remove a member. |
| `v1/invitations.py` | Create an invitation (admin), list pending invitations, revoke one, accept one by token. |
| `v1/jobs.py` | List/search/filter jobs, create, get, update, change status, archive. Also `POST /jobs/{id}/criteria/extract` for AI skill suggestions. |
| `v1/candidates.py` | Search/filter candidates, create manually, get a profile, correct extracted fields, delete a candidate (with files). |
| `v1/documents.py` | `POST /documents/upload` (multipart resume upload, returns 202), `GET /documents/{id}/status` (processing state), `GET /documents/{id}/url` (short-lived signed URL to view the PDF). |
| `v1/applications.py` | Create an application (candidate ↔ job), get an application with its candidate, job and latest match, list applications by job or stage. |
| `v1/pipeline.py` | `PATCH /applications/{id}/stage` (move stage with `expected_stage`, reason for reject/withdraw), stage history, kanban board data grouped by stage. |
| `v1/matching.py` | `POST /applications/{id}/match` (queue a new match) and `GET /applications/{id}/match` (current score, components and explanation). |
| `v1/notes.py` | List and add recruiter notes on an application. Authors can edit or delete their own notes. |
| `v1/interviews.py` | Create/update interview records (time, status, outcome, feedback). Generate AI question suggestions, then edit and approve questions. |
| `v1/analytics.py` | `GET /analytics/overview`: dashboard metrics, each with its definition and sample size. |
| `v1/notifications.py` | List the current user's notifications and mark them read. |
| `v1/audit_logs.py` | `GET /audit-logs`: filterable list of audit events, admins and owners only. |

#### `backend/app/models/` — database tables (SQLAlchemy ORM)

Each file defines Python classes that map to tables. Alembic reads them to generate migrations.

| File | What it does |
|---|---|
| `__init__.py` | Imports every model so Alembic autogenerate can see them all. |
| `base.py` | `Base` declarative class and reusable mixins: `UUIDPrimaryKey`, `Timestamps` (`created_at`, `updated_at`) and `OrgOwned` (adds the indexed `organization_id` foreign key). |
| `enums.py` | Shared enums: `Role`, `JobStatus`, `EmploymentType`, `PipelineStage`, `DocumentStatus`, `JobType` (queue), `SkillSource`, `InterviewStatus`. |
| `user.py` | `User`: id (same as the Supabase user id), email, name. |
| `organization.py` | `Organization`, `Membership` (user ↔ org with role) and `Invitation` (email, role, hashed token, expiry, accepted time). |
| `job.py` | `Job` (title, department, location, type, experience range, description, status, archived time) and `JobSkill` (skill, normalized skill, required or preferred). |
| `candidate.py` | `Candidate` (name, contact, extracted profile JSON, recruiter-verified profile JSON, extraction metadata) and `CandidateSkill` (skill, normalized form, source, evidence). |
| `document.py` | `Document`: storage path, MIME type, size, sha256, processing status, error code, extracted text, parser versions. |
| `application.py` | `Application` (job ↔ candidate, current stage), `StageHistory` (from, to, who, why, when) and `Note` (author, content). |
| `matching.py` | `MatchResult` (score, components, explanation, versions, `is_current`), `CandidateEmbedding` and `JobEmbedding` (pgvector columns plus model version). |
| `interview.py` | `Interview` (scheduled time, status, outcome, feedback) and `InterviewQuestion` (competency, text, AI or human source, approved flag). |
| `notification.py` | `Notification`: recipient, type, payload, read time. |
| `audit_log.py` | `AuditLog`: actor, action, entity type/id, non-PII metadata, IP, time. Append-only. |
| `processing_job.py` | `ProcessingJob`: the background queue table (type, payload, status, attempts, run-after time, last error). |
| `billing.py` | *(later phase)* `Subscription` and `UsageEvent`. |

#### `backend/app/schemas/` — request/response shapes (Pydantic)

These define exactly what the API accepts and returns. They are separate from models so the database structure never leaks to clients.

| File | What it does |
|---|---|
| `common.py` | Shared shapes: cursor pagination (`Page[T]`), problem/error response, ID and timestamp fields. |
| `user.py` | `MeResponse`: user plus list of memberships. |
| `organization.py` | `OrganizationCreate/Read/Update`, `MemberRead`, `RoleUpdate`, `InvitationCreate/Read`. |
| `job.py` | `JobCreate`, `JobUpdate`, `JobRead`, `JobListItem`, `JobSkillIn/Out`, `JobStatusUpdate`. |
| `candidate.py` | `CandidateCreate`, `CandidateRead` (extracted and verified fields side by side), `CandidateCorrection`, `CandidateListItem`. |
| `document.py` | `DocumentUploadResponse` (id, status), `DocumentStatus`, `SignedUrlResponse`. |
| `application.py` | `ApplicationCreate`, `ApplicationRead`, `StageChange` (to stage, expected stage, reason), `StageHistoryItem`, `NoteCreate/Read`, `BoardColumn`. |
| `matching.py` | `MatchRead`: score, band, per-component scores, matched skills, missing skills, evidence, uncertain items, summary, versions. |
| `interview.py` | `InterviewCreate/Update/Read`, `QuestionRead`, `QuestionUpdate`, `QuestionApprove`. |
| `analytics.py` | `AnalyticsOverview`: list of metrics, each with value, definition, sample size and an `insufficient_data` flag. |
| `notification.py` | `NotificationRead`, `MarkRead`. |
| `audit.py` | `AuditLogRead`, filter parameters. |
| `ai/parsed_resume.py` | `ParsedResume` and helpers (`Evidenced[T]`, `WorkItem`, `EducationItem`, `ProjectItem`, `ExperienceEstimate`). The exact structure the LLM must return for a resume, so invalid output is rejected. |
| `ai/job_criteria.py` | `JobCriteria`: required skills, preferred skills, experience range and domain, extracted from a job description. |
| `ai/match_explanation.py` | `MatchExplanation`: structured summary text plus evidence references used in the match view. |
| `ai/interview_questions.py` | `InterviewQuestionSet`: questions grouped by competency with follow-ups, plus the candidate summary. |

#### `backend/app/repositories/` — database access (tenant-scoped)

The **only** place that runs SQL. Every method receives a `TenantContext` and always filters by `organization_id`.

| File | What it does |
|---|---|
| `base.py` | `TenantScopedRepository[T]`: generic `get(id)`, `list(filters)`, `create(data)`, `update(id, data)` and `delete(id)`. All of them add `WHERE organization_id = ctx.org_id` automatically and set it on insert, ignoring any client value. |
| `users.py` | Find or create a user by Supabase id. Not tenant-scoped because users are global. |
| `organizations.py` | Organizations, memberships and invitations: membership lookup for `tenancy.py`, member listing, invitation lookup by token hash. |
| `jobs.py` | Job queries: search by title, filter by status/department, load with skills, count applicants. |
| `candidates.py` | Candidate queries: search by name/email/skill, find by email for dedupe, load the full profile with skills, documents and applications. |
| `documents.py` | Find by sha256 (dedupe), update status, load for signed-URL generation. |
| `applications.py` | Applications by job or stage, board grouping, stage history, notes. |
| `matching.py` | Save a match result (marking older ones not current), get the current match, store embeddings, run a pgvector similarity query. |
| `interviews.py` | Interviews and questions per application. |
| `notifications.py` | Notifications per user, mark read. |
| `audit.py` | Insert audit events and run filtered queries. |
| `analytics.py` | Aggregate SQL (counts by stage, conversions, time-in-stage) scoped to the organization. |
| `processing_jobs.py` | Enqueue, claim with `FOR UPDATE SKIP LOCKED`, mark done/failed, schedule retries. |

#### `backend/app/services/` — business logic

Services decide what should happen. They enforce rules, manage transactions, write audit events and queue background work.

| File | What it does |
|---|---|
| `organizations/service.py` | Create an organization and make the creator owner (one transaction). Change roles. Prevent removing the last owner. |
| `organizations/invitations.py` | Generate secure invite tokens (store only the hash), set expiry, accept invites (match email, create membership), revoke. |
| `jobs/service.py` | Job create/update, valid status transitions (draft → open → paused/closed), archiving, saving confirmed skills, queuing job embeddings when text changes. |
| `candidates/service.py` | Create/update candidates, merge recruiter corrections into `profile_verified_json` (verified data always wins), effective-profile helper. |
| `candidates/dedupe.py` | Detects when an uploaded resume belongs to an existing candidate (same email in the same org) and links it instead of creating a duplicate. |
| `candidates/deletion.py` | Hard-deletes a candidate: DB rows, documents, embeddings, matches, notes and files in storage. Writes an audit event. Also used by the retention purge. |
| `documents/validation.py` | Upload safety checks: `.pdf` extension, `%PDF-` magic bytes, size limit, page-count limit, sha256 calculation. |
| `documents/service.py` | Upload flow: validate, dedupe by hash, store file, create document row, link or create candidate/application, queue `parse_document`. |
| `pipeline/transitions.py` | Defines allowed stage moves (e.g. any stage can go to `rejected` or `withdrawn`; `hired` is final) and which roles may perform them. |
| `pipeline/service.py` | Moves an application: checks `expected_stage` (prevents two people overwriting each other), saves history, writes an audit event, sends notifications. |
| `matching/skills.py` | Skill normalization: lowercase, trim, punctuation cleanup, synonym map (`js` → `javascript`, `k8s` → `kubernetes`). |
| `matching/config.py` | Versioned scoring configuration: weights per component and band thresholds (Strong / Moderate / Limited). Changing weights means a new version. |
| `matching/scoring.py` | Calculates each component (required coverage, preferred coverage, experience fit, semantic similarity, title relevance) and the weighted total. Pure functions, easy to unit-test. |
| `matching/explain.py` | Builds the explanation: matched skills with resume evidence, missing required skills, experience evidence, uncertain/unknown items, short summary. |
| `matching/service.py` | Orchestrates a match: loads the effective profile and job criteria, gets embeddings, calls scoring and explain, saves the versioned result. |
| `interviews/service.py` | Interview CRUD. Calls the LLM for question suggestions and the candidate summary, saves them as unapproved drafts, handles edits and approval. |
| `analytics/metrics.py` | Definition and formula of each metric (open jobs, applicants, by stage, per job, interview→offer conversion, time-in-stage) and the minimum sample size before a value is shown. |
| `analytics/service.py` | Runs the metric queries and packages results with definitions and `insufficient_data` flags. |
| `notifications/service.py` | Creates in-app notifications for events (invitation, new application, stage change, interview reminder). Will later fan out to email. |
| `audit/service.py` | `record(ctx, action, entity, metadata)` helper used by all services. Strips PII from metadata. |

#### `backend/app/ai/` — AI and document processing

| File | What it does |
|---|---|
| `llm/base.py` | `LLMClient` protocol: `structured(prompt, schema, model)` returns a validated Pydantic object. Also records token usage for cost tracking. |
| `llm/openai_client.py` / `llm/groq_client.py` / `llm/anthropic_client.py` | Provider adapters implementing `LLMClient` (JSON mode / tool calling, timeouts, retries). You only need the one you use. |
| `llm/fake.py` | Fake LLM that returns fixed responses. Used in tests so they're fast, free and deterministic. |
| `llm/factory.py` | Picks the adapter from `settings.LLM_PROVIDER`. |
| `embeddings/base.py` | `EmbeddingClient` protocol with `model_version`, `dimensions` and `embed(texts)`. |
| `embeddings/hosted.py` | Adapter for a hosted embedding API. |
| `embeddings/local.py` | *(optional)* Local sentence-transformers adapter. |
| `embeddings/fake.py` | Deterministic fake vectors for tests. |
| `prompts/loader.py` | Loads a prompt template by name and version (e.g. `resume_parse`, `v1`) and fills in variables. The version string is saved with every result. |
| `prompts/resume_parse/v1.md` | Resume extraction instructions: return the `ParsedResume` structure, null when absent, quote verbatim evidence, never extract protected characteristics. |
| `prompts/job_criteria/v1.md` | Job description → required/preferred skills, experience range, domain. |
| `prompts/interview_questions/v1.md` | Job-related interview questions by competency plus follow-ups, and a neutral candidate summary. |
| `extraction/pdf_text.py` | Extracts text from a PDF with PyMuPDF and falls back to pdfplumber. Reports page count and a `no_text_layer` error for scanned PDFs. |
| `extraction/normalize.py` | Cleans extracted text: fixes unicode, whitespace, bullets, hyphenation, and marks likely section headings. |
| `extraction/parse_resume.py` | Calls the LLM with the resume prompt, validates against `ParsedResume`, retries once with the validation errors, raises a clear failure otherwise. |
| `extraction/evidence.py` | Checks every extracted value's evidence snippet actually appears in the resume text. Downgrades confidence or flags values whose evidence is missing. |

#### `backend/app/storage/` — file storage

| File | What it does |
|---|---|
| `base.py` | `StorageClient` protocol: `upload`, `delete`, `signed_url(path, expires)`. |
| `supabase_storage.py` | Implementation for Supabase Storage using the server-side service key. Bucket is private. |
| `local_storage.py` | *(optional)* Saves to a local folder for offline development and tests. |
| `paths.py` | Builds object paths `org/{org_id}/candidates/{candidate_id}/{document_id}.pdf`, so every file sits under its organization's prefix. |

#### `backend/app/workers/` — background processing

| File | What it does |
|---|---|
| `queue.py` | `enqueue(type, payload, org_id)` and `claim_next()` using `SELECT … FOR UPDATE SKIP LOCKED`, so a job is never processed twice. |
| `runner.py` | Long-running asyncio loop started by `main.py`. Claims a job, sets the tenant context, runs the matching task, marks it done or schedules a retry with exponential backoff, marks it failed after N attempts. Concurrency 1 at first. |
| `tasks/__init__.py` | Registry mapping each job type name to its task function. |
| `tasks/parse_document.py` | Full resume pipeline: download file, extract text, normalize, LLM parse, validate, verify evidence, save candidate and skills, update document status, queue embedding. |
| `tasks/embed_candidate.py` | Builds embedding text from the effective candidate profile and stores vectors, skipping unchanged text. |
| `tasks/embed_job.py` | Same for a job's description and criteria. |
| `tasks/compute_match.py` | Runs `matching/service.py` for one application and saves the result. |
| `tasks/purge_retention.py` | Periodically deletes candidates older than the organization's retention period, using `candidates/deletion.py`. |

#### `backend/migrations/` — database version history (Alembic)

| File | What it does |
|---|---|
| `env.py` | Connects Alembic to the database URL from settings and to `Base.metadata` so autogenerate works. |
| `script.py.mako` | Template for new migration files. |
| `versions/0001_enable_pgvector.py` | Enables the `vector` extension. |
| `versions/0002_identity.py` | Creates users, organizations, memberships, invitations and audit_logs. |
| `versions/0003_rls_and_app_role.py` | Creates the `talentflow_app` role (no RLS bypass), enables and forces RLS, adds tenant policies on the identity tables. |
| `versions/0004_recruitment.py` | Jobs, job_skills, candidates, candidate_skills, documents, applications, stage_history, notes, notifications, processing_jobs, with their RLS policies. |
| `versions/0005_matching.py` | match_results and the embedding tables (vector columns), with their RLS policies. |
| `versions/0006_interviews.py` | interviews and interview_questions, with their RLS policies. |

Later migrations continue the numbering. Never edit a migration that has already been applied to production; add a new one.

#### `backend/tests/`

| File | What it does |
|---|---|
| `conftest.py` | Shared test setup: test database (migrated fresh), async HTTP client for the app, fake LLM/embedding/storage, and fixtures for two organizations (`org_a`, `org_b`) with users in every role. |
| `factories.py` | Helpers to quickly create test jobs, candidates, documents and applications. |
| `unit/test_permissions.py` | Each role gets exactly the permissions in the role table. |
| `unit/test_upload_validation.py` | Wrong extension, spoofed MIME, oversized and too-many-pages files are rejected. Valid PDFs pass. |
| `unit/test_pdf_text.py` | Text extraction on sample PDFs, including the scanned-PDF `no_text_layer` case. |
| `unit/test_parsed_resume_schema.py` | Valid LLM output passes. Malformed output, invented fields and wrong types fail. |
| `unit/test_evidence.py` | Values without matching evidence are flagged. |
| `unit/test_skills.py` | Normalization and synonym mapping. |
| `unit/test_scoring.py` | Component calculations and weighted totals for known inputs. |
| `unit/test_transitions.py` | Allowed and forbidden pipeline stage moves. |
| `integration/test_auth.py` | `/me` returns 401 with no or invalid token and creates the user on first valid call. |
| `integration/test_organizations_api.py` | Org creation, invitations, acceptance, role changes, last-owner protection. |
| `integration/test_jobs_api.py` | Job CRUD and status lifecycle through the API. |
| `integration/test_documents_flow.py` | Upload → queue → parse (fake LLM) → candidate created → status `parsed`. Duplicate upload is reused. |
| `integration/test_pipeline_api.py` | Stage moves, `expected_stage` conflict (409), history and audit entries. |
| `integration/test_matching_api.py` | Match generation produces a score, components and explanation with versions. |
| `integration/test_candidate_deletion.py` | Deleting a candidate removes all related rows and the stored file. |
| `tenancy/test_cross_org_access.py` | **Most important suite.** For every endpoint, a user in Org A tries to read, update or delete Org B's objects and must get 404. Runs in CI on every PR. |
| `tenancy/test_rls.py` | Proves PostgreSQL RLS alone blocks cross-org rows, even when a query deliberately omits the `organization_id` filter. |
| `fixtures/resumes/` | Synthetic sample PDFs (normal, multi-column, scanned, oversized). No real people. |

---

#### `frontend/` — project files

| File | What it does |
|---|---|
| `package.json` | Frontend dependencies and scripts: `dev`, `build`, `lint`, `test`, `test:e2e`, `gen:api`. |
| `tsconfig.json` | TypeScript compiler settings, including the `@/` import alias. |
| `next.config.ts` | Next.js configuration (output mode, images, security headers). |
| `postcss.config.mjs` | Loads Tailwind CSS. |
| `eslint.config.mjs` | Lint rules. |
| `components.json` | shadcn/ui configuration: where generated UI components go. |
| `vitest.config.ts` | Unit test runner configuration (jsdom environment). |
| `playwright.config.ts` | End-to-end test configuration (base URL, browsers). |
| `.env.local` | Local frontend settings: Supabase URL, anon key, API URL. **Never committed.** Only `NEXT_PUBLIC_*` values reach the browser, so no secrets go here. |
| `Dockerfile` | *(optional)* Container build for the frontend. |

#### `frontend/app/` — pages and layouts (Next.js App Router)

Each `page.tsx` is a screen at that URL. Folders in `( )` group routes without changing the URL. `[param]` folders are dynamic segments.

| File | What it does |
|---|---|
| `layout.tsx` | Root HTML layout: fonts, global CSS, wraps everything in `providers.tsx`. |
| `providers.tsx` | Client-side providers: TanStack `QueryClientProvider`, `OrgProvider`, toast container. |
| `globals.css` | Tailwind import and global styles and theme colors. |
| `(marketing)/layout.tsx` | Public layout with marketing header and footer. |
| `(marketing)/page.tsx` | **Landing page** (`/`): hero, problem/solution, features, how it works, free beta, privacy and security, FAQ, contact. |
| `(marketing)/privacy/page.tsx` | Privacy policy and data-handling explanation. |
| `(auth)/layout.tsx` | Centered card layout for auth screens. |
| `(auth)/login/page.tsx` | Email/password login (and the Google button if enabled) through Supabase. |
| `(auth)/signup/page.tsx` | Account creation, then a "check your email to verify" message. |
| `(auth)/forgot-password/page.tsx` | Sends the password-reset email. |
| `(auth)/reset-password/page.tsx` | Sets a new password after clicking the email link. |
| `(auth)/auth/callback/route.ts` | Handles redirects from Supabase email links and OAuth, establishes the session, then redirects into the app. |
| `(auth)/invite/[token]/page.tsx` | Invitation acceptance: asks the user to log in or sign up, then calls the accept API and opens that organization. |
| `(app)/layout.tsx` | **Authenticated shell.** Redirects to `/login` without a session, loads `/me`, sends users with no organization to onboarding, renders sidebar and topbar. |
| `(app)/onboarding/page.tsx` | Create your first organization. |
| `(app)/dashboard/page.tsx` | Home: open jobs, recent applications, pipeline summary, items needing attention. |
| `(app)/jobs/page.tsx` | Jobs list with search, status filter and a create button. |
| `(app)/jobs/new/page.tsx` | Create job form, with optional AI skill suggestions from the description. |
| `(app)/jobs/[jobId]/page.tsx` | Job details: requirements, skills and the applicants table with stage and match band. |
| `(app)/jobs/[jobId]/edit/page.tsx` | Edit job, change status, archive. |
| `(app)/jobs/[jobId]/upload/page.tsx` | Upload resumes to this job with live processing status per file. |
| `(app)/candidates/page.tsx` | Candidate list with search (name, email, skill) and filters (job, stage). |
| `(app)/candidates/[candidateId]/page.tsx` | Candidate profile: resume viewer beside extracted fields with evidence highlighting, edit mode, applications, notes, history, delete. |
| `(app)/applications/[applicationId]/page.tsx` | **AI matching view** for one candidate–job pair: score band, components, matched/missing skills, evidence, uncertain items, notes, stage controls. |
| `(app)/pipeline/page.tsx` | Kanban board grouped by stage, filterable by job, drag-and-drop to move stages. |
| `(app)/interviews/page.tsx` | Upcoming and past interviews list. |
| `(app)/interviews/[interviewId]/page.tsx` | Interview workspace: details, candidate summary, AI question suggestions to edit and approve, outcome and feedback. |
| `(app)/analytics/page.tsx` | Hiring funnel and metrics with definitions and "not enough data" states. |
| `(app)/settings/team/page.tsx` | Members, roles, invitations (admins). |
| `(app)/settings/account/page.tsx` | Your profile and password. |
| `(app)/settings/organization/page.tsx` | Organization name and data-retention setting (owner/admin). |
| `(app)/settings/usage/page.tsx` | Usage counts (resumes processed, seats), and plan later. |
| `(app)/audit/page.tsx` | Audit log viewer (admins). |

#### `frontend/components/` — reusable UI pieces

| File | What it does |
|---|---|
| `ui/*` | Basic building blocks generated by shadcn/ui: `button`, `input`, `textarea`, `select`, `dialog`, `dropdown-menu`, `table`, `badge`, `card`, `tabs`, `tooltip`, `toast`, `skeleton`. |
| `layout/sidebar.tsx` | Left navigation (Dashboard, Jobs, Candidates, Pipeline, Interviews, Analytics, Settings). Hides items the role can't use. |
| `layout/topbar.tsx` | Top bar with search, notification bell and user menu. |
| `layout/org-switcher.tsx` | Dropdown to switch the active organization (updates the org context and clears cached data). |
| `layout/notification-bell.tsx` | Unread count and dropdown list of in-app notifications. |
| `common/empty-state.tsx` | Friendly "nothing here yet" message with a call to action. |
| `common/error-state.tsx` | Error message with a Retry button. |
| `common/confirm-dialog.tsx` | "Are you sure?" dialog for destructive actions (delete, reject). |
| `common/data-table.tsx` | Generic table with sorting, pagination and loading skeleton. |
| `jobs/job-form.tsx` | Create/edit job form with validation. |
| `jobs/skill-input.tsx` | Tag-style input for required and preferred skills, showing AI suggestions to accept or reject. |
| `jobs/job-status-badge.tsx` | Colored badge for draft, open, paused or closed. |
| `jobs/job-table.tsx` | Jobs list table. |
| `candidates/upload-dropzone.tsx` | Drag-and-drop PDF upload with client-side type and size checks. |
| `candidates/processing-status.tsx` | Per-document status pill (uploaded, processing, parsed, failed) with the error reason. |
| `candidates/candidate-table.tsx` | Candidates list table. |
| `candidates/resume-viewer.tsx` | Shows the PDF through a short-lived signed URL, refreshing the URL when it expires. |
| `candidates/extracted-field.tsx` | One extracted value with confidence indicator, source evidence on hover and an "edited by recruiter" marker. |
| `candidates/profile-editor.tsx` | Form to correct extracted fields and skills. Saves as recruiter-verified. |
| `matching/match-score-band.tsx` | Score number with its band label (Strong / Moderate / Limited evidence) and the "assistance signal" note. |
| `matching/score-breakdown.tsx` | Bars for each score component with weights. |
| `matching/skill-match-list.tsx` | Matched skills (with evidence) and missing required/preferred skills. |
| `matching/evidence-snippet.tsx` | Quoted resume text supporting a claim. |
| `matching/uncertainty-list.tsx` | Items the system couldn't determine (e.g. unclear dates). |
| `pipeline/kanban-board.tsx` | Board layout and drag-and-drop handling. |
| `pipeline/kanban-column.tsx` | One stage column with count. |
| `pipeline/candidate-card.tsx` | Compact candidate card (name, job, match band, days in stage). |
| `pipeline/stage-change-dialog.tsx` | Asks for a reason when rejecting or withdrawing, and confirms other moves. |
| `pipeline/stage-history.tsx` | Timeline of stage changes showing who made each change and when. |
| `notes/note-list.tsx` | Notes with author and time, plus an add-note box. |
| `interviews/question-list.tsx` | Questions grouped by competency with approved/draft state. |
| `interviews/question-editor.tsx` | Edit, delete, add and approve questions. |
| `analytics/stat-tile.tsx` | Single metric tile with definition tooltip and "not enough data" state. |
| `analytics/funnel-chart.tsx` | Stage funnel chart. |
| `marketing/*` | Landing page sections: `hero`, `features`, `how-it-works`, `faq`, `footer`. |

#### `frontend/hooks/` — reusable React logic

| File | What it does |
|---|---|
| `use-session.ts` | Current Supabase session and user, with sign-out. Re-renders on auth changes. |
| `use-current-org.ts` | Active organization and your role in it (from `OrgProvider`). |
| `use-permissions.ts` | `can("jobs:write")` helper mirroring backend roles, used only to hide or disable UI. The backend still enforces it. |
| `use-document-status.ts` | Polls `/documents/{id}/status` every few seconds while processing and stops when parsed or failed. |
| `use-debounce.ts` | Delays search requests until the user stops typing. |

#### `frontend/lib/` — core client utilities

| File | What it does |
|---|---|
| `supabase.ts` | Creates the Supabase browser client. Used **only** for login, signup, sessions and password reset, never for database access. |
| `api-client.ts` | One `fetch` wrapper for all backend calls. Adds `Authorization: Bearer <token>` and `X-Org-Id`, parses problem+json errors into typed errors, redirects to login on 401. |
| `api-types.ts` | TypeScript types **generated** from the backend OpenAPI (`npm run gen:api`). Don't edit by hand. |
| `org-context.tsx` | `OrgProvider` React context: stores the active org id (persisted in localStorage) and the switch function. |
| `query-client.ts` | TanStack Query client with default retry and caching settings. |
| `constants.ts` | Pipeline stage order and labels, job statuses, upload limits, score band labels. |
| `utils.ts` | Small helpers: `cn()` for class names, date formatting, file-size formatting. |

#### `frontend/services/` — typed API calls per module

Each file wraps `api-client.ts` with named, typed functions so pages never build URLs by hand.

| File | What it does |
|---|---|
| `me.ts` | `getMe()`. |
| `organizations.ts` | `createOrganization`, `getCurrentOrganization`, `listMembers`, `changeRole`, `removeMember`, `invite`, `acceptInvite`. |
| `jobs.ts` | `listJobs`, `getJob`, `createJob`, `updateJob`, `changeJobStatus`, `extractCriteria`. |
| `candidates.ts` | `listCandidates`, `getCandidate`, `correctCandidate`, `deleteCandidate`. |
| `documents.ts` | `uploadResume`, `getDocumentStatus`, `getDocumentUrl`. |
| `applications.ts` | `createApplication`, `getApplication`, `moveStage`, `getBoard`, `listNotes`, `addNote`. |
| `matching.ts` | `generateMatch`, `getMatch`. |
| `interviews.ts` | `listInterviews`, `getInterview`, `saveInterview`, `generateQuestions`, `updateQuestion`, `approveQuestion`. |
| `analytics.ts` | `getOverview`. |
| `notifications.ts` | `listNotifications`, `markRead`. |
| `audit.ts` | `listAuditLogs`. |

#### `frontend/public/`

| File | What it does |
|---|---|
| `logo.svg`, `favicon.ico` | Brand assets. |
| `screenshots/` | Product screenshots used on the landing page and README. |

#### `frontend/tests/`

| File | What it does |
|---|---|
| `unit/api-client.test.ts` | Headers are attached and errors are parsed correctly. |
| `unit/match-score-band.test.tsx` | Correct band and label for score ranges. |
| `unit/use-permissions.test.ts` | Role-to-UI permission mapping. |
| `e2e/golden-path.spec.ts` | Playwright end-to-end run of the full workflow: sign up, create org, create job, upload resume, wait for parsing, view match, move through the pipeline. |
| `e2e/tenancy.spec.ts` | Logged in as Org A, opening an Org B URL shows "not found". |

---

## 5. Backend modules

| Module | Responsibility | Key entities |
|---|---|---|
| `auth` | Verify Supabase JWT, map to local `users` row (create on first login) | users |
| `organizations` | Create org, memberships, roles, invitations, switch active org | organizations, memberships, invitations |
| `jobs` | Job CRUD, status lifecycle, skill requirements | jobs, job_skills |
| `candidates` | Candidate profiles, extracted + verified fields, dedupe by email | candidates, candidate_skills |
| `documents` | Upload, validate, store, hash-dedupe, processing status | documents |
| `matching` | Job criteria parsing, embeddings, scoring, explanations | match_results, embeddings |
| `pipeline` | Stage transitions with history | applications, stage_history |
| `interviews` | Interview records, AI question suggestions (editable) | interviews, interview_questions |
| `analytics` | Aggregated, org-scoped metrics with sample-size guards | (read models) |
| `notifications` | In-app notifications; email later | notifications |
| `audit` | Append-only security & business events | audit_logs |
| `billing` | Plans, usage limits *(later phase)* | subscriptions, usage_events |

---

## 6. Authentication, tenancy and RBAC

### 6.1 Request pipeline

```text
Request
  │  Authorization: Bearer <supabase_jwt>
  │  X-Org-Id: <org uuid>              (which workspace the user is acting in)
  ▼
1. verify_jwt()          → user_id (sub), reject if invalid/expired
2. get_tenant_context()  → SELECT membership WHERE user_id=? AND organization_id=?
                            404 if no membership (do not reveal existence)
                            → TenantContext(user_id, org_id, role)
3. require_permission()  → role has e.g. "jobs:write"? else 403
4. DB session            → SET LOCAL app.org_id = :org_id; SET LOCAL app.user_id = :user_id
5. Service / repository  → every query filtered by ctx.org_id
```

`X-Org-Id` is only a *selector*; authority comes from the membership lookup in step 2.

### 6.2 Defense in depth

1. **Repository layer** – `TenantScopedRepository` injects `WHERE organization_id = ctx.org_id` on every read/update/delete and sets it on insert (ignoring any client value).
2. **Object lookups** – fetch by `(id, organization_id)`, never by `id` alone. Missing → `404`.
3. **Child objects** – entities without `organization_id` (e.g. `notes`, `match_results`) are always reached through a scoped parent join. Prefer denormalizing `organization_id` onto them for RLS simplicity.
4. **PostgreSQL RLS** – enabled on every org-owned table:
   ```sql
   ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
   CREATE POLICY tenant_isolation ON jobs
     USING (organization_id = current_setting('app.org_id')::uuid)
     WITH CHECK (organization_id = current_setting('app.org_id')::uuid);
   ```
   The backend connects with a non-superuser role that does **not** bypass RLS.
5. **Storage paths** – `org/{org_id}/candidates/{candidate_id}/{document_id}.pdf`; signed URLs generated only after a scoped DB lookup.
6. **Tenancy test suite** – for every endpoint: user from Org A attempts read/update/delete of Org B's IDs → must get 404.

### 6.3 Roles (initial)

| Permission | owner | admin | recruiter | viewer |
|---|:-:|:-:|:-:|:-:|
| Manage org, billing, delete org | ✔ | | | |
| Invite/remove members, change roles | ✔ | ✔ | | |
| Create/edit jobs, upload resumes, move stages | ✔ | ✔ | ✔ | |
| Reject / withdraw candidates | ✔ | ✔ | ✔ | |
| Delete candidates & files | ✔ | ✔ | | |
| View jobs, candidates, analytics | ✔ | ✔ | ✔ | ✔ |
| View audit logs | ✔ | ✔ | | |

---

## 7. Data model

All PKs are UUID. `created_at`/`updated_at` on all tables. `organization_id` on every org-owned table (including children, for RLS).

```text
users ──< memberships >── organizations ──< invitations
                              │
     ┌────────────┬───────────┼─────────────┬──────────────┬─────────────┐
     ▼            ▼           ▼             ▼              ▼             ▼
   jobs      candidates   documents    applications    audit_logs   notifications
     │            │           │  (candidate_id)  │ (job_id, candidate_id)
     ▼            ▼           │                  ├──< stage_history
 job_skills  candidate_skills │                  ├──< notes
     │            │           │                  ├──< interviews ──< interview_questions
     ▼            ▼           │                  └──1 match_results (latest + history)
 job_embeddings  candidate_embeddings
                              ▼
                       processing_jobs (queue)
```

| Table | Key columns | Constraints / indexes |
|---|---|---|
| `users` | id (= Supabase sub), email, name | unique(email) |
| `organizations` | id, name, slug | unique(slug) |
| `memberships` | org_id, user_id, role | unique(org_id, user_id) |
| `invitations` | org_id, email, role, token_hash, expires_at, accepted_at | unique(org_id, email) where pending |
| `jobs` | org_id, title, department, location, employment_type, exp_min, exp_max, description, status, archived_at | idx(org_id, status) |
| `job_skills` | org_id, job_id, skill, normalized_skill, is_required | unique(job_id, normalized_skill) |
| `candidates` | org_id, full_name, email, phone, profile_json, profile_verified_json, extraction_meta | unique(org_id, lower(email)) where email not null |
| `candidate_skills` | org_id, candidate_id, skill, normalized_skill, source (`extracted`/`recruiter`), evidence | idx(candidate_id) |
| `documents` | org_id, candidate_id, storage_path, mime_type, size_bytes, sha256, status, error_code, extracted_text | unique(org_id, sha256); status ∈ uploaded/processing/parsed/failed |
| `applications` | org_id, job_id, candidate_id, stage, stage_changed_at | unique(job_id, candidate_id); idx(org_id, job_id, stage) |
| `stage_history` | org_id, application_id, from_stage, to_stage, actor_id, reason | idx(application_id, created_at) |
| `match_results` | org_id, application_id, score, components_json, explanation_json, scoring_version, model_version, prompt_version, is_current | idx(application_id, is_current) |
| `candidate_embeddings` / `job_embeddings` | org_id, owner_id, chunk_type, embedding vector(N), model_version | ivfflat/hnsw index only after measuring |
| `interviews` | org_id, application_id, scheduled_at, status, outcome, feedback | |
| `interview_questions` | org_id, interview_id/application_id, competency, question, source (`ai`/`human`), approved | |
| `notes` | org_id, application_id, author_id, content | |
| `notifications` | org_id, user_id, type, payload, read_at | idx(user_id, read_at) |
| `audit_logs` | org_id, actor_id, action, entity_type, entity_id, metadata (no PII), ip | append-only; idx(org_id, created_at) |
| `processing_jobs` | org_id, type, payload, status, attempts, run_after, last_error | idx(status, run_after) |
| `subscriptions`, `usage_events` | *(later phase)* | |

Pipeline stages (enum): `applied → screening → shortlisted → interview → offer → hired`, plus terminal `rejected`, `withdrawn`.

Full column-level detail lives in [`database-schema.md`](database-schema.md).

---

## 8. AI processing

### 8.1 Background job model

```text
API request ──► INSERT processing_jobs(status='queued') ──► 202 + {document_id, status}
                                │
            worker loop (in-process, asyncio):
            SELECT … WHERE status='queued' AND run_after<=now()
            FOR UPDATE SKIP LOCKED LIMIT 1
                                │
              run task ─► success: status='done'
                        └► error: attempts+1, exponential backoff, 'failed' after N
UI polls GET /documents/{id}/status (TanStack Query refetchInterval)
```

Concurrency = 1 initially (cost control). The `queue.py` interface allows swapping to Celery/RQ + Redis later without touching tasks.

### 8.2 Resume parsing pipeline

```text
Upload ─► validate (ext=.pdf, MIME sniff via magic bytes, size ≤ 10 MB, page cap)
       ─► sha256; if (org_id, sha256) exists → reuse existing document/result
       ─► store in private bucket
       ─► enqueue parse_document
            ├─ PyMuPDF text extraction (fallback pdfplumber); empty text → 'failed: no_text_layer'
            ├─ normalize (whitespace, bullets, unicode, section hints)
            ├─ LLM structured extraction  (prompt vN, JSON mode / tool call)
            ├─ Pydantic ParsedResume validation  (fail → retry once with error feedback → 'failed')
            ├─ evidence check: each extracted value must carry a source snippet found in the text
            ├─ upsert candidate + candidate_skills (source='extracted')
            └─ enqueue embed_candidate
Recruiter reviews/corrects ─► stored in profile_verified_json, source='recruiter' (wins over extracted)
```

`ParsedResume` (abridged):

```python
class Evidenced(BaseModel, Generic[T]):
    value: T | None          # None when not present — never invented
    evidence: str | None     # verbatim snippet from resume text
    confidence: Literal["high", "medium", "low"]

class ParsedResume(BaseModel):
    full_name: Evidenced[str]
    email: Evidenced[EmailStr]
    phone: Evidenced[str]
    skills: list[Evidenced[str]]
    work_history: list[WorkItem]        # title, employer, start, end, evidence
    education: list[EducationItem]
    projects: list[ProjectItem]
    certifications: list[Evidenced[str]]
    total_experience_years: ExperienceEstimate  # value, low, high, reasoning
```

The prompt explicitly forbids extracting or inferring age, gender, ethnicity, religion, marital status, photos, nationality, or disability.

### 8.3 Matching

```text
Job description ─► LLM JobCriteria (required/preferred skills, exp range, domain) ─► recruiter confirms
Candidate profile (verified > extracted)
        │
        ├─ normalize skills (lowercase, synonym map: "js"→"javascript", "k8s"→"kubernetes")
        ├─ rule-based:   required_coverage, preferred_coverage, experience_fit, title_relevance
        ├─ semantic:     cosine(job_embedding, candidate_embedding)   [pgvector]
        ├─ score = Σ wᵢ·componentᵢ   (weights in scoring config vN, documented, not "validated")
        └─ explain:      matched skills + evidence, missing required skills,
                         experience evidence, unknown/uncertain items, 2–3 sentence summary
Store match_results with scoring_version, model_version, prompt_version
```

Initial weights (documented as heuristic, tuned against a labeled eval set):

| Component | Weight v1 |
|---|---|
| Required skill coverage | 0.40 |
| Preferred skill coverage | 0.15 |
| Experience fit | 0.20 |
| Semantic similarity | 0.20 |
| Title/domain relevance | 0.05 |

UI shows a **band** (Strong / Moderate / Limited evidence) next to the number, with the component breakdown. No automatic rejection; sorting by score is optional and labeled as an assistance signal.

### 8.4 Provider abstraction

```python
class LLMClient(Protocol):
    async def structured(self, prompt: str, schema: type[BaseModel], *, model: str) -> BaseModel: ...

class EmbeddingClient(Protocol):
    model_version: str
    dimensions: int
    async def embed(self, texts: list[str]) -> list[list[float]]: ...
```

Cost controls: cache by `(document sha256, prompt_version, model)`; never re-embed unchanged text; per-org daily processing cap; provider spend alerts.

---

## 9. API design

- Base path `/api/v1`, JSON, OpenAPI at `/docs`.
- Errors: RFC 7807 `application/problem+json` with stable `code`.
- Pagination: cursor-based (`?cursor=&limit=`).
- Long operations return `202 Accepted` + status resource.
- Idempotent `PATCH` for stage changes includes `expected_stage` to prevent lost updates.

| Method | Endpoint | Purpose | Permission |
|---|---|---|---|
| GET | `/me` | Current user + memberships | auth |
| POST | `/organizations` | Create org (caller becomes owner) | auth |
| GET | `/organizations/current` | Active org | member |
| POST | `/organizations/invitations` | Invite teammate | admin |
| POST | `/invitations/{token}/accept` | Accept invite | auth |
| DELETE | `/organizations/members/{user_id}` | Remove member | admin |
| GET/POST | `/jobs` | List / create jobs | viewer / recruiter |
| GET/PATCH | `/jobs/{id}` | Detail / update (incl. status, archive) | viewer / recruiter |
| POST | `/jobs/{id}/criteria/extract` | AI job-criteria suggestion | recruiter |
| GET/POST | `/candidates` | Search / create | viewer / recruiter |
| GET/PATCH/DELETE | `/candidates/{id}` | Profile / correct fields / delete (+files) | viewer / recruiter / admin |
| POST | `/documents/upload` | Upload resume (multipart, optional job_id) | recruiter |
| GET | `/documents/{id}/status` | Processing status | viewer |
| GET | `/documents/{id}/url` | Short-lived signed URL | viewer |
| POST | `/applications` | Link candidate ↔ job | recruiter |
| GET | `/applications/{id}` | Application detail | viewer |
| PATCH | `/applications/{id}/stage` | Move stage | recruiter |
| POST | `/applications/{id}/match` | Generate/refresh match | recruiter |
| GET | `/applications/{id}/match` | Current match + explanation | viewer |
| GET/POST | `/applications/{id}/notes` | Notes | viewer / recruiter |
| POST | `/applications/{id}/interview-questions` | AI question suggestions | recruiter |
| GET | `/analytics/overview` | Dashboard metrics | viewer |
| GET | `/notifications` | In-app notifications | member |
| GET | `/audit-logs` | Audit events | admin |

Full contracts in [`api-design.md`](api-design.md).

---

## 10. Frontend architecture

- **Route groups:** `(marketing)` static & public, `(auth)` unauthenticated flows, `(app)` guarded by a layout that checks the Supabase session and loads `/me`.
- **Org context:** `OrgProvider` stores the active org id (persisted in localStorage); `api-client.ts` attaches it as `X-Org-Id`. Switching orgs clears the query cache.
- **Server state:** TanStack Query; polling for document status (`refetchInterval` while `processing`).
- **Types:** `api-types.ts` generated from FastAPI OpenAPI (`openapi-typescript`) — regenerate in CI and fail on drift.
- **Key screens:** dashboard, jobs list/detail, upload (drag-drop, per-file status), candidate profile (side-by-side resume viewer + extracted fields with evidence highlighting + edit), match view (score band, component bars, matched/missing skills, uncertain items), pipeline kanban (drag-and-drop), interview workspace, analytics, team settings.
- **Never** talks to the database directly; Supabase client is used for auth only.

---

## 11. Security & privacy controls

| Area | Control |
|---|---|
| Transport | HTTPS only; HSTS; strict CORS allowlist |
| Auth | Supabase Auth; JWT verified via JWKS; short access token lifetime |
| Authorization | Membership check + role permission on every protected endpoint |
| Tenancy | Scoped repositories + RLS + tenancy test suite |
| Uploads | Extension allowlist, magic-byte MIME check, size & page limits, no execution, text-only processing |
| Storage | Private bucket, org-prefixed paths, signed URLs (≤ 5 min) |
| Secrets | Env vars only; `.env` git-ignored; `.env.example` documented |
| Rate limiting | Auth-adjacent, upload and AI endpoints per user/org |
| Logging | Structured; no resume text, tokens, emails or phones; Sentry PII scrubbing |
| Audit | Membership changes, role changes, stage changes, deletions, exports, document access |
| Deletion & retention | Hard delete of candidate cascades to documents, embeddings, matches and storage objects; configurable org retention period with scheduled purge |
| Responsible AI | No protected-trait extraction/inference; evidence shown; human override; disparate-impact evaluation documented in `matching-methodology.md` |

---

## 12. Deployment

```text
GitHub (main) ──CI: lint, typecheck, tests, tenancy suite, OpenAPI drift──► deploy
   ├─► Render Static Site   : frontend (next build && static export / or Render web service if SSR needed)
   ├─► Render Web Service   : backend Docker image (uvicorn) + in-process worker
   └─► Supabase             : Postgres (+pgvector, RLS), Auth, Storage
Alembic migrations run as a Render pre-deploy command.
```

| Environment | Purpose |
|---|---|
| local | docker-compose (Postgres+pgvector), Supabase project for auth/storage or local Supabase CLI |
| staging *(optional)* | separate Supabase project, synthetic data |
| production (beta) | free tiers; usage alerts configured |

Free-tier caveats: backend sleeps when idle (cold starts), Supabase pauses on inactivity, the in-process worker only runs while the service is awake (jobs resume on wake because the queue is in Postgres).

---

## 13. Evolution path

| Trigger | Change |
|---|---|
| Job backlog / long parsing times | Split worker into a separate process; move to Redis + RQ/Celery |
| > ~10k embeddings or slow similarity queries | Add HNSW index on pgvector |
| Email notifications needed | Add transactional email provider behind `NotificationChannel` |
| Paying customers | `billing` module + India-compatible payment provider; usage limits |
| DOCX demand | Add `python-docx` extractor to `ai/extraction` |
