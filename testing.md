# TalentFlow AI: Manual Testing Guide

A complete, step-by-step guide to manually test **every page and feature** of TalentFlow AI and
confirm it works. Follow it top to bottom the first time (about 3–4 hours); afterwards, use the
page sections on their own to re-test what changed.

> **Golden rules while testing**
> - Use **only fictional resumes** (the ones in this project). Never upload a real person's resume:
>   the free Gemini tier may use submitted text.
> - Never paste passwords or API keys into notes, screenshots, GitHub issues or chats.
> - Write down every failure in the **Results log** (section 9) with the test ID, what you did and what you saw.

---

## Contents

1. [How to use this guide](#1-how-to-use-this-guide)
2. [Complete testing roadmap](#2-complete-testing-roadmap)
3. [Preparation](#3-preparation)
4. [File usage guide](#4-file-usage-guide)
5. [Page-by-page tests](#5-page-by-page-tests) (26 pages and shared elements)
6. [Cross-cutting tests](#6-cross-cutting-tests): roles, data isolation, errors, privacy, mobile
7. [Automated tests](#7-automated-tests)
8. [Known issues and limits](#8-known-issues-and-limits)
9. [Results log and sign-off](#9-results-log-and-sign-off)

---

## 1. How to use this guide

- Every test has an **ID** (for example `JOB-05`). Use it when you report a problem.
- Each test has **Steps** (what to do) and **Expected** (what you should see). If what you see
  differs in any way, it's a **fail**: note it.
- **Who** says which role to be signed in as. Roles, from most to least powerful:
  **owner → admin → recruiter → viewer**.
- Symbols: ✅ pass · ❌ fail · ⏭ skipped (say why).
- "AI" tests need the Gemini key in `backend\.env` (it's already set up). Without it, those
  features show a clear "AI features are not configured" message instead.

---

## 2. Complete testing roadmap

Do the stages in order: each one creates what the next one needs.

| Stage | What | Sections | Time |
|---|---|---|---|
| **A** | Start the app and run the automatic checks | 3.1–3.3, 7 | 20 min |
| **B** | Prepare test accounts and files | 3.4–3.5 | 15 min |
| **C** | Public pages: landing, terms, privacy, 404 | 5.1 | 10 min |
| **D** | Accounts: sign up, confirm email, sign in, password reset, sign out | 5.2 | 20 min |
| **E** | Workspace: onboarding, dashboard, organization switcher, team and invitations | 5.3 | 25 min |
| **F** | Recruiting: jobs, AI skill suggestions, upload (good and bad files), candidates, AI profile, corrections | 5.4–5.5 | 45 min |
| **G** | Pipeline, match explanations, interview kit, notes, notifications | 5.6–5.7 | 35 min |
| **H** | Analytics, interviews page, organization settings, audit log, feedback, deletion | 5.8–5.9 | 25 min |
| **I** | Cross-cutting: role permissions, two-organization isolation, errors, privacy, mobile | 6 | 40 min |
| **J** | Record results, fix or report failures, sign off | 9 | 10 min |

```text
Start app ─► Automatic checks ─► Accounts ─► Workspace & team ─► Jobs ─► Upload & AI profile
   ─► Pipeline & match ─► Interview kit ─► Analytics/settings/audit ─► Roles & isolation ─► Sign-off
```

---

## 3. Preparation

### 3.1 Start the application

You need **Docker Desktop** running (wait for "Engine running").

**Window 1: database**
```powershell
cd D:\TalentFlow_AI
docker compose up -d db
docker compose ps          # talentflow-db must show "Up (healthy)"
```

**Window 2: backend API** (keep open)
```powershell
cd D:\TalentFlow_AI\backend
..\venv\Scripts\python.exe -m alembic upgrade head            # applies any new migrations; safe every time
..\venv\Scripts\python.exe -m uvicorn app.main:app --reload   # always uses the project's Python
```
Wait for `Application startup complete`.

**Window 3: web app** (keep open)
```powershell
cd D:\TalentFlow_AI\frontend
npm run dev
```
Wait for `Ready`.

### 3.2 Health checks

| ID | Steps | Expected |
|---|---|---|
| ENV-01 | Open http://localhost:8000/health | `{"status":"ok"}` |
| ENV-02 | Open http://localhost:8000/docs | Swagger page listing all API endpoints (auth, organizations, jobs, candidates, documents, pipeline, matching, interviews, analytics, audit, feedback, notifications) |
| ENV-03 | Open http://localhost:3000 | Landing page loads with no error |
| ENV-04 | In window 4 (venv active, in `D:\TalentFlow_AI`): `python scripts\check_ai.py` | Ends with **All good.**: one real extraction (name, email, skills) and embeddings `2 vectors x 768 dims` |

### 3.3 Window 2 (backend) is your error monitor

Keep an eye on window 2 while testing. Every request prints one JSON line. A line with
`"status": 500` or the word `Traceback` means a bug: write down the test ID and copy the
**route and status only**. Lines with `"level": "WARNING"` for expected failures (for example a
rejected upload) are fine.

**If the backend fails with `No module named 'sentry_sdk'`** (traceback mentions `Python311`): it was started with Windows' own Python, not the project's. Use the two `..\venv\Scripts\python.exe -m …` commands above exactly as written.

**If the browser shows `Runtime ChunkLoadError`:** stop window 3 (Ctrl+C), run
`Remove-Item -Recurse -Force .next` inside `D:\TalentFlow_AI\frontend`, start `npm run dev`
again and press Ctrl+Shift+R in the browser. It happens when a production build replaces the
dev server's files; it isn't an app bug. Mark the test you were on as ⏭ and redo it.

### 3.4 Test accounts you need

| Account | Use | How |
|---|---|---|
| **A: Owner** | Main tester, creates the organization | Your confirmed account (fix the password with **Forgot password?** if needed) |
| **B: Teammate** | Invited into A's organization; switch its role to test permissions | A second email address you can open (a Gmail "+" alias works: `yourname+tfb@gmail.com`) |
| **C: Outsider** | Owns a *different* organization; tests isolation | A third email (for example `yourname+tfc@gmail.com`) |

Use a **normal window** for A and a **private/incognito window** for B (and later C), so you
can be signed in as two people at once.

### 3.5 Test files

| What | Where | Used in |
|---|---|---|
| 20 fictional resumes (PDF) | `D:\TalentFlow_AI\scripts\labeled_data\pdfs\r01.pdf` … `r20.pdf` | Upload, AI profile, match, pipeline tests |
| "Bad" files for upload safety | Run once: `python scripts\make_test_files.py` → creates `D:\TalentFlow_AI\test_files\` | UPL-05 … UPL-11 |
| Demo organization with data | Already created: **Northwind Talent (demo)** (or run `seed_demo_data.py`, see 4.3) | Analytics, pipeline, interviews pages |

Which resume to use for what:

| File | Fictional person | Good for |
|---|---|---|
| `r01.pdf` | Priya Raman, Senior Backend Engineer | Strong match for a backend job |
| `r03.pdf` | Aisha Bello, Junior Python Developer | Weak match (little experience) |
| `r07.pdf` | Hannah Fischer, Backend Developer | Strong match; used by the automated E2E test |
| `r08.pdf` | Liam O'Connor, Frontend Engineer | Frontend job tests |
| `r14.pdf` | Grace Kim, Data Analyst | Data analyst job tests |
| `r19.pdf` | Maria Gonzalez, Registered Nurse | **Privacy test**: the resume lists a birth date and marital status that must never appear in the profile |
| `r20.pdf` | Tom Becker, Sales Manager | Unrelated profile: should match "Limited" |

---

## 4. File usage guide

Every helper file in the project: what it's for, when to use it and how.

### 4.1 Documents (read these)

| File | Purpose | When to use it |
|---|---|---|
| `completion_briefing.md` | The project's record: what each phase built, how to run it, your to-do list, common problems | Whenever you need to know "what exists" or "how do I run it" |
| `testing.md` (this file) | Manual test plan for every page | Before a release, after big changes, before inviting beta testers |
| `README.md` | Public overview of the project for GitHub | Show the project to others |
| `docs/architecture.md` | How the system is designed | Understand how parts fit together |
| `docs/execution-plan.md` | The 6-phase, 57-step plan and the beta acceptance tests (A1–A11) | Check what each step required |
| `docs/database-schema.md` | Every database table and column (generated) | Look up a field name |
| `docs/api-design.md` | Every API endpoint, roles, error format (generated) | Look up an endpoint; also see http://localhost:8000/docs |
| `docs/matching-methodology.md` | How match scores are calculated, evaluation results, limits | Explain a score; answer "how accurate is it?" |
| `docs/deployment.md` | Step-by-step guide to put the app online (Render + Supabase) | When you deploy |
| `docs/beta/README.md` | Beta playbook overview and what's measured | Start of the beta |
| `docs/beta/outreach.md` | Messages to invite beta testers | Finding testers (Step 53) |
| `docs/beta/onboarding.md` | 15-minute setup call script, check-in questions, follow-up email | Each tester call (Step 54) |
| `docs/beta/feedback-triage.md` | How to turn feedback into prioritized GitHub issues (P0–P3) | Weekly during the beta (Step 56) |
| `docs/beta/decision-template.md` | Template to decide what to build after the beta | End of the beta (Step 57) |

### 4.2 Test data

| File | Purpose | How to use it |
|---|---|---|
| `scripts/labeled_data/pdfs/r01–r20.pdf` | 20 fictional resumes, ready to upload | Drag into **Upload resumes** in the app |
| `scripts/labeled_data/resumes/r01–r20.txt` | The same resumes as text (the source of the PDFs) | Read them to know what the AI *should* find |
| `scripts/labeled_data/labels.json` | The "correct answers": each resume's name, email, title, skills and years, 3 jobs, and 60 human match judgements | Used by the evaluation scripts; also handy to check AI results by hand |
| `test_files/*` (after `make_test_files.py`) | Files that must be **rejected** or **fail** safely | Upload safety tests UPL-05…11 |
| `scripts/results/*.json` | Saved evaluation results (parsing and matching baselines) | Compare after changing the AI or scoring |

### 4.3 Scripts (run from `D:\TalentFlow_AI` with the venv active: `venv\Scripts\Activate.ps1`)

| Script | Purpose | Command | Notes |
|---|---|---|---|
| `scripts/check_ai.py` | Checks the Gemini key: one real extraction and one embedding | `python scripts\check_ai.py` | `--models` lists model names your key can use |
| `scripts/make_test_files.py` | Creates the bad/edge-case upload files | `python scripts\make_test_files.py` | Output in `test_files\` (git-ignored) |
| `scripts/seed_demo_data.py` | Creates a demo organization (3 jobs, 20 candidates in all stages, 6 weeks of history) using the real app logic | `python scripts\seed_demo_data.py --owner-email <your login email> --org-name "Demo 2"` | The account must have signed in once. Uses Gemini and uploads 20 files to your bucket |
| `scripts/eval_parsing.py` | Measures AI resume-reading accuracy on the 20 resumes | `python scripts\eval_parsing.py --save` | Calls Gemini 20 times (~2 min) |
| `scripts/eval_matching.py` | Compares match bands with human judgements | `python scripts\eval_matching.py` | No key needed. `--parsed scripts\results\parsing-<date>.json` = end-to-end |
| `scripts/beta_report.py` | Beta numbers: funnel, repeat use, failures, AI cost and speed, feedback counts | `python scripts\beta_report.py --days 30 --include-demo` | `--save` writes an anonymized report; `--feedback` writes feedback text to the private `beta_private\` |
| `scripts/latency_from_logs.py` | API speed per endpoint from saved backend logs | `python scripts\latency_from_logs.py <log file>` | For production logs downloaded from Render |
| `scripts/gen_reference_docs.py` | Regenerates `docs/database-schema.md` and `docs/api-design.md` | `python scripts\gen_reference_docs.py` | Run after changing models or endpoints |

### 4.4 Deployment and project files (no manual use while testing)

| File | Purpose |
|---|---|
| `render.yaml` | Tells Render how to run the API and the web app (used when deploying) |
| `backend/Dockerfile`, `.dockerignore` | How the backend is packaged for the server |
| `docker-compose.yml` | Runs the local database |
| `.env.example` | List of every setting, with explanations (copy to `backend\.env`) |
| `.github/workflows/ci.yml` | Automatic checks on GitHub for every push |
| `.github/ISSUE_TEMPLATE/*.yml` | Bug / UX / Feature request forms on GitHub (beta feedback) |
| `frontend/tests/e2e/golden-path.spec.ts` | Automated browser test of the main workflow (section 7.3) |

---

## 5. Page-by-page tests

The app has **26 pages** plus shared elements (sidebar, top bar). URLs with `[id]` contain a
record's id; you reach them by clicking, not typing.

| # | Page | URL | Who can open it |
|---|---|---|---|
| 1 | Landing | `/` | Everyone |
| 2 | Beta terms | `/terms` | Everyone |
| 3 | Privacy notice | `/privacy` | Everyone |
| 4 | Not found | any wrong URL | Everyone |
| 5 | Sign up | `/signup` | Everyone |
| 6 | Sign in | `/login` | Everyone |
| 7 | Forgot password | `/forgot-password` | Everyone |
| 8 | Reset password | `/reset-password` | From the reset email link |
| 9 | Auth callback | `/auth/callback` | From email links (automatic) |
| 10 | Onboarding | `/onboarding` | Signed in |
| 11 | Invitation | `/invite/[token]` | From an invite link |
| 12 | Dashboard | `/dashboard` | Members |
| 13 | Jobs list | `/jobs` | Members |
| 14 | New job | `/jobs/new` | Recruiter and above |
| 15 | Job detail | `/jobs/[id]` | Members |
| 16 | Edit job | `/jobs/[id]/edit` | Recruiter and above |
| 17 | Upload resumes | `/jobs/[id]/upload` | Recruiter and above |
| 18 | Candidates list | `/candidates` | Members |
| 19 | Candidate profile | `/candidates/[id]` | Members |
| 20 | Application (match + interview kit) | `/applications/[id]` | Members |
| 21 | Pipeline board | `/pipeline` | Members |
| 22 | Interviews | `/interviews` | Members |
| 23 | Analytics | `/analytics` | Members |
| 24 | Team | `/settings/team` | Members (managing: admin and above) |
| 25 | Organization settings | `/settings/organization` | Members (editing: owner only) |
| 26 | Audit log | `/settings/audit` | Admin and owner |

---

### 5.1 Public pages (Stage C)

#### Page 1: Landing (`/`)
**Purpose:** explains the product and leads to sign-up. Open it **signed out** (or in a private window).

| ID | Steps | Expected |
|---|---|---|
| LND-01 | Open http://localhost:3000 | Header with **Sign in** and **Join the beta**; headline "Recruit smarter. Hire better. With AI that shows its work." |
| LND-02 | Scroll down the whole page | Sections in order: hero → problem → **What it does** (6 feature cards) → **How it works** (4 numbered steps) → **Responsible by design** + **Privacy and security** → **Join the free beta** → **Questions** (FAQ) → footer |
| LND-03 | Click **See how it works** | Page scrolls to "How it works" |
| LND-04 | Click each FAQ question | Answer opens; the "+" rotates; click again closes it |
| LND-05 | Click **Sign in** | Goes to `/login` |
| LND-06 | Click **Join the beta** / **Create a free account** | Goes to `/signup` |
| LND-07 | Footer: click **Beta terms**, then **Privacy** | Opens `/terms` and `/privacy` |
| LND-08 | Read the page for claims | Nothing promises automatic hiring decisions; it says "Nothing is rejected automatically" |

#### Page 2: Beta terms (`/terms`) and Page 3: Privacy notice (`/privacy`)
**Purpose:** what testers agree to, and what data is stored and why.

| ID | Steps | Expected |
|---|---|---|
| LGL-01 | Open `/terms` | Title "Beta terms", "Last updated 3 December 2026 · Beta", sections: It's a beta, AI assists, Your data, Acceptable use, Feedback, Liability, Ending |
| LGL-02 | Open `/privacy` | Title "Privacy notice", sections: two roles, what we store, why, processors (Supabase, Render, Google Gemini, Sentry), protection, retention, rights, changes |
| LGL-03 | Check the operator and contact text | Without settings: "the TalentFlow AI team" and "the address in your beta invitation". After setting `NEXT_PUBLIC_OPERATOR_NAME` and `NEXT_PUBLIC_CONTACT_EMAIL` in `frontend\.env.local` and restarting window 3: your name and a clickable email |
| LGL-04 | Click **TalentFlow AI** in the header | Back to the landing page |

#### Page 4: Not found

| ID | Steps | Expected |
|---|---|---|
| NF-01 | Open http://localhost:3000/this-does-not-exist | A "not found" page (Next.js 404), no crash |

---

### 5.2 Accounts (Stage D)

#### Page 5: Sign up (`/signup`)
**Purpose:** create an account. Use account **B** in a private window.

| ID | Steps | Expected |
|---|---|---|
| SUP-01 | Open `/signup` | Fields: **Work email**, **Password**, **Confirm password**; text "Free during beta. No credit card needed."; consent line linking to **beta terms** and **privacy notice** |
| SUP-02 | Enter mismatched passwords → **Create account** | Error "Passwords do not match." No account created |
| SUP-03 | Password shorter than 8 characters | The browser blocks the form (minimum 8) |
| SUP-04 | Valid email + matching 8+ character passwords → **Create account** | Message **"Check your email"** |
| SUP-05 | Open the email from Supabase and click the confirmation link | You arrive signed in (through `/auth/callback`) at **onboarding** (no organization yet) |
| SUP-06 | Try signing up again with the same email | Supabase shows a message or sends no new account; no duplicate is created |

#### Page 6: Sign in (`/login`)

| ID | Steps | Expected |
|---|---|---|
| LGN-01 | Open `/login` | Fields **Email**, **Password**, **Sign in** button, **Forgot password?** link, link to sign up |
| LGN-02 | Wrong password → **Sign in** | Red message "Invalid login credentials"; you stay on the page |
| LGN-03 | Unconfirmed account → **Sign in** | Message "Email not confirmed" |
| LGN-04 | Correct email + password | Button shows "Signing in…", then the dashboard (or onboarding if you have no organization) |
| LGN-05 | Signed out, open http://localhost:3000/jobs directly | Redirected to `/login?next=/jobs`; after signing in you land on **Jobs** |
| LGN-06 | Look for **Continue with Google** | Shown **only if** Google is enabled in Supabase (Authentication → Providers). While it's off, the button is hidden. When on: clicking it opens Google's account chooser and you return signed in |

#### Page 7: Forgot password and Page 8: Reset password

| ID | Steps | Expected |
|---|---|---|
| PWD-01 | `/login` → **Forgot password?** | Page "Reset your password": "We'll email you a link to choose a new password." |
| PWD-02 | Enter your email → **Send reset link** | "If an account exists for that email, a reset link is on its way." (same message for unknown emails, so accounts can't be guessed) |
| PWD-03 | Open the email link | Page "Choose a new password" with **New password** and **Confirm password** |
| PWD-04 | Enter mismatched passwords | "Passwords do not match." |
| PWD-05 | Enter matching passwords → **Save password** | Signed in; you can now log in with the new password |
| PWD-06 | Open the same reset link again later | "Link expired" / "This reset link is invalid or has expired." |

#### Page 9: Auth callback (`/auth/callback`)
Tested by SUP-05 and PWD-03 (it only processes the email link and forwards you). Open it
directly: it should forward you or show a short message, never crash.

#### Sign out (top bar)

| ID | Steps | Expected |
|---|---|---|
| OUT-01 | Click **Sign out** (top right) | Back to `/login`; the browser's Back button doesn't show your data |

---

### 5.3 Workspace and team (Stage E)

#### Page 10: Onboarding (`/onboarding`)
**Purpose:** create your first (or another) organization.

| ID | Steps | Expected |
|---|---|---|
| ONB-01 | As B (new account, no organization) | Page "Create your workspace" with **Organization name** (placeholder "Acme Recruiting"), no sidebar |
| ONB-02 | Enter one character → **Create organization** | Validation error (minimum 2 characters) |
| ONB-03 | Enter "B Test Agency" → **Create organization** | "Creating…", then the dashboard, signed in as **owner** |
| ONB-04 | As an existing member, open `/onboarding` | "Create another organization" option; creating one adds it to the organization switcher |

> For the team tests, B must later join **A's** organization by invitation (TEAM-03). An
> organization B created here is fine to keep: it helps test the organization switcher.

#### Page 12: Dashboard (`/dashboard`)
**Purpose:** the home page: what needs doing, key numbers and shortcuts.

| ID | Steps | Expected |
|---|---|---|
| DSH-01 | Sign in as A | Organization name as the title and "You're signed in as Owner"; buttons **New job**, **Upload resumes**, **Pipeline** |
| DSH-02 | In a **brand-new** organization (e.g. B's own) | **Getting started** card "0 of 4 done": Create your first job · Open the job · Upload resumes · Invite a teammate; each step links to the right page |
| DSH-03 | Complete a step (e.g. create a job), go back to the dashboard | That step is ticked and crossed out; the count goes up; when all 4 are done the card disappears |
| DSH-04 | Switch to **Northwind Talent (demo)** | 4 number cards: Open jobs (3), Active applicants, Hires, Interview → offer. A card with fewer than 5 data points shows "—" and "Not enough data yet". Hover a card to see its definition |
| DSH-05 | **Pipeline** card | One bar per stage that has applications (empty stages hidden); the numbers match the Pipeline board; **Open board** goes to `/pipeline` |
| DSH-06 | **Open jobs** card | Up to 5 open jobs with their applicant counts; click one → job page; **All jobs** → `/jobs` |
| DSH-07 | **Recent candidates** card | The 5 newest candidates with "Added today / N days ago"; a resume still processing or failed shows its status; click → profile |
| DSH-08 | **See all analytics** | Goes to `/analytics` |
| DSH-09 | As a **viewer** | Same numbers and lists, but **no** New job / Upload / Pipeline buttons and **no** Getting started card |

#### Shared: sidebar, top bar, organization switcher, notification bell, feedback

| ID | Steps | Expected |
|---|---|---|
| NAV-01 | As owner, look at the sidebar | Dashboard, Jobs, Candidates, Pipeline, Interviews, Analytics, Team, Organization, **Audit log** |
| NAV-02 | Click each item | The matching page opens; the current item is highlighted |
| NAV-03 | As recruiter or viewer | **Audit log** is not in the sidebar |
| NAV-04 | Organization switcher (top left): pick another organization | All pages now show that organization's data (for example switch to **Northwind Talent (demo)**: Jobs shows its 3 jobs) |
| NAV-05 | Refresh the page after switching | The chosen organization stays selected |
| BELL-01 | Click the 🔔 bell with nothing new | "Notifications" panel: "Nothing yet." |
| BELL-02 | Let teammate B move a candidate's stage in A's organization (PIP-07), then look at A's bell | A red unread count; the notification says "<name> moved to <Stage> for <job>" |
| BELL-03 | Click a notification / mark all read | The count goes down to zero |
| FB-01 | Click **Feedback** (top bar) | Dialog "Send feedback": 4 kinds (Something's broken / Confusing / Idea / Other), message, optional 1–5 rating |
| FB-02 | Send with an empty or 1–2 character message | The browser blocks it (minimum 3 characters) |
| FB-03 | Choose "Confusing", type a message, pick 4 → **Send** | "Thank you! We read every message." |
| FB-04 | Check it was stored: `python scripts\beta_report.py --days 1 --include-demo --feedback` | The report's Feedback section counts it; `beta_private\feedback-<date>.md` contains the message and the page as a route (ids replaced by `[id]`) |

#### Page 24: Team (`/settings/team`)
**Purpose:** see members, invite teammates, change roles, remove people.

| ID | Steps | Expected |
|---|---|---|
| TEAM-01 | As A, open **Team** | **Members** list (you as Owner), **Invite a teammate** form (Email, Role with help text), **Pending invitations** |
| TEAM-02 | Invite B's email as **Recruiter** → **Create invite link** | "Invite link (shown once)" appears: copy it. B appears in **Pending invitations** |
| TEAM-03 | In B's private window, open the invite link | Invitation page (see Page 11) → **Accept invitation** → B is in A's organization as Recruiter |
| TEAM-04 | Refresh A's Team page | B is listed in **Members** as Recruiter; the pending invitation is gone |
| TEAM-05 | Change B's role to **Viewer**, then **Admin**, then back to **Recruiter** | Role changes save; B's sidebar and buttons change after B refreshes (section 6.1) |
| TEAM-06 | Try to change your own role or remove the last owner | Not allowed: clear message (an organization always keeps an owner) |
| TEAM-07 | Invite a test email, then revoke it from **Pending invitations** | It disappears; that link no longer works (INV-03) |
| TEAM-08 | Invite the same email twice | Second attempt is refused with a clear message (one pending invitation per email) |
| TEAM-09 | Remove a member (use a throwaway invite, not B) | They disappear from Members and lose access |

#### Page 11: Invitation (`/invite/[token]`)

| ID | Steps | Expected |
|---|---|---|
| INV-01 | Open a valid link while signed out | Sent to **Sign in** (with a link to sign up); after signing in you return to the invitation |
| INV-02 | Signed in with the **invited** email → **Accept invitation** | "Joining…", then the dashboard of that organization |
| INV-03 | Open a revoked, used or edited link | "Invitation unavailable" |
| INV-04 | Open a valid link signed in with a **different** email | Refused: the invite is only for the invited email |

---

### 5.4 Jobs (Stage F)

Sign in as **A**, in **your own** organization (not the demo).

#### Page 13: Jobs list (`/jobs`)

| ID | Steps | Expected |
|---|---|---|
| JOB-01 | Open **Jobs** with no jobs | Empty state message and **New job** button |
| JOB-02 | After creating jobs (JOB-04…): look at the table | Columns Title, Location, Type, Status, Applicants |
| JOB-03 | Type in **Search jobs** ("Search title, department, location…"); choose a status in the filter; tick **Show archived** | The list filters immediately; archived jobs appear only when ticked |

#### Page 14: New job (`/jobs/new`) with AI skill suggestions

| ID | Steps | Expected |
|---|---|---|
| JOB-04 | **New job**: leave Title empty → **Create job** | The browser blocks it (title required, 2+ characters) |
| JOB-05 | Experience Min 8, Max 3 → **Create job** | Error "Minimum experience can't be more than maximum." |
| JOB-06 | Title "Backend Engineer", Department "Engineering", Location "Remote", Type Full time, Experience 3 to 7. Required skills: type `Python` + Enter, `PostgreSQL` + Enter. Type `python` + Enter again | Skills appear as chips; the second "python" is ignored (no duplicates, case-insensitive); × removes a chip |
| JOB-06b | Paste `Python, SQL; Docker` into **Required skills** | Becomes 3 separate skills |
| JOB-06c | Type a whole sentence (over 100 characters) as a skill → Enter | Not added; red message: "… is too long: keep each skill under 100 characters" |
| JOB-07 | Paste this description: *"Build and run the Python services behind our logistics platform: REST APIs, PostgreSQL data models and Docker-based deployments. Kubernetes, AWS and Redis experience is a plus."* → **Suggest from description** | "Reading…", then suggestions: **Required** (e.g. Python, PostgreSQL, REST APIs, Docker) and **Preferred** (e.g. Kubernetes, AWS, Redis) as tickable chips. Hovering a chip shows its quote |
| JOB-08 | Untick one suggestion → **Add selected to the form** | Ticked skills are added to the right lists without duplicates; experience fills in only if those boxes were empty |
| JOB-09 | **Suggest** with a 1-line description | Hint: "Enter a title and at least a few sentences of description first." (no AI call) |
| JOB-10 | **Create job** | The job page opens; status **Draft** |
| JOB-11 | With the AI key removed (advanced, optional) | **Suggest** shows "AI features are not configured on this server." |

#### Page 15: Job detail (`/jobs/[id]`)

| ID | Steps | Expected |
|---|---|---|
| JOB-12 | Look at the page | Title, status badge, department/location/type, **Requirements** (Experience, Required skills, Preferred skills), **Description**, applicants list ("No applicants yet") |
| JOB-13 | **Move to:** **Open** | Status becomes Open. Allowed moves: Draft → Open/Closed; Open → Paused/Closed; Paused → Open/Closed; Closed → Open |
| JOB-14 | **Archive** | Job marked archived; status buttons hidden; **Restore job** shown; it disappears from the Jobs list unless **Show archived** is ticked |
| JOB-15 | **Restore job** | Back to normal |

#### Page 16: Edit job (`/jobs/[id]/edit`)

| ID | Steps | Expected |
|---|---|---|
| JOB-16 | **Edit** → change the title and add a preferred skill → save | Changes appear on the job page |
| JOB-17 | Clear the description and save | Saved as empty ("No description yet.") |

---

### 5.5 Upload, candidates and AI profile (Stage F)

#### Page 17: Upload resumes (`/jobs/[id]/upload`)

| ID | Steps | Expected |
|---|---|---|
| UPL-01 | Open the **Backend Engineer** job (Open) → **Upload resumes** | Drop zone "Drag resumes here" and **Choose files** |
| UPL-02 | Drag in `r01.pdf`, `r03.pdf`, `r20.pdf` | Each file shows **Queued → Processing → Ready** within about 10–60 seconds |
| UPL-03 | Click **View candidate** on r01 | The candidate profile opens (Page 19) |
| UPL-04 | Upload `r01.pdf` again | "Already uploaded before. Reused the existing file." (no second copy, no second AI call) |
| UPL-05 | Upload `test_files\notes.txt` | Refused: "Only PDF files are accepted." |
| UPL-06 | Upload `test_files\empty.pdf` | Refused: "The file is empty." |
| UPL-07 | Upload `test_files\fake.pdf` | Refused: "This file is not a real PDF" |
| UPL-08 | Upload `test_files\locked.pdf` | Refused: "Password-protected PDFs aren't supported" |
| UPL-09 | Upload `test_files\too-many-pages.pdf` | Refused: "Resumes can have at most 20 pages" |
| UPL-10 | Upload `test_files\too-big.pdf` | Refused: "Maximum size is 10 MB" |
| UPL-11 | Upload `test_files\scanned.pdf` | Accepted, then **Failed**: "This looks like a scanned PDF with no text. Scanned resumes aren't supported yet." |
| UPL-12 | Watch window 2 during UPL-05…11 | Warnings are fine; **no** `500` and no Traceback |

#### Page 18: Candidates list (`/candidates`)

| ID | Steps | Expected |
|---|---|---|
| CAN-01 | Open **Candidates** | Table: Candidate, Resume (status), Applications, Added. AI-read names (e.g. "Priya Raman") instead of file names |
| CAN-02 | Search "Priya", then "python", then a file name ("r03") | Matches by name, email, skill and file name ("Name, email, skill or file name…") |
| CAN-03 | Filter **Stage** = Screening (after moving someone, PIP-02) | Only candidates with an application in that stage |
| CAN-04 | Search "zzzz" | "No candidates match. Try a different search." |
| CAN-05 | **Upload resumes** (top right) → upload `r08.pdf` → **Done** | Uploaded **without a job**: appears in the list with 0 applications |

#### Page 19: Candidate profile (`/candidates/[id]`)
Open **Priya Raman** (r01).

| ID | Steps | Expected |
|---|---|---|
| CP-01 | Look at the header | Name as title, current title as subtitle |
| CP-02 | **Profile** card | Full name, Current title, Email, Phone, Location, Experience (years) and Skills, each with a badge **AI · high/medium/low**, and an **Evidence** link |
| CP-03 | Click **Evidence** under a few values | A quote appears; open the PDF (CP-09) and confirm the quote is really in the resume |
| CP-04 | Compare with `scripts\labeled_data\resumes\r01.txt` | Name, email, title, skills and ~6–7 years match the text |
| CP-05 | **Experience and education** card | Roles with employer and dates; education |
| CP-06 | **Correct** → change Current title to "Staff Engineer" and Experience to 9; remove a skill and add "Go" → **Save corrections** | Values show a green **Verified** badge; Skills show Verified |
| CP-07 | Click **Use the AI value again → title** | Title returns to the AI value with its AI badge |
| CP-08 | **Resume text** card | The PDF's text, readable |
| CP-09 | **Resume files** → **View PDF** | The PDF opens in a new tab (a private link that expires in 5 minutes). After 5+ minutes, reloading that tab fails (expected) |
| CP-10 | **Applications** card | "Backend Engineer" with a stage dropdown, **AI match and interview kit →** link, and "History and notes" |
| CP-11 | **Add to an open job** → pick another open job | A second application appears |
| CP-12 | **Privacy check**: upload `r19.pdf` (nurse) and open her profile | **No** birth date and **no** marital status anywhere in the profile (they are in the resume on purpose) |

---

### 5.6 Pipeline and notes (Stage G)

#### Page 21: Pipeline board (`/pipeline`)

| ID | Steps | Expected |
|---|---|---|
| PIP-01 | Open **Pipeline** | Columns Applied, Screening, Shortlisted, Interview, Offer, Hired, Rejected, Withdrawn, each with a count. Cards show name, job, "Nd in stage", a **match score badge** and a **Match** link |
| PIP-02 | Drag Priya's card from Applied to **Screening** | Allowed columns light up while dragging; the card moves; the count updates |
| PIP-03 | Drag a card to **Rejected** | Dialog asks for a **Reason (visible to your team)**; can't save without one; after saving the card is in Rejected |
| PIP-04 | Drag a Rejected card back to Applied | Allowed (re-open). Rejected/Withdrawn can only go back to active stages |
| PIP-05 | Move a card all the way to **Hired**, then try to drag it | It can't be dragged: Hired is final |
| PIP-06 | Filter **All jobs** → one job | Only that job's cards |
| PIP-07 | **Conflict test:** open the same candidate in A's and B's windows; B moves the stage; then A moves it from the old stage | A gets a clear message that it was "moved to <Stage> by someone else. Refresh and try again." Nothing is overwritten |
| PIP-08 | Click a name / **Match** | Opens the candidate profile / the application page |

#### Notes and history (candidate page → "History and notes", or application page)

| ID | Steps | Expected |
|---|---|---|
| NOTE-01 | Add a note "Good API experience" → **Add note** | Appears with your email and time |
| NOTE-02 | Edit and delete **your own** note | Works |
| NOTE-03 | As B (even as admin), look at A's note | B can read it but not edit or delete it: only the author can |
| NOTE-04 | **History** | Every stage change: from → to, who, when, and the reason for rejections |

---

### 5.7 Match explanation and interview kit (Stage G)

#### Page 20: Application (`/applications/[id]`)
Open via **AI match and interview kit →** for Priya (Backend Engineer).

| ID | Steps | Expected |
|---|---|---|
| APP-01 | Header | Candidate name (link), "Applied to <job>" (link), stage dropdown |
| APP-02 | **AI match** card | Score with a band (**Strong / Moderate / Limited evidence**) and a 2–3 sentence summary |
| APP-03 | **How the score is made up** | 5 bars with weights: Required skills 40%, Preferred skills 15%, Experience fit 20%, Semantic similarity 20%, Title relevance 5% |
| APP-04 | Skills lists | ✓ matched skills, each with an **Evidence** quote ("mentioned in resume" if found in the text); ✗ missing skills |
| APP-05 | **Experience** | Candidate years vs the job's range |
| APP-06 | **Uncertain or unknown** (yellow box), if shown | Explains what couldn't be measured (e.g. AI-estimated years) |
| APP-07 | **Assistance signal** note | Disclaimer that the score must not be the only reason for a decision |
| APP-08 | **Recalculate** | The score refreshes (same result if nothing changed) |
| APP-09 | Compare r01 (Priya), r03 (Aisha) and r20 (Tom) for the Backend Engineer job | Priya: Strong; Aisha: Limited or Moderate (few years); Tom: Limited |
| APP-10 | Correct Priya's skills (remove "Python") → come back after ~10 seconds | The match is recalculated automatically: Python now listed as missing; the score drops |
| APP-11 | Brand-new application before processing finishes | "Calculating…", then updates by itself |

**Interview kit** (same page)

| ID | Steps | Expected |
|---|---|---|
| IK-01 | First visit | "No questions yet." and **Suggest questions** |
| IK-02 | **Suggest questions** | "Generating…", then a **Candidate summary (AI)** and questions grouped by competency, with follow-ups and a rationale; "0 of N approved" |
| IK-03 | Read the questions | Job-related only: nothing about age, family, nationality, health, religion and so on |
| IK-04 | **Approve** a question | Turns green "Approved"; the count goes up |
| IK-05 | ✏️ Edit a question → **Save** | Labelled "AI suggestion, edited"; **its approval is cleared** (approve again) |
| IK-06 | 🗑 Delete a question | It disappears |
| IK-07 | **+ Add your own question** with a competency and question | Added, approved, labelled "Written by recruiter" |
| IK-08 | Tick **Approved only** | Only approved questions are shown |
| IK-09 | **Suggest more** | New drafts are added; your approved and edited questions are **kept** |
| IK-10 | As a **viewer** | Can read the kit; no Suggest/Approve/Edit buttons |

---

### 5.8 Interviews and analytics (Stage H)

Switch to **Northwind Talent (demo)**: it has realistic data.

#### Page 22: Interviews (`/interviews`)

| ID | Steps | Expected |
|---|---|---|
| ITV-01 | Open **Interviews** | Everyone in the **Interview** stage, with job and match badge |
| ITV-02 | Click one | Opens their application page (interview kit) |
| ITV-03 | In an organization with nobody in Interview | "No one is in the Interview stage" |

#### Page 23: Analytics (`/analytics`)

| ID | Steps | Expected |
|---|---|---|
| ANL-01 | Open **Analytics** | 6 metric cards: Open jobs, Applicants in pipeline, Active applicants, Hires, Interview → offer, Average time to hire |
| ANL-02 | Hover or focus the ⓘ next to each metric | The definition of how it's counted |
| ANL-03 | Cards with few data points | "Not enough data (n of 5 needed)" instead of a misleading number |
| ANL-04 | **Applications by stage** and **Applications per job** | Bars and numbers; job names link to the job |
| ANL-05 | **Average time in stage** | Per stage: average days and the number of finished stays |
| ANL-06 | **Hand count:** count the cards per column on the Pipeline board (all jobs) | The numbers match **Applications by stage** exactly |
| ANL-07 | In a brand-new organization | Zeros and "Not enough data", no errors |

---

### 5.9 Settings, audit, deletion (Stage H)

Back in **your own** organization as **A (owner)**.

#### Page 25: Organization settings (`/settings/organization`)

| ID | Steps | Expected |
|---|---|---|
| ORG-01 | Open **Organization** | **General** (Organization name) and **Data retention** (Keep until deleted by hand / 90 days / 6 months / 1 year / 2 years) with an explanation |
| ORG-02 | Rename to "A Test Recruiting" → **Save settings** | "Settings saved." The new name shows in the switcher |
| ORG-03 | Set retention to **1 year** → save; reload | Still 1 year |
| ORG-04 | Set retention back to **Keep until deleted by hand** | Saved |
| ORG-05 | As B (admin or recruiter) | Fields greyed out: "Only the owner can change these settings." |

> The automatic deletion itself runs every 6 hours and only removes candidates inactive for
> longer than the period, so it can't be checked by hand quickly. It's covered by the
> automated test `test_retention_purge_deletes_only_old_inactive_candidates` (section 7).

#### Page 26: Audit log (`/settings/audit`)

| ID | Steps | Expected |
|---|---|---|
| AUD-01 | Open **Audit log** as owner | Table: When, Who, Action, Details, newest first |
| AUD-02 | Find your earlier actions | `member.role_changed`, `invitation.created`, `job.created`, `document.uploaded`, `document.accessed` (View PDF), `application.stage_changed`, `candidate.updated`, `organization.retention_changed` |
| AUD-03 | **Filter**: Candidates, Pipeline, Team members… | Only those actions |
| AUD-04 | **Load older events** (with more than 50 events) | More rows, no duplicates |
| AUD-05 | Read the Details column | Only ids, stage names and field names: **no** emails, phone numbers, names or note text |
| AUD-06 | As recruiter or viewer, open `/settings/audit` directly | "Admins only" |

#### Deleting a candidate (Candidate profile)

| ID | Steps | Expected |
|---|---|---|
| DEL-01 | As owner/admin, open `r20` (Tom Becker) → **Delete candidate** | Dialog explains it's permanent; **Delete permanently** stays disabled until you type `DELETE` |
| DEL-02 | Type `DELETE` → **Delete permanently** | Back to Candidates; Tom is gone from the list and the pipeline |
| DEL-03 | Check the bucket: Supabase → Storage → `resumes` | Tom's PDF file is gone |
| DEL-04 | Audit log | `candidate.deleted` with reason "manual" and a document count, no name |
| DEL-05 | As recruiter | No **Delete candidate** button |

---

## 6. Cross-cutting tests

### 6.1 Role permissions (Stage I)

Change **B's role** on the Team page (as A), then have B **refresh**. Tick what B can do:

| Action | Viewer | Recruiter | Admin | Owner |
|---|---|---|---|---|
| See jobs, candidates, pipeline, analytics, matches | ✅ | ✅ | ✅ | ✅ |
| Create/edit jobs, AI skill suggestions | ❌ | ✅ | ✅ | ✅ |
| Upload resumes, correct profiles | ❌ | ✅ | ✅ | ✅ |
| Move stages, add notes | ❌ | ✅ | ✅ | ✅ |
| Generate/approve interview questions | ❌ | ✅ | ✅ | ✅ |
| Invite/remove members, change roles | ❌ | ❌ | ✅ | ✅ |
| Delete candidates, see Audit log | ❌ | ❌ | ✅ | ✅ |
| Change organization name and retention | ❌ | ❌ | ❌ | ✅ |
| Send feedback | ✅ | ✅ | ✅ | ✅ |

| ID | Steps | Expected |
|---|---|---|
| ROLE-01 | Check each row above for each role | ❌ actions are hidden or disabled in the interface |
| ROLE-02 | While doing ROLE-01, watch window 2 | No `500` errors. If a refused action is attempted, the request line shows `403`. (Forced API attempts are covered by the automated permission tests) |

### 6.2 Data isolation between organizations (most important)

Use account **C** (its own organization) in a private window.

| ID | Steps | Expected |
|---|---|---|
| ISO-01 | As C, look at Jobs, Candidates, Pipeline, Analytics, Audit log | **None** of A's data: empty lists |
| ISO-02 | Copy the URL of one of A's candidates (e.g. `/candidates/<id>`) and open it as C | "Not found": **never** A's data. Same for `/jobs/<id>` and `/applications/<id>` |
| ISO-03 | As C, the organization switcher | Only C's organizations |
| ISO-04 | Upload the **same** `r01.pdf` in C's organization | Treated as new for C (not "already uploaded"): duplicate detection never crosses organizations |

> ISO tests are also covered automatically by 48 attack tests per run (`pytest tests/tenancy`, section 7).

### 6.3 Errors and recovery

| ID | Steps | Expected |
|---|---|---|
| ERR-01 | Stop the backend (window 2: Ctrl+C) and click around the app | Pages show "Cannot reach the server" with **Try again**, not a blank page |
| ERR-02 | Start the backend again → **Try again** | The page loads |
| ERR-03 | Stop the database (`docker compose stop db`) and open a page | A clear error; then `docker compose up -d db` and **Try again** works |
| ERR-04 | Open `/candidates/00000000-0000-0000-0000-000000000000` | Error with **Try again** (not found), no crash |
| ERR-05 | **Rate limit** (optional): in `backend\.env` add `RATE_LIMIT_AI_PER_MINUTE=2`, restart window 2, click **Suggest from description** 3 times quickly | The 3rd shows "Too many AI requests. Please wait N seconds and try again." **Remove the line afterwards** and restart |
| ERR-06 | Click around fast on lists | Grey placeholder "skeleton" rows while loading |

### 6.4 Privacy

| ID | Steps | Expected |
|---|---|---|
| PRV-01 | Scroll through window 2's log after your testing | No resume text, no candidate emails, no phone numbers, no tokens. Request lines show routes like `/api/v1/candidates/{candidate_id}` |
| PRV-02 | `r19.pdf` profile (CP-12) | No birth date, no marital status |
| PRV-03 | Interview questions (IK-03) | Job-related only |
| PRV-04 | Audit log details (AUD-05) | No personal details |
| PRV-05 | `python scripts\beta_report.py --days 1 --save --include-demo` then open `docs\beta\reports\beta-report-<date>.md` | Organizations appear as "Org 1, Org 2…"; no feedback text |

### 6.5 Mobile and accessibility (quick checks)

| ID | Steps | Expected |
|---|---|---|
| MOB-01 | Chrome → F12 → device toolbar → iPhone size; open landing, login, jobs, candidate | Readable, nothing cut off; the landing page stacks into one column |
| A11Y-01 | Use only the keyboard (Tab, Enter, Esc) to sign in, open a job, open the Feedback dialog and close it with Esc | Everything reachable; a visible focus ring |
| A11Y-02 | Chrome F12 → **Lighthouse** → Mobile → Analyze on the landing page | Accessibility and Best practices scores look reasonable (aim for 90+) |

---

## 7. Automated tests

Run these before manual testing (Stage A) and again before a release.

### 7.1 Backend (about 8–10 minutes)
```powershell
cd D:\TalentFlow_AI\backend
..\venv\Scripts\Activate.ps1
pytest                 # expected: 301 passed
pytest tests/tenancy   # just the organization-isolation attack suite
ruff check .           # expected: All checks passed!
mypy app               # expected: Success: no issues found
```

### 7.2 Frontend
```powershell
cd D:\TalentFlow_AI\frontend
npm run test           # expected: 41 passed
npm run lint           # expected: no output (no problems)
npm run typecheck      # expected: no output
npm run build          # expected: 28 routes built
```

### 7.3 End-to-end browser test (automated golden path)
Signs in, creates a job, uploads `r07.pdf`, checks the AI profile and match, moves the stage
and checks the board, then checks that errors offer "Try again". The app must be running.
```powershell
cd D:\TalentFlow_AI\frontend
npx playwright install chromium          # first time only
$env:E2E_EMAIL = "<a confirmed test account>"
$env:E2E_PASSWORD = "<its password>"
npm run test:e2e                          # expected: 2 passed
```
Without `E2E_EMAIL`/`E2E_PASSWORD` the tests are **skipped**, not failed.

### 7.4 AI quality
```powershell
cd D:\TalentFlow_AI
python scripts\check_ai.py               # All good.
python scripts\eval_matching.py          # 100% band agreement on hand-labeled profiles
python scripts\eval_parsing.py           # skills precision ~98%, recall ~96%, years within ±1: 100%
```

---

## 8. Known issues and limits

Expected behavior, not bugs (unless the description below is wrong):

| Area | What you'll see | Status |
|---|---|---|
| Scanned PDFs | Fail with "scanned PDF" | No OCR yet (roadmap) |
| Word (.docx) resumes | Rejected | PDF only (roadmap) |
| Google sign-in | No "Continue with Google" button | Hidden until Google is enabled in Supabase (see `completion_briefing.md` → Common problems) |
| AI on free tier | Rarely "busy or unavailable" (Google's 503) | Retried automatically (2 more tries, then backup models). If it still shows: wait a minute and try again |
| First request after a pause (online version) | Slow (30–60 s) | Free hosting wakes up from sleep |
| Retention purge | Not visible immediately | Runs every 6 hours; automated test covers it |
| Signed resume links | Stop working after 5 minutes | By design (privacy) |

---

## 9. Results log and sign-off

Copy this table into a new file (for example `test-results-<date>.md`, outside Git if it has
notes about real people) and fill it in as you go.

| Test ID | Result (✅/❌/⏭) | What you saw (if not ✅) | Date |
|---|---|---|---|
| ENV-01 | | | |
| … | | | |

**How to report a failure:** test ID, steps you did, expected vs actual, a screenshot
(without personal data), and the matching red line from window 2 (route and status only).
Open a GitHub issue with the **Bug** template, or send it to Claude to fix.

### Sign-off checklist

- [ ] Stage A: health checks and all automated tests pass (301 backend, 41 frontend)
- [ ] Stage C: public pages
- [ ] Stage D: sign up, sign in, password reset, sign out
- [ ] Stage E: onboarding, switcher, team and invitations, bell, feedback
- [ ] Stage F: jobs, AI suggestions, all 11 upload tests, candidates, AI profile, corrections
- [ ] Stage G: pipeline (incl. conflict test), notes, match explanation, interview kit
- [ ] Stage H: interviews, analytics (hand count matches), organization settings, audit log, deletion
- [ ] Stage I: role table, **isolation (ISO-01…04)**, errors, privacy, mobile
- [ ] Every ❌ is reported and either fixed or written down as a known issue
- [ ] Ready for deployment (`docs/deployment.md`)
