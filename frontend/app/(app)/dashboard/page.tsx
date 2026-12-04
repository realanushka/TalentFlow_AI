"use client";

import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Briefcase, CheckCircle2, Circle, KanbanSquare, Upload } from "lucide-react";
import Link from "next/link";

import { ProcessingStatus } from "@/components/candidates/processing-status";
import { ErrorState } from "@/components/layout/states";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ListSkeleton, Skeleton } from "@/components/ui/skeleton";
import { usePermissions } from "@/hooks/use-permissions";
import { errorMessage } from "@/lib/api-client";
import { STAGE_LABELS } from "@/lib/constants";
import { useOrg } from "@/lib/org-context";
import { cn } from "@/lib/utils";
import { getAnalyticsOverview } from "@/services/analytics";
import { listCandidates } from "@/services/candidates";
import { listJobs } from "@/services/jobs";
import { listMembers } from "@/services/organizations";
import type { Metric } from "@/services/types";

const KEY_METRICS = ["open_jobs", "active_applicants", "hires", "interview_to_offer"];

function formatMetric(m: Metric) {
  if (m.insufficient_data || m.value === null) return "—";
  return m.unit === "percent" ? `${m.value}%` : m.unit === "days" ? `${m.value} d` : String(m.value);
}

function timeAgo(iso: string): string {
  const days = Math.floor((Date.now() - new Date(iso).getTime()) / 86_400_000);
  if (days <= 0) return "today";
  if (days === 1) return "yesterday";
  return `${days} days ago`;
}

