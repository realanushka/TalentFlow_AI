# Beta playbook (Week 5)

Goal: 5–10 real recruiters in 2–3 organizations use TalentFlow AI for their actual workflow,
so we learn what works, what breaks and what to build next, with numbers rather than guesses.

> **Before inviting anyone:** the app is live (`docs/deployment.md`), the E2E test passes on
> production, `NEXT_PUBLIC_OPERATOR_NAME` / `NEXT_PUBLIC_CONTACT_EMAIL` are set, and you've
> decided the AI data question: either testers use **synthetic resumes only** (the free Gemini
> tier), or you've enabled **billing** on the Gemini key and updated the privacy notice.

## The five steps

| Step | What | Where | Done when |
|---|---|---|---|
| 53 | Find testers | [`outreach.md`](outreach.md) | 5+ say yes, across 2–3 organizations |
| 54 | Onboard | [`onboarding.md`](onboarding.md), in-app `/terms` and `/privacy`, demo video | Each tester's organization exists and has created a job |
| 55 | Observe | `python scripts/beta_report.py` (weekly) | The funnel shows where people stop |
| 56 | Collect feedback | In-app **Feedback** button + weekly calls → GitHub Issues ([`feedback-triage.md`](feedback-triage.md)) | Issues are labelled and prioritized |
| 57 | Decide what's next | [`decision-template.md`](decision-template.md) | A written decision in `docs/beta/` |

## Suggested two-week rhythm

| Day | Do |
|---|---|
| 1–2 | Send outreach (`outreach.md`), book walkthrough calls |
| 3–5 | Walkthrough calls (`onboarding.md`); each tester sets up their organization during the call |
| 7 | First `beta_report.py --save --feedback`; triage feedback into issues; fix blockers |
| 8–12 | Second round of calls (`onboarding.md` → check-in questions); keep fixing blockers |
| 14 | Final report, then fill in `decision-template.md` |

## What we measure (and how)

| Measure | Source | Where it shows |
|---|---|---|
| Funnel: job created → resume uploaded → parsed → match viewed → stage moved | `jobs`, `documents`, `usage_events` (`match.viewed`), `stage_history` | `beta_report.py` → Funnel |
| Repeat use | Days each person was active (audit log + usage events) | `beta_report.py` → Repeat usage |
| Parse failure rate and reasons | `documents.status` / `error_code` | `beta_report.py` → Resume processing |
| AI cost per resume | `usage_events` `ai.call` token counts × price | `beta_report.py --price-in … --price-out …` |
| Time to a parsed profile (p50/p95) | `documents.created_at` → `updated_at` | `beta_report.py` → Resume processing |
| AI latency (p50/p95) per purpose | `ai.call` `ms` | `beta_report.py` → AI usage |
| API latency per endpoint (p50/p95) | Request logs (`duration_ms`) | `scripts/latency_from_logs.py <downloaded Render log>` |
| What testers think | Feedback button, calls | `beta_report.py --feedback` (private) + GitHub Issues |

**Privacy rules for the beta data:** usage events never contain names, emails or resume
content. Saved reports anonymize organizations ("Org 1"). Feedback text may contain personal
details, so it's written only to the git-ignored `beta_private/` folder: never commit it,
never paste it into issues verbatim.

Running the report against production: in a PowerShell session, set `MIGRATIONS_DATABASE_URL`
and `DATABASE_URL` to the production owner connection (`docs/deployment.md` step 2), run the
script from `D:\TalentFlow_AI`, then remove the variables (`Remove-Item Env:MIGRATIONS_DATABASE_URL, Env:DATABASE_URL`).
