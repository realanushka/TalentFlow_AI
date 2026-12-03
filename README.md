# TalentFlow AI

**Recruit Smarter. Hire Better.**

TalentFlow AI is a multi-tenant, AI-powered Applicant Tracking System (ATS) for small recruitment agencies, startup HR teams, independent recruiters, and placement consultancies. One workspace to create jobs, process resumes, review explainable candidate–job matches, and move candidates through a hiring pipeline.

> AI assists recruiters — it never makes hiring decisions or automatically rejects candidates.

**Status:** 🚧 Pre-MVP, in development. See the [execution plan](docs/execution-plan.md).
**Live demo:** _coming soon_

---

## Table of contents

- [Problem](#problem)
- [Key features](#key-features)
- [Screenshots](#screenshots)
- [Architecture](#architecture)
- [Tech stack](#tech-stack)
- [Repository structure](#repository-structure)
- [Getting started](#getting-started)
- [Environment variables](#environment-variables)
- [Database migrations](#database-migrations)
- [API documentation](#api-documentation)
- [Testing](#testing)
- [Deployment](#deployment)
- [Security & privacy](#security--privacy)
- [Responsible AI](#responsible-ai)
- [Known limitations](#known-limitations)
- [Roadmap](#roadmap)
- [Documentation](#documentation)
- [License](#license)

---

## Problem

Recruiters lose hours to repetitive work: reading resumes, copying skills and contact details into spreadsheets, comparing profiles with job descriptions, tracking candidates across email threads, and assembling funnel reports. TalentFlow AI brings these workflows into one product and takes on the high-volume admin work.

## Key features

| Area | What it does |
|---|---|
| 🏢 **Multi-tenant workspaces** | Organizations, invitations, roles (owner / admin / recruiter / viewer), strict data isolation |
| 💼 **Job management** | Create, edit, pause, close and archive jobs with required / preferred skills |
| 📄 **Resume processing** | Secure PDF upload, private storage, local text extraction, duplicate detection |
| 🤖 **AI resume parsing** | LLM extraction into a validated schema, with source evidence and confidence for each field |
| ✏️ **Recruiter review** | Correct any extracted field; your corrections always take precedence |
| 🎯 **Explainable matching** | Skill coverage + experience + semantic similarity, with matched skills, missing requirements, and uncertain items |
| 📋 **Hiring pipeline** | `Applied → Screening → Shortlisted → Interview → Offer → Hired` plus Rejected / Withdrawn, with full history |
| 🗣️ **Interview assistant** | Job-related question suggestions grouped by competency, which you edit and approve |
| 📊 **Analytics** | Funnel, applicants per job, stage conversion, time-in-stage, with metric definitions shown |
| 🔔 **Notifications & audit** | In-app notifications and an audit log of sensitive actions |

## Screenshots

_To be added after the MVP UI is complete (dashboard, candidate profile, match view, pipeline)._

## Architecture

A **modular monolith**: a Next.js frontend and a FastAPI backend, PostgreSQL with pgvector, and Supabase for auth and private file storage. Slow AI work runs in a Postgres-backed background queue.

```text
Recruiter ─► Next.js (TS, Tailwind) ─► FastAPI ─► Auth (JWT) ─► Tenant context ─► RBAC
                                          │
              ┌───────────────┬───────────┼──────────────┬─────────────────┐
              ▼               ▼           ▼              ▼                 ▼
         PostgreSQL     Supabase      AI adapters    Background       Audit events
       + pgvector + RLS  Storage     (LLM, embeddings)  worker
```

Tenant isolation works in layers. The active organization comes from the user's verified membership, not from client input. Every query is tenant-scoped in the repository layer, and PostgreSQL Row Level Security backs that up. A dedicated cross-tenant test suite runs in CI.

➡️ Full details: [`docs/architecture.md`](docs/architecture.md)

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | Next.js (App Router), TypeScript, Tailwind CSS, TanStack Query |
| Backend | Python 3.12, FastAPI, Pydantic v2 |
| Database | PostgreSQL (Supabase), SQLAlchemy 2.0, Alembic, pgvector |
| Auth | Supabase Auth (email/password, Google OAuth) |
| Storage | Supabase Storage (private bucket, signed URLs) |
| Document parsing | PyMuPDF, pdfplumber |
| AI | Pluggable LLM and embedding providers (OpenAI / Groq / Anthropic / local) |
| Background jobs | Postgres-backed queue (Celery/RQ + Redis later) |
| Testing | Pytest, Vitest, Playwright |
| Monitoring | Sentry |
| Infra | Docker, Render, GitHub Actions |

## Repository structure

```text
talentflow-ai/
├── frontend/          # Next.js app (marketing, auth, workspace)
├── backend/
│   ├── app/
│   │   ├── api/v1/    # HTTP routes
│   │   ├── core/      # config, db, security, tenancy, permissions
│   │   ├── models/    # SQLAlchemy models
│   │   ├── schemas/   # Pydantic DTOs + AI output schemas
│   │   ├── repositories/  # tenant-scoped data access
│   │   ├── services/  # business logic per module
│   │   ├── ai/        # LLM/embedding adapters, prompts, extraction
│   │   ├── storage/   # file storage adapter
│   │   └── workers/   # background queue and tasks
│   ├── migrations/    # Alembic (incl. RLS policies)
│   └── tests/         # unit, integration, tenancy
├── docs/              # architecture, execution plan, schema, API, matching methodology
├── scripts/           # demo seed data, evaluation scripts
├── docker-compose.yml
└── .env.example
```

## Getting started

### Prerequisites

- Node.js 22+
- Python 3.12+
- Docker & Docker Compose
- A [Supabase](https://supabase.com) project (Auth + Storage), with a private bucket named `resumes`
- A Google Gemini API key (https://aistudio.google.com/apikey), optional: without it AI features are off

### 1. Clone and configure

```bash
git clone https://github.com/<your-username>/talentflow-ai.git
cd talentflow-ai
cp .env.example backend/.env      # fill in values (see below)
# frontend/.env.local: NEXT_PUBLIC_API_URL, NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY
```

### 2. Run the services

Docker Compose runs the database; the API and web app run directly for fast reloads.

```bash
# Database
docker compose up -d db

# Backend
cd backend
python -m venv ../venv && source ../venv/bin/activate    # Windows: ..\venv\Scripts\activate
pip install -r ../requirements-dev.txt
alembic upgrade head
# one time per local database: let the restricted app role log in
docker compose exec db psql -U talentflow -c "ALTER ROLE talentflow_app LOGIN PASSWORD 'talentflow_app'"
uvicorn app.main:app --reload

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

- Frontend: http://localhost:3000 · Backend: http://localhost:8000 · API docs: http://localhost:8000/docs

### 3. Seed demo data (synthetic only)

Sign in to the app once, then (from the project root, venv active):

```bash
python scripts/seed_demo_data.py --owner-email you@example.com
```

This creates a demo organization with 3 jobs and 20 fictional candidates processed by the real
pipeline (AI parsing, matching), spread across pipeline stages over the last six weeks.

## Environment variables

| Variable | Used by | Description |
|---|---|---|
| `DATABASE_URL` | backend | Postgres connection string for the app, as the restricted `talentflow_app` role (RLS enforced) |
| `MIGRATIONS_DATABASE_URL` | backend | Owner connection string used by Alembic (creates tables, roles, policies) |
| `FRONTEND_URL` | backend | Web app URL, used to build invitation links |
| `SUPABASE_URL` | both | Supabase project URL |
| `SUPABASE_ANON_KEY` | frontend | Public anon key (auth only) |
| `SUPABASE_JWKS_URL` | backend | JWKS endpoint for verifying access tokens |
| `SUPABASE_SERVICE_ROLE_KEY` | backend | Storage access (server only, never exposed to the browser) |
| `STORAGE_BUCKET` | backend | Private resume bucket name (default `resumes`) |
| `LLM_PROVIDER` / `LLM_MODEL` / `LLM_API_KEY` | backend | LLM adapter (`gemini`). Empty provider = AI off; uploads still extract text |
| `EMBEDDING_PROVIDER` / `EMBEDDING_MODEL` / `EMBEDDING_API_KEY` | backend | Embeddings for semantic similarity (`gemini`). Optional: matching works without them |
| `EMBEDDING_DIMENSIONS` | backend | Vector size, fixed at `768` by the database column |
| `MAX_UPLOAD_MB` | backend | Upload size limit (default `10`) |
| `MAX_PDF_PAGES` | backend | Page limit per resume (default `20`) |
| `SIGNED_URL_TTL_SECONDS` | backend | Lifetime of resume view links (default `300`, i.e. 5 minutes) |
| `WORKER_ENABLED` / `WORKER_POLL_SECONDS` / `WORKER_RETRY_BASE_SECONDS` | backend | In-process background worker (on by default; retries back off 10s, 20s, 40s) |
| `ORG_DAILY_PROCESSING_LIMIT` | backend | Per-org resume processing cap |
| `CORS_ORIGINS` | backend | Allowed frontend origins |
| `SENTRY_DSN` | both | Error monitoring (optional) |
| `NEXT_PUBLIC_API_URL` | frontend | Backend base URL |

Never commit `.env` files, API keys, real resumes, or personal candidate data.

## Database migrations

```bash
cd backend
alembic revision --autogenerate -m "describe change"   # create
alembic upgrade head                                    # apply
alembic downgrade -1                                    # roll back one
```

Any migration that adds an organization-owned table must also add its RLS policy.

## API documentation

FastAPI serves interactive OpenAPI docs at `/docs` (Swagger) and `/redoc`. All endpoints sit under `/api/v1`. Organization-scoped requests need a Bearer token and an `X-Org-Id` header, and the backend checks the caller's membership on every request.

Endpoint reference: [`docs/api-design.md`](docs/api-design.md)

## Testing

```bash
# Backend
cd backend
pytest                       # all tests
pytest tests/tenancy         # cross-organization isolation suite (uses a separate talentflow_test DB)

# Frontend
cd frontend
npm run test                 # unit (Vitest)
npm run test:e2e             # end-to-end golden path (Playwright) against a running stack;
                             # needs E2E_EMAIL / E2E_PASSWORD of a verified test account

# AI (run from the project root)
python scripts/check_ai.py           # verify the provider key: one real extraction + embedding
python scripts/eval_matching.py      # scorer vs. human labels (no key needed)
python scripts/eval_parsing.py       # extraction precision/recall (calls the real LLM)
```

## Deployment

| Component | Provider |
|---|---|
| Frontend | Render Web Service (Node, `next start`) |
| Backend | Render Web Service (Docker: migrations, then API and worker) |
| Database / Auth / Storage | Supabase (Postgres + pgvector, Auth, private Storage) |
| CI | GitHub Actions |

Everything is described in [`render.yaml`](render.yaml); the step-by-step guide (production Supabase project, secrets, verification) is [`docs/deployment.md`](docs/deployment.md).

Free-tier notes: the backend sleeps when idle, so the first request after a break is slow. Supabase projects pause after a period of inactivity. Background jobs resume on wake because the queue lives in Postgres. Check provider pricing and terms (including commercial-use rules) before deploying.

## Security & privacy

- HTTPS only; strict CORS
- Managed authentication (Supabase); a JWT is verified on every request
- Organization isolation in the API layer **and** PostgreSQL RLS, covered by automated cross-tenant tests
- Private resume storage with short-lived signed URLs
- Upload validation: extension allowlist, magic-byte MIME check, size and page limits
- Rate limiting on upload, AI and invitation endpoints
- No resumes, tokens or contact details in logs
- Audit log for sensitive actions
- Candidate deletion removes the database records, embeddings, match results, and stored files (files first, so nothing is orphaned in the bucket)
- Optional per-organization retention period: inactive candidates are purged automatically
- Security headers (HSTS in production, `nosniff`, frame denial); the API container runs as a non-root user
- Error reports (Sentry) are scrubbed of emails, phones, request bodies and auth headers

## Responsible AI

- AI output supports recruiter decisions. It does not make them.
- Protected characteristics (age, gender, ethnicity, religion, disability, and similar) are never extracted, inferred, or used as matching inputs.
- Every extracted field and match explanation shows its source evidence.
- Missing or uncertain information is labeled as such, never invented.
- Recruiters can correct extractions and override suggestions.
- The matching formula is documented and versioned, and it is evaluated against a synthetic labeled set. Disparate-impact checks are planned, not done yet. See [`docs/matching-methodology.md`](docs/matching-methodology.md).
- Match scores are heuristic assistance signals, not scientifically validated measures of ability.

## Known limitations

- PDF only. Scanned PDFs without a text layer are not supported yet (no OCR).
- Resumes are processed one at a time, which suits beta volume.
- Analytics hide metrics when the sample is too small to be meaningful.
- The free hosting tier has no uptime guarantee.
- On Gemini's free tier, Google may use submitted text to improve its products: use synthetic resumes only, and enable billing on the key before processing real candidates.
- The matching evaluation set is small, synthetic and labeled by the developer, so its numbers show the scorer works as designed, not that it predicts job performance.

## Roadmap

- DOCX support and OCR
- Bulk resume processing
- Email and calendar integrations
- Public job application pages and a candidate portal
- Advanced search and saved filters
- Subscriptions and billing
- Audit export and organization policies
- Broader matching evaluation and fairness testing

## Documentation

| Document | Contents |
|---|---|
| [`details.md`](details.md) | Product and technical specification |
| [`docs/architecture.md`](docs/architecture.md) | System design, modules, data model, tenancy, AI pipelines |
| [`docs/execution-plan.md`](docs/execution-plan.md) | Phased build plan, acceptance tests, risks |
| [`docs/database-schema.md`](docs/database-schema.md) | Every table and column, RLS notes (generated from the models) |
| [`docs/api-design.md`](docs/api-design.md) | Conventions, permissions, every endpoint (generated from OpenAPI) |
| [`docs/deployment.md`](docs/deployment.md) | Production setup on Render + Supabase, verification, troubleshooting |
| [`docs/beta/`](docs/beta/README.md) | Beta playbook: outreach, onboarding, feedback triage, metrics, decision template |
| [`docs/matching-methodology.md`](docs/matching-methodology.md) | Scoring formula, evaluation results, limitations |

## License

To be decided (for example, MIT). Add a `LICENSE` file before the repository goes public.
