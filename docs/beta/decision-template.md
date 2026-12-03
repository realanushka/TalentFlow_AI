# Step 57: Beta decision: what we build next

> Copy this file to `docs/beta/decision-<date>.md` at the end of the beta and fill it in.
> Every claim needs a number or a quote; "we think" is not evidence.

## 1. What we tested

- Dates: <start> to <end> · Testers: <n> people in <n> organizations (<types: agency / startup / …>)
- AI: <model>, prompt `resume_parse/v<n>`, scoring `<version>` · Free or paid tier: <…>
- Report: `docs/beta/reports/beta-report-<date>.md`

## 2. The numbers

| Measure | Result | Target | Verdict |
|---|---|---|---|
| People who created a job → moved a candidate's stage | <x of y (z%)> | ≥ 60% | <met / missed> |
| Biggest funnel drop-off | <step>: <x → y> | | |
| People who came back on 2+ days | <x of y> | ≥ 50% | |
| Resume parse failure rate | <z%> (top reason: <code>) | ≤ 5% | |
| Time to parsed profile, p95 | <s> | ≤ 60 s | |
| AI cost per parsed resume (paid-tier prices) | <$> | ≤ $0.01 | |
| Average usefulness rating (1–5) | <x> (n = <n>) | ≥ 3.5 | |
| P0 bugs found / fixed | <n / n> | all fixed | |

## 3. What testers told us

Top 3 themes, each with how many testers raised it and one anonymized quote:

1. <theme>: <n of N testers>. "<quote>"
2. …
3. …

## 4. Options considered

| Option | Evidence for | Evidence against | Effort |
|---|---|---|---|
| DOCX + scanned-PDF (OCR) support | <n testers, parse failures with `no_text_layer`> | | |
| Email integration (send updates, receive applications) | | | |
| Bulk upload (zip / many files) | | | |
| Better matching (title synonyms, experience relevance) | <band disagreements> | | |
| Billing / paid plan | <would anyone pay? quotes> | | |
| <new idea from feedback> | | | |

## 5. Decision

**We will build next:** <1–3 items, in order>

**Because:** <the evidence above>

**We will not build yet:** <items> because <reason>.

**Success looks like (next cycle):** <measurable target, e.g. "parse failure rate under 2%">

## 6. Follow-ups

- [ ] Tell testers what we decided and thank them
- [ ] Close or re-label beta issues in GitHub
- [ ] Update the README roadmap
