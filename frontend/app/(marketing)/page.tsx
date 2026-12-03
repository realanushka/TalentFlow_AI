import { CheckCircle2, FileSearch, KanbanSquare, Lock, MessageSquareText, ScanSearch, Scale, ShieldCheck } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";

import { buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export const metadata: Metadata = {
  title: "TalentFlow AI: recruiting with evidence-backed AI assistance",
  description:
    "An applicant tracking system where AI reads resumes, explains every match with evidence, and leaves every decision to recruiters.",
};

const FEATURES = [
  {
    icon: ScanSearch,
    title: "Resumes read for you, with receipts",
    text: "Upload PDFs and get a structured profile. Every value comes with the exact quote from the resume, and anything the AI can't back up is flagged instead of trusted.",
  },
  {
    icon: Scale,
    title: "Matches you can check",
    text: "Each candidate gets a score band with its parts: required and preferred skills, experience, similarity and title. Every matched skill shows its evidence, and every gap and unknown is listed.",
  },
  {
    icon: FileSearch,
    title: "Job criteria in seconds",
    text: "Paste a job description and get suggested required and preferred skills. You choose what to keep. Nothing is applied without you.",
  },
  {
    icon: MessageSquareText,
    title: "Structured interview kits",
    text: "Job-related questions grouped by competency, with follow-ups. Edit and approve them so every candidate gets a fair, consistent interview.",
  },
  {
    icon: KanbanSquare,
    title: "A pipeline your team shares",
    text: "Drag candidates through stages, leave notes, and see who moved whom and when. Teammates get notified, and nobody overwrites anyone else's change.",
  },
  {
    icon: ShieldCheck,
    title: "Built for more than one team",
    text: "Each organization's data is isolated at the database level and covered by an automated attack test suite. Roles control who can do what.",
  },
];

const STEPS = [
  { title: "Create a job", text: "Write or paste the description; accept the skill suggestions you agree with." },
  { title: "Upload resumes", text: "Drop in PDFs. Each one is read, checked and turned into a profile in seconds." },
  { title: "Review the evidence", text: "Open a match to see why it scored as it did: quotes, gaps and uncertainties." },
  { title: "Decide and move on", text: "Move candidates through your pipeline, prepare interviews, and keep notes in one place." },
];

const PRINCIPLES = [
  "AI assists; recruiters decide. Nothing is rejected automatically.",
  "Age, gender, ethnicity, religion, nationality, marital status and disability are never extracted or used.",
  "Missing information is shown as unknown, never invented.",
  "Recruiter corrections always win over the AI and are never overwritten.",
];

const SECURITY = [
  "Resumes live in a private bucket. Viewing one uses a link that expires within 5 minutes.",
  "Row-level security in the database keeps every organization's records separate.",
  "Sensitive actions (role changes, deletions, resume access, stage moves) are written to an audit log.",
  "Logs and error reports are scrubbed of emails, phone numbers and resume text.",
  "Candidates can be deleted permanently, files included, and organizations can set automatic deletion after a retention period.",
];

const FAQ = [
  {
    q: "Does the AI decide who gets hired?",
    a: "No. It reads resumes, suggests criteria and explains how well a profile matches a job. Scores are an assistance signal with a visible disclaimer; people make every decision.",
  },
  {
    q: "How accurate is the resume reading?",
    a: "On our synthetic evaluation set of 20 resumes, extracted skills had 98% precision and 96% recall, and names, emails and titles were all correct. It's a small, synthetic set, so check the evidence. That's why every value shows its source quote.",
  },
  {
    q: "What file types are supported?",
    a: "Text-based PDFs up to 10 MB. Scanned PDFs (images without text) can't be read yet; they're flagged clearly instead of failing silently.",
  },
  {
    q: "Is it free?",
    a: "Yes, during the beta. It runs on free tiers, so the first request after a quiet period can take a little longer while the server wakes up.",
  },
  {
    q: "Can I use real candidate data in the beta?",
    a: "The beta uses an AI provider's free tier, which may use submitted text to improve its products. Please use test or synthetic resumes until we announce a paid AI tier.",
  },
];

export default function LandingPage() {
  return (
    <div className="flex flex-1 flex-col">
      <header className="border-b">
        <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-6">
          <span className="font-semibold tracking-tight">TalentFlow AI</span>
          <nav aria-label="Account" className="flex items-center gap-2">
            <Link href="/login" className={buttonVariants({ variant: "ghost", size: "sm" })}>
              Sign in
            </Link>
            <Link href="/signup" className={buttonVariants({ size: "sm" })}>
              Join the beta
            </Link>
          </nav>
        </div>
      </header>

      <main id="main">
        {/* Hero */}
        <section className="mx-auto flex max-w-4xl flex-col items-center gap-6 px-6 py-20 text-center sm:py-28">
          <span className="rounded-full border px-3 py-1 text-xs text-muted-foreground">Free beta</span>
          <h1 className="text-4xl font-semibold tracking-tight text-balance sm:text-5xl">
            Recruit smarter. Hire better. <span className="text-muted-foreground">With AI that shows its work.</span>
          </h1>
          <p className="max-w-2xl text-lg text-pretty text-muted-foreground">
            TalentFlow AI is an applicant tracking system for small recruiting teams. It reads resumes, matches them to
            your jobs and explains every score with evidence, so your team decides faster without handing the decision
            to a black box.
          </p>
          <div className="flex flex-wrap justify-center gap-3">
            <Link href="/signup" className={buttonVariants({ size: "lg" })}>
              Create a free account
            </Link>
            <a href="#how-it-works" className={buttonVariants({ variant: "outline", size: "lg" })}>
              See how it works
            </a>
          </div>
        </section>

        {/* Problem */}
        <section aria-labelledby="problem" className="border-y bg-muted/30">
          <div className="mx-auto grid max-w-6xl gap-8 px-6 py-16 md:grid-cols-2">
            <div>
              <h2 id="problem" className="text-2xl font-semibold tracking-tight">
                Screening shouldn&apos;t be guesswork
              </h2>
            </div>
            <div className="flex flex-col gap-4 text-muted-foreground">
              <p>
                Small teams spend hours copying details out of resumes into spreadsheets, and keyword filters either
                miss good people or let everyone through.
              </p>
              <p>
                AI tools promise to help, but most hand you a number with no reasons. TalentFlow AI does the reading
                and the bookkeeping, and shows exactly where each conclusion came from, so you can check it in seconds.
              </p>
            </div>
          </div>
        </section>

        {/* Features */}
        <section aria-labelledby="features" className="mx-auto max-w-6xl px-6 py-16">
          <h2 id="features" className="mb-10 text-2xl font-semibold tracking-tight">
            What it does
          </h2>
          <ul className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map(({ icon: Icon, title, text }) => (
              <li key={title} className="flex flex-col gap-2 rounded-xl border p-5">
                <Icon aria-hidden className="size-5 text-primary" />
                <h3 className="font-medium">{title}</h3>
                <p className="text-sm text-muted-foreground">{text}</p>
              </li>
            ))}
          </ul>
        </section>

        {/* How it works */}
        <section id="how-it-works" aria-labelledby="how" className="border-y bg-muted/30 scroll-mt-4">
          <div className="mx-auto max-w-6xl px-6 py-16">
            <h2 id="how" className="mb-10 text-2xl font-semibold tracking-tight">
              How it works
            </h2>
            <ol className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
              {STEPS.map((step, i) => (
                <li key={step.title} className="flex flex-col gap-2">
                  <span className="flex size-8 items-center justify-center rounded-full bg-primary text-sm font-medium text-primary-foreground">
                    {i + 1}
                  </span>
                  <h3 className="font-medium">{step.title}</h3>
                  <p className="text-sm text-muted-foreground">{step.text}</p>
                </li>
              ))}
            </ol>
          </div>
        </section>

        {/* Responsible AI + security */}
        <section aria-labelledby="trust" className="mx-auto grid max-w-6xl gap-10 px-6 py-16 md:grid-cols-2">
          <div>
            <h2 id="trust" className="mb-6 text-2xl font-semibold tracking-tight">
              Responsible by design
            </h2>
            <ul className="flex flex-col gap-3">
              {PRINCIPLES.map((p) => (
                <li key={p} className="flex gap-2 text-sm">
                  <CheckCircle2 aria-hidden className="mt-0.5 size-4 shrink-0 text-primary" />
                  {p}
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h2 className="mb-6 flex items-center gap-2 text-2xl font-semibold tracking-tight">
              <Lock aria-hidden className="size-5" /> Privacy and security
            </h2>
            <ul className="flex flex-col gap-3">
              {SECURITY.map((p) => (
                <li key={p} className="flex gap-2 text-sm">
                  <CheckCircle2 aria-hidden className="mt-0.5 size-4 shrink-0 text-primary" />
                  {p}
                </li>
              ))}
            </ul>
          </div>
        </section>

        {/* Beta */}
        <section aria-labelledby="beta" className="border-y bg-muted/30">
          <div className="mx-auto flex max-w-4xl flex-col items-center gap-4 px-6 py-16 text-center">
            <h2 id="beta" className="text-2xl font-semibold tracking-tight">
              Join the free beta
            </h2>
            <p className="max-w-2xl text-muted-foreground">
              We&apos;re looking for independent recruiters, small agencies and startup hiring teams to use TalentFlow AI
              and tell us what works and what doesn&apos;t. Create an account, set up your organization and invite your
              team.
            </p>
            <Link href="/signup" className={buttonVariants({ size: "lg" })}>
              Create a free account
            </Link>
          </div>
        </section>

        {/* FAQ */}
        <section aria-labelledby="faq" className="mx-auto max-w-3xl px-6 py-16">
          <h2 id="faq" className="mb-6 text-2xl font-semibold tracking-tight">
            Questions
          </h2>
          <div className="flex flex-col divide-y rounded-xl border">
            {FAQ.map(({ q, a }) => (
              <details key={q} className="group px-5 py-4">
                <summary className="cursor-pointer list-none font-medium marker:hidden">
                  <span className="flex items-center justify-between gap-4">
                    {q}
                    <span aria-hidden className="text-muted-foreground transition-transform group-open:rotate-45">
                      +
                    </span>
                  </span>
                </summary>
                <p className="mt-2 text-sm text-muted-foreground">{a}</p>
              </details>
            ))}
          </div>
        </section>
      </main>

      <footer className="border-t">
        <div
          className={cn(
            "mx-auto flex max-w-6xl flex-col gap-2 px-6 py-8 text-sm text-muted-foreground",
            "sm:flex-row sm:items-center sm:justify-between",
          )}
        >
          <span>TalentFlow AI · beta</span>
          <span className="flex gap-4">
            <Link href="/terms" className="hover:text-foreground hover:underline">Beta terms</Link>
            <Link href="/privacy" className="hover:text-foreground hover:underline">Privacy</Link>
            <span>AI assists; people decide.</span>
          </span>
        </div>
      </footer>
    </div>
  );
}
