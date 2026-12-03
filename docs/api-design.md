# API design

> **Generated** by `python scripts/gen_reference_docs.py` from FastAPI's OpenAPI schema.
> Interactive docs with request/response bodies: `/docs` on a running backend.

## Conventions

- Base path `/api/v1`, JSON in and out (resume upload is `multipart/form-data`).
- **Auth:** `Authorization: Bearer <Supabase access token>`, verified against the
  project's JWKS. **Tenant:** `X-Org-Id: <organization id>` on organization-scoped calls;
  it only *selects* an organization, and access comes from the membership row.
- Another organization's ids always produce **404** (never 403), so their existence
  isn't revealed. Missing permission in your own organization gives **403**.
- Errors are RFC 7807 `application/problem+json` with a stable `code`, e.g.
  `{"status": 409, "code": "stage_conflict", "title": "Conflict", "detail": "…"}`.
  Validation errors (422) list field locations and messages, never the submitted values.
- Long work (resume parsing, embeddings, match scoring) runs in the background queue;
  poll `GET /documents/{id}/status` or `GET /applications/{id}/match`.
- Stage moves send `expected_stage`: a stale screen gets **409** instead of overwriting.
- Rate limits (per user, **429** with `Retry-After`): uploads 30/min, AI endpoints
  10/min, invitations 20/hour. Resume processing is also capped per organization per day.
- Lists use `limit`/`offset`; the audit log uses an opaque `cursor`.

## Permissions

| Role | Can |
|---|---|
| viewer | read jobs, candidates, pipeline, matches, analytics, team |
| recruiter | + create/edit jobs, upload and correct candidates, move stages, notes, AI actions |
| admin | + manage team and invitations, delete candidates, read the audit log |
| owner | + organization settings (name, retention) |

## Endpoints

### analytics

| Method | Path | Notes |
|---|---|---|
| `GET` | `/api/v1/analytics/overview` | Overview |

### audit

| Method | Path | Notes |
|---|---|---|
| `GET` | `/api/v1/audit-logs` | List Audit Logs |

### candidates

| Method | Path | Notes |
|---|---|---|
| `GET` | `/api/v1/candidates` | List Candidates |
| `POST` | `/api/v1/candidates` | Create Candidate |
| `DELETE` | `/api/v1/candidates/{candidate_id}` | Permanently delete the candidate, their resume files, applications, notes, matches |
| `GET` | `/api/v1/candidates/{candidate_id}` | Get Candidate |
| `PATCH` | `/api/v1/candidates/{candidate_id}` | Update Candidate |

### documents

| Method | Path | Notes |
|---|---|---|
| `POST` | `/api/v1/documents/upload` | Accepted for processing (202). Poll `GET /documents/{id}/status` for progress. |
| `GET` | `/api/v1/documents/{document_id}/status` | Document Status |
| `GET` | `/api/v1/documents/{document_id}/url` | A short-lived link to view the PDF. Every request is recorded in the audit log. |

### feedback

| Method | Path | Notes |
|---|---|---|
| `POST` | `/api/v1/feedback` | Stored in the sender's organization; read by the product team with |

### health

| Method | Path | Notes |
|---|---|---|
| `GET` | `/health` | Health |

### interviews

| Method | Path | Notes |
|---|---|---|
| `GET` | `/api/v1/applications/{application_id}/interview-questions` | Get Kit |
| `POST` | `/api/v1/applications/{application_id}/interview-questions` | AI suggestions (drafts). Replaces earlier unapproved, unedited AI drafts only. |
| `POST` | `/api/v1/applications/{application_id}/interview-questions/custom` | Add Question |
| `DELETE` | `/api/v1/interview-questions/{question_id}` | Delete Question |
| `PATCH` | `/api/v1/interview-questions/{question_id}` | Edits clear the approval: an edited question must be approved again. |
| `POST` | `/api/v1/interview-questions/{question_id}/approve` | Approve Question |

### invitations

| Method | Path | Notes |
|---|---|---|
| `GET` | `/api/v1/invitations/{token}` | Show which organization and role an invitation is for, before accepting. |
| `POST` | `/api/v1/invitations/{token}/accept` | Join the organization. The signed-in email must match the invited email. |

### jobs

| Method | Path | Notes |
|---|---|---|
| `GET` | `/api/v1/jobs` | List Jobs |
| `POST` | `/api/v1/jobs` | Create Job |
| `POST` | `/api/v1/jobs/criteria/extract` | AI suggestions for required/preferred skills and experience from pasted text. |
| `GET` | `/api/v1/jobs/{job_id}` | Get Job |
| `PATCH` | `/api/v1/jobs/{job_id}` | Update Job |
| `POST` | `/api/v1/jobs/{job_id}/archive` | Archive Job |
| `POST` | `/api/v1/jobs/{job_id}/criteria/extract` | AI suggestions from the saved job description. Confirm them with PATCH /jobs/{id}. |
| `POST` | `/api/v1/jobs/{job_id}/restore` | Restore Job |
| `PATCH` | `/api/v1/jobs/{job_id}/status` | draft → open → paused ⇄ open → closed (closed jobs can be re-opened). |

### matching

| Method | Path | Notes |
|---|---|---|
| `GET` | `/api/v1/applications/{application_id}/match` | Get Match |
| `POST` | `/api/v1/applications/{application_id}/match` | Recompute now from the current profile and job (scoring is local and fast). |

### me

| Method | Path | Notes |
|---|---|---|
| `GET` | `/api/v1/me` | The signed-in user and every organization they belong to (with their role). |

### notifications

| Method | Path | Notes |
|---|---|---|
| `GET` | `/api/v1/notifications` | Your notifications in the active organization, newest first. |
| `POST` | `/api/v1/notifications/read-all` | Mark All Read |
| `POST` | `/api/v1/notifications/{notification_id}/read` | Mark Read |

### organizations

| Method | Path | Notes |
|---|---|---|
| `POST` | `/api/v1/organizations` | Create an organization. The caller becomes its owner. |
| `GET` | `/api/v1/organizations/current` | Get Current Organization |
| `PATCH` | `/api/v1/organizations/current` | Update Current Organization |
| `GET` | `/api/v1/organizations/invitations` | List Invitations |
| `POST` | `/api/v1/organizations/invitations` | Invite a teammate. `accept_url` is returned once; share it with the invitee. |
| `DELETE` | `/api/v1/organizations/invitations/{invitation_id}` | Revoke Invitation |
| `GET` | `/api/v1/organizations/members` | List Members |
| `DELETE` | `/api/v1/organizations/members/{user_id}` | Remove Member |
| `PATCH` | `/api/v1/organizations/members/{user_id}` | Change Member Role |

### pipeline

| Method | Path | Notes |
|---|---|---|
| `GET` | `/api/v1/applications` | List Applications |
| `POST` | `/api/v1/applications` | Create Application |
| `GET` | `/api/v1/applications/{application_id}` | Get Application |
| `GET` | `/api/v1/applications/{application_id}/history` | Stage History |
| `GET` | `/api/v1/applications/{application_id}/notes` | List Notes |
| `POST` | `/api/v1/applications/{application_id}/notes` | Add Note |
| `PATCH` | `/api/v1/applications/{application_id}/stage` | Move to another stage. `expected_stage` must match the current stage (else 409). |
| `DELETE` | `/api/v1/notes/{note_id}` | Delete Note |
| `PATCH` | `/api/v1/notes/{note_id}` | Update Note |
| `GET` | `/api/v1/pipeline/board` | Kanban data: one column per stage (optionally for a single job). |

