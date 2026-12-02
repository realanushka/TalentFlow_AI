# Matching methodology

How TalentFlow AI turns a resume and a job into a match score, how that was evaluated, and
what the numbers do and don't mean.

> **Status:** scoring `v1+skills-v1`, prompt `resume_parse/v2`, model `gemini-3.5-flash-lite`. Baselines recorded 2026-12-02.
> The score is a heuristic **assistance signal**. It has not been validated as a predictor
> of job performance, and it must never be the only reason to advance or reject someone.

## 1. Pipeline

```text
PDF ─► text (PyMuPDF, pdfplumber fallback) ─► normalize
    ─► LLM extraction to ParsedResume (JSON schema, temperature 0)
    ─► Pydantic validation (one retry with the error list, then fail: nothing is saved)
    ─► evidence check (each value's quote must appear in the resume text, else flagged)
    ─► candidate profile (recruiter corrections always win over extracted values)
    ─► embeddings (optional) ─► score + explanation (stored with versions)
```

Code: `backend/app/ai/extraction/`, `backend/app/services/matching/`.

## 2. Inputs the scorer uses

| Input | From | Notes |
|---|---|---|
| Candidate skills | Effective profile | Recruiter list if set, else extracted skills whose evidence was verified. Flagged skills are ignored and listed as uncertain. |
| Resume text | Latest parsed document | A job skill named anywhere in the text (or a longer synonym, such as "Postgres" for "PostgreSQL") counts as found, with the surrounding sentence as evidence. |
| Years of experience | Effective profile | Recruiter value, or the LLM's estimate from dated roles (marked as uncertain). |
| Titles | Headline + work history titles | |
| Job criteria | Job | Required/preferred skills confirmed by a recruiter (AI suggestions are never applied automatically). |
| Embeddings | `candidate_embeddings`, `job_embeddings` | Optional. 768-dimension vectors; recomputed only when the text hash changes. |

**Never used:** name, email, phone, location, photo, age, gender, ethnicity, religion,
nationality, marital status, disability, or anything else not job-related. The extraction
prompt forbids protected characteristics, and the schema rejects unknown fields
(`extra="forbid"`), so they can't be stored. The interview prompt gets no contact details.

## 3. Skill normalization (`skills-v1`)

Lowercase, trimmed, punctuation tidied, trailing versions removed when separated by a space
("Python 3" becomes "python", but "S3" and "EC2" stay), then a synonym map: `js`/`es6` →
`javascript`, `k8s` → `kubernetes`, `postgres` → `postgresql`, `reactjs` → `react`,
`golang` → `go`, `restful apis` → `rest api`, and so on. Full list:
`backend/app/services/matching/skills.py`. Changing the map changes scores, so it is part
of the scoring version.

## 4. Score (`v1`)

Each component is a number from 0 to 1, or **unknown** when there is no data to measure it.

| Component | Weight | Formula |
|---|---|---|
| Required skills | 0.40 | found ÷ required |
| Preferred skills | 0.15 | found ÷ preferred |
| Experience fit | 0.20 | 1 inside the range; `years ÷ min` below it; 0.85 above the max |
| Semantic similarity | 0.20 | cosine(job, candidate) mapped from [0.40, 0.85] to [0, 1] |
| Title relevance | 0.05 | share of the job title's words (ignoring seniority words) found in the best candidate title |

`score = 100 × Σ wᵢ·cᵢ ÷ Σ wᵢ` over the **measured** components only. Unknown parts are
left out rather than counted as zero, and the explanation lists them as uncertain items.

Bands: **Strong** ≥ 75, **Moderate** ≥ 50, **Limited** below 50. If the measured
components carry less than 40% of the total weight, the band is **Not enough information**
and the UI hides the number.

The weights are a documented heuristic set before evaluation. They have not been fitted to
outcomes.

## 5. Explanation

Built from the numbers with templates, with no LLM involved, so it can only say what the
scoring found:

- matched required and preferred skills, each with its evidence quote and whether it came
  from the skills list or the resume text;
- missing required and preferred skills;
- experience: the candidate's years (and whether a recruiter verified them) against the
  job's range, plus the LLM's reasoning for its estimate;
- uncertain items: unmeasured components, AI-estimated values, and ignored unverified skills;
- a 2–3 sentence summary, and the assistance-signal disclaimer.