export default function DashboardPage() {
  const { activeOrg } = useOrg();
  const { can } = usePermissions();
  const overview = useQuery({ queryKey: ["analytics"], queryFn: getAnalyticsOverview, enabled: !!activeOrg });
  const jobs = useQuery({ queryKey: ["jobs", {}], queryFn: () => listJobs(), enabled: !!activeOrg });
  const candidates = useQuery({ queryKey: ["candidates", {}], queryFn: () => listCandidates(), enabled: !!activeOrg });
  const members = useQuery({ queryKey: ["members"], queryFn: listMembers, enabled: !!activeOrg });
  if (!activeOrg) return null;

  const canWrite = can("jobs:write");
  const openJobs = (jobs.data ?? []).filter((j) => j.status === "open");
  const metrics = (overview.data?.metrics ?? []).filter((m) => KEY_METRICS.includes(m.key));
  const stages = (overview.data?.by_stage ?? []).filter((s) => s.count > 0);
  const maxStage = Math.max(1, ...stages.map((s) => s.count));
  const loaded = jobs.data && candidates.data && members.data;
  const steps = loaded
    ? [
        { done: jobs.data!.length > 0, label: "Create your first job", hint: "Paste a description and let AI suggest the skills.", href: "/jobs/new" },
        { done: openJobs.length > 0, label: "Open the job", hint: "Draft jobs don't take applicants yet. Click Open on the job page.", href: "/jobs" },
        { done: candidates.data!.length > 0, label: "Upload resumes", hint: "Drop PDFs on the job page; each one is read in seconds.", href: openJobs[0] ? `/jobs/${openJobs[0].id}/upload` : "/candidates" },
        { done: members.data!.length > 1, label: "Invite a teammate", hint: "Recruiting works better together.", href: "/settings/team" },
      ]
    : [];
  const showChecklist = canWrite && steps.length > 0 && steps.some((s) => !s.done);
  const error = overview.error ?? jobs.error ?? candidates.error;

  return (
    <div className="flex max-w-6xl flex-col gap-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <h1 className="truncate text-2xl font-semibold tracking-tight">{activeOrg.organization_name}</h1>
          <p className="text-sm text-muted-foreground">
            You&apos;re signed in as <span className="capitalize">{activeOrg.role}</span>.
          </p>
        </div>
        {canWrite && (
          <div className="flex flex-wrap gap-2">
            <Link href="/jobs/new" className={buttonVariants({ size: "sm" })}>
              <Briefcase aria-hidden data-icon="inline-start" /> New job
            </Link>
            <Link href="/candidates" className={buttonVariants({ size: "sm", variant: "outline" })}>
              <Upload aria-hidden data-icon="inline-start" /> Upload resumes
            </Link>
            <Link href="/pipeline" className={buttonVariants({ size: "sm", variant: "outline" })}>
              <KanbanSquare aria-hidden data-icon="inline-start" /> Pipeline
            </Link>
          </div>
        )}
      </div>

      {error && <ErrorState message={errorMessage(error)} onRetry={() => void Promise.all([overview.refetch(), jobs.refetch(), candidates.refetch()])} />}

      {showChecklist && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Getting started</CardTitle>
            <p className="text-sm text-muted-foreground">
              {steps.filter((s) => s.done).length} of {steps.length} done
            </p>
          </CardHeader>
          <CardContent>
            <ol className="grid gap-3 sm:grid-cols-2">
              {steps.map((step) => (
                <li key={step.label}>
                  <Link href={step.href} className={cn("flex gap-3 rounded-lg border p-3 hover:bg-muted/40", step.done && "opacity-60")}>
                    {step.done ? (
                      <CheckCircle2 aria-hidden className="mt-0.5 size-5 shrink-0 text-emerald-600" />
                    ) : (
                      <Circle aria-hidden className="mt-0.5 size-5 shrink-0 text-muted-foreground" />
                    )}
                    <span>
                      <span className={cn("block text-sm font-medium", step.done && "line-through")}>{step.label}</span>
                      <span className="block text-xs text-muted-foreground">{step.done ? "Done" : step.hint}</span>
                    </span>
                  </Link>
                </li>
              ))}
            </ol>
          </CardContent>
        </Card>
      )}

      <section aria-labelledby="key-numbers">
        <h2 id="key-numbers" className="sr-only">Key numbers</h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {overview.isLoading
            ? Array.from({ length: 4 }, (_, i) => (
                <Card key={i}>
                  <CardContent className="flex flex-col gap-2 pt-4">
                    <Skeleton className="h-3.5 w-24" />
                    <Skeleton className="h-7 w-12" />
                  </CardContent>
                </Card>
              ))
            : metrics.map((m) => (
                <Card key={m.key}>
                  <CardContent className="flex flex-col gap-1 pt-4" title={m.definition}>
                    <span className="text-sm text-muted-foreground">{m.label}</span>
                    <span className="text-2xl font-semibold tabular-nums">{formatMetric(m)}</span>
                    {m.insufficient_data && <span className="text-xs text-muted-foreground">Not enough data yet</span>}
                  </CardContent>
                </Card>
              ))}
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-1">
          <CardHeader>
            <CardTitle className="flex items-center justify-between text-base">
              Pipeline
              <Link href="/pipeline" className="text-xs font-normal text-primary hover:underline">
                Open board
              </Link>
            </CardTitle>
          </CardHeader>
          <CardContent>
            {overview.isLoading ? (
              <ListSkeleton rows={3} label="Loading pipeline" />
            ) : stages.length === 0 ? (
              <p className="text-sm text-muted-foreground">No applications yet.</p>
            ) : (
              <table className="w-full text-sm">
                <caption className="sr-only">Applications in each stage</caption>
                <tbody>
                  {stages.map((s) => (
                    <tr key={s.stage}>
                      <th scope="row" className="w-24 py-1 pr-2 text-left font-normal text-muted-foreground">
                        {STAGE_LABELS[s.stage]}
                      </th>
                      <td className="py-1">
                        <div className="flex items-center gap-2">
                          <div className="h-2 rounded-full bg-primary" style={{ width: `${(s.count / maxStage) * 100}%`, minWidth: 4 }} />
                          <span className="tabular-nums">{s.count}</span>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </CardContent>
        </Card>

        <Card className="lg:col-span-1">
          <CardHeader>
            <CardTitle className="flex items-center justify-between text-base">
              Open jobs
              <Link href="/jobs" className="text-xs font-normal text-primary hover:underline">
                All jobs
              </Link>
            </CardTitle>
          </CardHeader>
          <CardContent>
            {jobs.isLoading ? (
              <ListSkeleton rows={3} label="Loading jobs" />
            ) : openJobs.length === 0 ? (
              <p className="text-sm text-muted-foreground">
                No open jobs.{" "}
                {canWrite && (
                  <Link href="/jobs/new" className="text-primary hover:underline">
                    Create one
                  </Link>
                )}
              </p>
            ) : (
              <ul className="flex flex-col divide-y">
                {openJobs.slice(0, 5).map((j) => (
                  <li key={j.id}>
                    <Link href={`/jobs/${j.id}`} className="flex items-center justify-between gap-3 py-2 text-sm hover:underline">
                      <span className="min-w-0 truncate">{j.title}</span>
                      <span className="shrink-0 text-xs text-muted-foreground tabular-nums">
                        {j.applicant_count} applicant{j.applicant_count === 1 ? "" : "s"}
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>

        <Card className="lg:col-span-1">
          <CardHeader>
            <CardTitle className="flex items-center justify-between text-base">
              Recent candidates
              <Link href="/candidates" className="text-xs font-normal text-primary hover:underline">
                All candidates
              </Link>
            </CardTitle>
          </CardHeader>
          <CardContent>
            {candidates.isLoading ? (
              <ListSkeleton rows={3} label="Loading candidates" />
            ) : (candidates.data ?? []).length === 0 ? (
              <p className="text-sm text-muted-foreground">No candidates yet.</p>
            ) : (
              <ul className="flex flex-col divide-y">
                {(candidates.data ?? []).slice(0, 5).map((c) => (
                  <li key={c.id}>
                    <Link href={`/candidates/${c.id}`} className="flex items-center justify-between gap-3 py-2 text-sm">
                      <span className="min-w-0">
                        <span className="block truncate hover:underline">{c.display_name}</span>
                        <span className="block text-xs text-muted-foreground">Added {timeAgo(c.created_at)}</span>
                      </span>
                      {c.latest_document && c.latest_document.status !== "parsed" && (
                        <ProcessingStatus status={c.latest_document.status} errorCode={c.latest_document.error_code} />
                      )}
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>

      <Link href="/analytics" className="inline-flex w-fit items-center gap-1 text-sm text-primary hover:underline">
        See all analytics <ArrowRight aria-hidden className="size-4" />
      </Link>
    </div>
  );
}
