# Step 54: Onboarding testers

## Before the call (you)

- [ ] Production is up: the site loads, `/health` is OK, and you signed in yourself today (it may need a minute to wake up, so open it 5 minutes before the call).
- [ ] You have the demo video link and the sample resumes (`scripts/labeled_data/pdfs/`, all fictional people) ready to send.
- [ ] `NEXT_PUBLIC_OPERATOR_NAME` / `NEXT_PUBLIC_CONTACT_EMAIL` are set, so `/terms` and `/privacy` show your details.

## The 15-minute walkthrough call

| Minutes | What | Say / do |
|---|---|---|
| 0–2 | Context | "It's a beta: things may break, and that's useful. Please be blunt. AI assists, you decide. Use test resumes for now." |
| 2–5 | Sign up | They sign up on the live site (consent line links to the terms and privacy notice), confirm the email, create their organization. |
| 5–8 | First job | Jobs → New job → paste a real job description → **Suggest from description** → keep the skills they agree with → Create → **Open**. |
| 8–11 | First resumes | Upload resumes → 2–3 sample PDFs → wait for *Ready* → open a candidate: point at the **Evidence** quotes and the **Correct** button. |
| 11–13 | Match + pipeline | Open **AI match and interview kit**: score band, what's missing, uncertain items. Move the candidate to Screening. Show the **Pipeline** board. |
| 13–15 | Close | Show the **Feedback** button (top right). Agree on a check-in call in ~1 week. Ask them to invite one teammate (Team → invite). |

Watch silently whenever they hesitate: that's the most valuable data. Note what they look for
and don't find.

## Check-in call (after ~1 week, 15–20 minutes)

Ask open questions, and ask about what they *did*, not what they think they'd do:

1. "Walk me through the last time you used it. What were you trying to do?"
2. "What did you do with the match explanation? Did it change any decision?"
3. "Was there a moment you were confused or stuck?"
4. "Did anything the AI said turn out to be wrong? What?"
5. "What did you still do outside TalentFlow (spreadsheet, email…)? Why?"
6. "If TalentFlow disappeared tomorrow, what would you miss, if anything?"
7. "What's the one thing that would make you use it every day?"

Afterwards, file what you heard as GitHub Issues within 24 hours ([`feedback-triage.md`](feedback-triage.md)),
anonymized (no names, no candidate details).

## Email to send after the first call

> Thanks for setting up TalentFlow today! A few links:
> - The app: <site>
> - Sample resumes (fictional people): <link>
> - The **Feedback** button (top right) sends a note straight to me: bugs, confusion, ideas, anything.
> - Beta terms and privacy: <site>/terms and <site>/privacy
>
> Reminder: please use test or anonymized resumes during the beta.
> I'll check in on <date>. Thanks again!
