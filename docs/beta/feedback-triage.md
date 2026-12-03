# Step 56: Collecting and triaging feedback

## Sources

1. **In-app Feedback button**: category (broken / confusing / idea / other), message, optional
   1–5 rating, and the page (ids removed). Read with:
   ```powershell
   python scripts\beta_report.py --days 7 --feedback   # writes beta_private\feedback-<date>.md (git-ignored)
   ```
2. **Calls**: notes from walkthroughs and check-ins (`onboarding.md`).
3. **The numbers**: `beta_report.py` (where people stop in the funnel, failures, slowness).

## Turning feedback into GitHub Issues (weekly, ~30 minutes)

1. Read every new feedback item and call note.
2. Group duplicates: one issue per *problem*, with "How many testers mentioned it?" filled in.
3. Open it with the matching template (**Bug**, **UX issue** or **Feature request**; they're in
   `.github/ISSUE_TEMPLATE/`). Labels are added automatically (`bug`/`ux`/`feature` + `beta`).
4. **Anonymize:** no tester names, no organization names (use "Org 2" from the saved report), and
   never candidate details or resume text.
5. Add a priority label:

| Priority | Meaning | Examples | When |
|---|---|---|---|
| `P0` | Blocks the core workflow or risks data | Upload fails, can't sign in, data visible across orgs, wrong candidate deleted | Fix now, tell affected testers |
| `P1` | Wrong or misleading result, or most testers struggle | AI extracts a wrong skill often, match band clearly off, a step nobody finds | This week |
| `P2` | Friction with a workaround | Extra clicks, unclear wording | When convenient |
| `P3` | Nice to have / new idea | DOCX upload, email integration | Collect evidence for Step 57 |

6. Reply to the tester when their issue is fixed. It's the best way to get more feedback.

## What counts as a signal

- **Behavior beats opinion.** "I stopped after the upload" (funnel) outweighs "it'd be cool if…".
- **Count people, not mentions.** One tester asking five times is still one tester.
- **Wrong AI output is always at least P1**: note the page, what was wrong and the prompt/model
  version shown on the profile or match (never paste the resume).