Each result stores `scoring_version`, `model_version` (embeddings) and `prompt_version`
(the profile's extraction prompt). Older results are kept as history (`is_current = false`).

## 6. Evaluation

Data: `scripts/labeled_data/`, which holds 20 synthetic resumes and 3 jobs (Backend
Engineer, Frontend Engineer, Data Analyst). Every person and company is fictional. One
resume deliberately includes a birth date and marital status to test that they are never
extracted.

- **Resume labels:** name, email, title, skills, and a years range that a careful reader
  takes from each resume.
- **Match labels:** a human fit judgement (strong, moderate or limited) for all 60
  job × resume pairs, written before running the scorer: 6 strong, 11 moderate, 43 limited.

### 6.1 Matching baseline, 2026-12-02 (`python scripts/eval_matching.py --save`)

Scorer `v1+skills-v1`, using the **hand-labeled** profiles, with embeddings off:

| Metric | Value |
|---|---|
| Exact band agreement | 100% (60 / 60) |
| Within one band | 100% |
| Cohen's κ | 1.00 |
| Spearman ρ (score vs label) | 0.80 |
| Mean score by human label | limited 24.8 · moderate 62.5 · strong 89.2 |

**How to read this honestly.** The developer who designed the weights also wrote the labels,
the resumes are clean, and the profiles are the ground truth. So this mostly confirms that the
code does what the design intends, and that the bands separate the obvious cases. It is
**not** evidence of real-world validity. The ρ of 0.80 (rather than 1.0) shows the score
still varies a lot within each band. Raw results: `scripts/results/matching-2026-12-02.json`.

### 6.2 Parsing baseline (`python scripts/eval_parsing.py --save`)

This needs the real LLM (`LLM_*` in `backend/.env`). It measures skills precision, recall and
F1 (normalized, unflagged skills only), name, email and title accuracy, years within ±1 of
the label, the number of flagged values, protected-trait leaks (must be 0), and latency.

Recorded 2026-12-02 on Gemini's free tier, `gemini:gemini-3.5-flash-lite` (the full Flash
models returned 503 "high demand" that day; the 2.5 models are closed to new keys):

| Metric | `resume_parse/v1` | `resume_parse/v2` |
|---|---|---|
| Resumes parsed / failed | 20 / 0 | 19 / 1 (transient provider error; the retry parsed it correctly) |
| Skills precision | 98.3% | 98.2% |
| Skills recall | 95.8% | 95.7% |
| Skills F1 | 0.970 | 0.969 |
| Name / email / title accuracy | 100% / 100% / 100% | 100% / 100% / 100% |
| Years of experience within ±1 of the label | **25%** | **100%** |
| Values flagged (evidence not found) | 0 | 0 |
| Protected-trait leaks (r19 lists a birth date and marital status) | 0 | 0 |
| Latency per resume, median / max | 2.2 s / 2.9 s | 2.1 s / 2.7 s |

**v1 → v2:** v1's estimates were consistently ~2 years too low because the model treated
"Present" as its training-time year. v2 puts today's date in the prompt. Other metrics
didn't change.

Remaining skill errors are about granularity, not invention: "REST APIs" mentioned only in an
experience bullet was sometimes missed (3 resumes), and combined labels were kept as one
skill ("Accessibility (WCAG)", "SCSS/CSS"). Raw results:
`scripts/results/parsing-2026-12-02-v1.json` and `parsing-2026-12-02.json` (v2).

### 6.3 End-to-end matching (`python scripts/eval_matching.py --parsed scripts/results/parsing-<date>.json`)

The same 60 pairs, but scored from the **AI-parsed** profiles (v2): the number closest to
real use.

| Metric | Value |
|---|---|
| Exact band agreement | 98.3% (59 / 60) |
| Within one band | 100% |
| Cohen's κ | 0.96 |
| Spearman ρ (score vs label) | 0.80 |
| Mean score by human label | limited 23.8 · moderate 62.5 · strong 89.8 |

The one disagreement: an intern with ~0 years (r17) for the Data Analyst job (1–4 years). The
human said *moderate* (3 of 4 required skills); the scorer said *limited* (44) because
experience fit is 0 at 0 years. That is a defensible design question (should "almost no
experience" be 0 or partial?), not a parsing error. r20 (the failed parse) counted as an
empty profile; its human label is *limited*, so this didn't change agreement. Raw:
`scripts/results/matching-2026-12-02-e2e.json`. The same caveats as 6.1 apply: one labeler,
who also designed the scorer.

## 7. Known limitations and next steps

- The set is small, synthetic, English-only and developer-labeled. Next: independent
  labelers, messier real-world-style formatting, and more roles.
- Semantic similarity is excluded from the baseline. Once embeddings are on, re-run and check
  that the [0.40, 0.85] cosine mapping suits the chosen embedding model.
- No disparate-impact analysis yet. It needs labeled demographic test variants (for example,
  identical resumes with different names) and is planned before any real-candidate use.
- Experience is a single estimate from dates and ignores relevance and overlap between roles.
- Title relevance is word overlap, so "SDE II" and "Backend Engineer" don't match.
