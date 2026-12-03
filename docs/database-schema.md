# Database schema

> **Generated** by `python scripts/gen_reference_docs.py` from the SQLAlchemy models.
> Edit the models (and add an Alembic migration), not this file.

PostgreSQL 16 with `pgvector`. Every primary key is a UUID. Every table with an
`organization_id` column has **Row Level Security enabled and forced**, with the
`tenant_isolation` policy `organization_id = app_current_org()`. The API connects as
`talentflow_app` (no `BYPASSRLS`) and sets `app.org_id` per transaction after the
membership check. Exceptions: `users` (global, no RLS) and `organizations`/`memberships`/
`invitations`, whose policies also allow the signed-in user's own rows
(migration `0003`). `audit_logs` is append-only for the app role (INSERT/SELECT).

Two `SECURITY DEFINER` functions are the only way to act across organizations, and each
does one thing: `claim_processing_job()` (worker queue claim, `0004`) and
`enqueue_retention_purges()` (queue retention purges, `0006`).

## Tables

[`applications`](#applications), [`audit_logs`](#audit-logs), [`candidate_embeddings`](#candidate-embeddings), [`candidate_skills`](#candidate-skills), [`candidates`](#candidates), [`documents`](#documents), [`feedback`](#feedback), [`interview_kits`](#interview-kits), [`interview_questions`](#interview-questions), [`invitations`](#invitations), [`job_embeddings`](#job-embeddings), [`job_skills`](#job-skills), [`jobs`](#jobs), [`match_results`](#match-results), [`memberships`](#memberships), [`notes`](#notes), [`notifications`](#notifications), [`organizations`](#organizations), [`processing_jobs`](#processing-jobs), [`stage_history`](#stage-history), [`usage_events`](#usage-events), [`users`](#users)

### applications

_RLS ✅_

| Column | Type | Null | Notes |
|---|---|---|---|
| `job_id` | UUID | no | → `jobs.id` (cascade) |
| `candidate_id` | UUID | no | → `candidates.id` (cascade), indexed |
| `stage` | varchar(20) | no |  |
| `stage_changed_at` | timestamptz | no |  |
| `created_by` | UUID | yes | → `users.id` (set null) |
| `id` | UUID | no | PK |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |
| `organization_id` | UUID | no | → `organizations.id` (cascade), indexed |

Constraints and indexes: unique(job_id, candidate_id); index `ix_applications_org_job_stage` (applications.organization_id, applications.job_id, applications.stage)

### audit_logs

_RLS ✅_

| Column | Type | Null | Notes |
|---|---|---|---|
| `actor_id` | UUID | yes | → `users.id` (set null) |
| `action` | varchar(80) | no |  |
| `entity_type` | varchar(40) | no |  |
| `entity_id` | UUID | yes |  |
| `metadata` | JSONB | no |  |
| `ip` | varchar(45) | yes |  |
| `created_at` | timestamptz | no |  |
| `id` | UUID | no | PK |
| `organization_id` | UUID | no | → `organizations.id` (cascade), indexed |

Constraints and indexes: index `ix_audit_logs_org_created` (audit_logs.organization_id, audit_logs.created_at)

### candidate_embeddings

_RLS ✅_

| Column | Type | Null | Notes |
|---|---|---|---|
| `owner_id` | UUID | no | → `candidates.id` (cascade) |
| `id` | UUID | no | PK |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |
| `organization_id` | UUID | no | → `organizations.id` (cascade), indexed |
| `chunk_type` | varchar(30) | no |  |
| `content_hash` | varchar(64) | no |  |
| `model_version` | varchar(100) | no |  |
| `embedding` | VECTOR(768) | no |  |

Constraints and indexes: unique(owner_id, chunk_type)

### candidate_skills

_RLS ✅_

| Column | Type | Null | Notes |
|---|---|---|---|
| `candidate_id` | UUID | no | → `candidates.id` (cascade), indexed |
| `skill` | varchar(100) | no |  |
| `normalized_skill` | varchar(100) | no | indexed |
| `source` | varchar(20) | no |  |
| `evidence` | TEXT | yes |  |
| `id` | UUID | no | PK |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |
| `organization_id` | UUID | no | → `organizations.id` (cascade), indexed |

### candidates

_RLS ✅_

| Column | Type | Null | Notes |
|---|---|---|---|
| `full_name` | varchar(200) | yes |  |
| `email` | varchar(320) | yes |  |
| `phone` | varchar(50) | yes |  |
| `profile_json` | JSONB | no |  |
| `profile_verified_json` | JSONB | no |  |
| `extraction_meta` | JSONB | no |  |
| `created_by` | UUID | yes | → `users.id` (set null) |
| `id` | UUID | no | PK |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |
| `organization_id` | UUID | no | → `organizations.id` (cascade), indexed |

Constraints and indexes: unique index `uq_candidates_org_email` (candidates.organization_id, lower(email))

### documents

_RLS ✅_

| Column | Type | Null | Notes |
|---|---|---|---|
| `candidate_id` | UUID | no | → `candidates.id` (cascade), indexed |
| `storage_path` | varchar(500) | no |  |
| `original_filename` | varchar(255) | no |  |
| `mime_type` | varchar(100) | no |  |
| `size_bytes` | INTEGER | no |  |
| `page_count` | INTEGER | yes |  |
| `sha256` | varchar(64) | no |  |
| `status` | varchar(20) | no |  |
| `error_code` | varchar(50) | yes |  |
| `extracted_text` | TEXT | yes |  |
| `parser_version` | varchar(50) | yes |  |
| `ai_result_json` | JSONB | yes |  |
| `ai_prompt_version` | varchar(100) | yes |  |
| `ai_model_version` | varchar(100) | yes |  |
| `uploaded_by` | UUID | yes | → `users.id` (set null) |
| `id` | UUID | no | PK |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |
| `organization_id` | UUID | no | → `organizations.id` (cascade), indexed |

Constraints and indexes: unique(organization_id, sha256)

### feedback

_RLS ✅_

| Column | Type | Null | Notes |
|---|---|---|---|
| `user_id` | UUID | yes | → `users.id` (set null) |
| `category` | varchar(20) | no |  |
| `message` | TEXT | no |  |
| `page` | varchar(200) | yes |  |
| `rating` | INTEGER | yes |  |
| `created_at` | timestamptz | no |  |
| `id` | UUID | no | PK |
| `organization_id` | UUID | no | → `organizations.id` (cascade), indexed |

Constraints and indexes: index `ix_feedback_org_created` (feedback.organization_id, feedback.created_at)

### interview_kits

_RLS ✅_

| Column | Type | Null | Notes |
|---|---|---|---|
| `application_id` | UUID | no | → `applications.id` (cascade), unique |
| `candidate_summary` | TEXT | yes |  |
| `prompt_version` | varchar(100) | yes |  |
| `model_version` | varchar(100) | yes |  |
| `generated_by` | UUID | yes | → `users.id` (set null) |
| `id` | UUID | no | PK |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |
| `organization_id` | UUID | no | → `organizations.id` (cascade), indexed |

### interview_questions

_RLS ✅_

| Column | Type | Null | Notes |
|---|---|---|---|
| `application_id` | UUID | no | → `applications.id` (cascade) |
| `competency` | varchar(100) | no |  |
| `question` | TEXT | no |  |
| `follow_ups` | JSONB | no |  |
| `rationale` | varchar(500) | yes |  |
| `source` | varchar(20) | no |  |
| `edited` | BOOLEAN | no |  |
| `approved` | BOOLEAN | no |  |
| `approved_by` | UUID | yes | → `users.id` (set null) |
| `approved_at` | timestamptz | yes |  |
| `position` | INTEGER | no |  |
| `id` | UUID | no | PK |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |
| `organization_id` | UUID | no | → `organizations.id` (cascade), indexed |

Constraints and indexes: index `ix_interview_questions_app_position` (interview_questions.application_id, interview_questions.position)

### invitations

_RLS ✅_

| Column | Type | Null | Notes |
|---|---|---|---|
| `email` | varchar(320) | no |  |
| `role` | varchar(20) | no |  |
| `token_hash` | varchar(64) | no | unique |
| `expires_at` | timestamptz | no |  |
| `accepted_at` | timestamptz | yes |  |
| `revoked_at` | timestamptz | yes |  |
| `invited_by` | UUID | yes | → `users.id` (set null) |
| `id` | UUID | no | PK |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |
| `organization_id` | UUID | no | → `organizations.id` (cascade), indexed |

Constraints and indexes: unique index `uq_invitations_pending_org_email` (invitations.organization_id, invitations.email)

### job_embeddings

_RLS ✅_

| Column | Type | Null | Notes |
|---|---|---|---|
| `owner_id` | UUID | no | → `jobs.id` (cascade) |
| `id` | UUID | no | PK |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |
| `organization_id` | UUID | no | → `organizations.id` (cascade), indexed |
| `chunk_type` | varchar(30) | no |  |
| `content_hash` | varchar(64) | no |  |
| `model_version` | varchar(100) | no |  |
| `embedding` | VECTOR(768) | no |  |

Constraints and indexes: unique(owner_id, chunk_type)

### job_skills

_RLS ✅_

| Column | Type | Null | Notes |
|---|---|---|---|
| `job_id` | UUID | no | → `jobs.id` (cascade), indexed |
| `skill` | varchar(100) | no |  |
| `normalized_skill` | varchar(100) | no |  |
| `is_required` | BOOLEAN | no |  |
| `id` | UUID | no | PK |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |
| `organization_id` | UUID | no | → `organizations.id` (cascade), indexed |

Constraints and indexes: unique(job_id, normalized_skill)

### jobs

_RLS ✅_

| Column | Type | Null | Notes |
|---|---|---|---|
| `title` | varchar(200) | no |  |
| `department` | varchar(100) | yes |  |
| `location` | varchar(120) | yes |  |
| `employment_type` | varchar(20) | yes |  |
| `experience_min` | INTEGER | yes |  |
| `experience_max` | INTEGER | yes |  |
| `description` | TEXT | no |  |
| `status` | varchar(20) | no |  |
| `archived_at` | timestamptz | yes |  |
| `created_by` | UUID | yes | → `users.id` (set null) |
| `id` | UUID | no | PK |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |
| `organization_id` | UUID | no | → `organizations.id` (cascade), indexed |

Constraints and indexes: index `ix_jobs_org_status` (jobs.organization_id, jobs.status)

### match_results

_RLS ✅_

| Column | Type | Null | Notes |
|---|---|---|---|
| `application_id` | UUID | no | → `applications.id` (cascade) |
| `score` | INTEGER | no |  |
| `band` | varchar(20) | no |  |
| `components_json` | JSONB | no |  |
| `explanation_json` | JSONB | no |  |
| `scoring_version` | varchar(50) | no |  |
| `model_version` | varchar(100) | yes |  |
| `prompt_version` | varchar(100) | yes |  |
| `is_current` | BOOLEAN | no |  |
| `id` | UUID | no | PK |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |
| `organization_id` | UUID | no | → `organizations.id` (cascade), indexed |

Constraints and indexes: index `ix_match_results_app_current` (match_results.application_id, match_results.is_current)

### memberships

_RLS ✅_

| Column | Type | Null | Notes |
|---|---|---|---|
| `user_id` | UUID | no | → `users.id` (cascade), indexed |
| `role` | varchar(20) | no |  |
| `id` | UUID | no | PK |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |
| `organization_id` | UUID | no | → `organizations.id` (cascade), indexed |

Constraints and indexes: unique(organization_id, user_id)

### notes

_RLS ✅_

| Column | Type | Null | Notes |
|---|---|---|---|
| `application_id` | UUID | no | → `applications.id` (cascade), indexed |
| `author_id` | UUID | yes | → `users.id` (set null) |
| `content` | TEXT | no |  |
| `id` | UUID | no | PK |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |
| `organization_id` | UUID | no | → `organizations.id` (cascade), indexed |

### notifications

_RLS ✅_

| Column | Type | Null | Notes |
|---|---|---|---|
| `user_id` | UUID | no | → `users.id` (cascade) |
| `type` | varchar(50) | no |  |
| `message` | varchar(300) | no |  |
| `payload` | JSONB | no |  |
| `read_at` | timestamptz | yes |  |
| `created_at` | timestamptz | no |  |
| `id` | UUID | no | PK |
| `organization_id` | UUID | no | → `organizations.id` (cascade), indexed |

Constraints and indexes: index `ix_notifications_user_read` (notifications.user_id, notifications.read_at)

### organizations

_global (no organization)_

| Column | Type | Null | Notes |
|---|---|---|---|
| `name` | varchar(120) | no |  |
| `slug` | varchar(80) | no | unique |
| `retention_days` | INTEGER | yes |  |
| `id` | UUID | no | PK |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |

Constraints and indexes: check: `retention_days IS NULL OR retention_days BETWEEN 30 AND 3650`

### processing_jobs

_RLS ✅_

| Column | Type | Null | Notes |
|---|---|---|---|
| `type` | varchar(50) | no |  |
| `payload` | JSONB | no |  |
| `status` | varchar(20) | no |  |
| `attempts` | INTEGER | no |  |
| `max_attempts` | INTEGER | no |  |
| `run_after` | timestamptz | no |  |
| `locked_at` | timestamptz | yes |  |
| `last_error` | varchar(1000) | yes |  |
| `id` | UUID | no | PK |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |
| `organization_id` | UUID | no | → `organizations.id` (cascade), indexed |

Constraints and indexes: index `ix_processing_jobs_status_run_after` (processing_jobs.status, processing_jobs.run_after)

### stage_history

_RLS ✅_

| Column | Type | Null | Notes |
|---|---|---|---|
| `application_id` | UUID | no | → `applications.id` (cascade) |
| `from_stage` | varchar(20) | yes |  |
| `to_stage` | varchar(20) | no |  |
| `actor_id` | UUID | yes | → `users.id` (set null) |
| `reason` | varchar(500) | yes |  |
| `created_at` | timestamptz | no |  |
| `id` | UUID | no | PK |
| `organization_id` | UUID | no | → `organizations.id` (cascade), indexed |

Constraints and indexes: index `ix_stage_history_app_created` (stage_history.application_id, stage_history.created_at)

### usage_events

_RLS ✅_

| Column | Type | Null | Notes |
|---|---|---|---|
| `user_id` | UUID | yes | → `users.id` (set null) |
| `event` | varchar(50) | no |  |
| `entity_id` | UUID | yes |  |
| `props` | JSONB | no |  |
| `created_at` | timestamptz | no |  |
| `id` | UUID | no | PK |
| `organization_id` | UUID | no | → `organizations.id` (cascade), indexed |

Constraints and indexes: index `ix_usage_events_org_event_created` (usage_events.organization_id, usage_events.event, usage_events.created_at)

### users

_global (no organization)_

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `email` | varchar(320) | no | unique |
| `full_name` | varchar(200) | yes |  |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |

