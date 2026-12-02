"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useState } from "react";

import { EmptyState } from "@/components/common/empty-state";
import { PageHeader } from "@/components/common/page-header";
import { JobStatusBadge } from "@/components/jobs/job-status-badge";
import { ErrorState } from "@/components/layout/states";
import { buttonVariants } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ListSkeleton } from "@/components/ui/skeleton";
import { usePermissions } from "@/hooks/use-permissions";
import { errorMessage } from "@/lib/api-client";
import { EMPLOYMENT_TYPE_LABELS, JOB_STATUS_LABELS } from "@/lib/constants";
import { listJobs } from "@/services/jobs";
import type { JobStatus } from "@/services/types";

export default function JobsPage() {
  const { can } = usePermissions();
  const [q, setQ] = useState("");
  const [status, setStatus] = useState<JobStatus | "">("");
  const [includeArchived, setIncludeArchived] = useState(false);
  const jobs = useQuery({
    queryKey: ["jobs", { q, status, includeArchived }],
    queryFn: () => listJobs({ q: q.trim(), status, includeArchived }),
    placeholderData: (prev) => prev,
  });

  const newJob = can("jobs:write") && (
    <Link href="/jobs/new" className={buttonVariants()}>
      New job
    </Link>
  );

  return (
    <div className="flex max-w-6xl flex-col gap-6">
      <PageHeader title="Jobs" description="Roles you're hiring for." actions={newJob} />

      <div className="flex flex-wrap items-center gap-3">
        <label htmlFor="job-search" className="sr-only">Search jobs</label>
        <Input id="job-search" placeholder="Search title, department, location…" value={q} onChange={(e) => setQ(e.target.value)} className="max-w-xs" />
        <label htmlFor="job-status" className="sr-only">Status</label>
        <select id="job-status" value={status} onChange={(e) => setStatus(e.target.value as JobStatus | "")} className="h-8 rounded-lg border bg-background px-2 text-sm">
          <option value="">All statuses</option>
          {Object.entries(JOB_STATUS_LABELS).map(([value, label]) => (
            <option key={value} value={value}>{label}</option>
          ))}
        </select>
        <label className="flex items-center gap-2 text-sm text-muted-foreground">
          <input type="checkbox" checked={includeArchived} onChange={(e) => setIncludeArchived(e.target.checked)} />
          Show archived
        </label>
      </div>

      {jobs.error ? (
        <ErrorState message={errorMessage(jobs.error)} onRetry={() => jobs.refetch()} />
      ) : jobs.isLoading ? (
        <ListSkeleton rows={5} label="Loading jobs" />
      ) : !jobs.data?.length ? (
        <EmptyState
          title={q || status ? "No jobs match your filters" : "No jobs yet"}
          description={q || status ? "Try a different search." : "Create your first job to start adding candidates."}
          action={!q && !status ? newJob : undefined}
        />
      ) : (
        <div className="overflow-x-auto rounded-lg border">
          <table className="w-full text-sm">
            <thead className="bg-muted/50 text-left text-xs uppercase tracking-wide text-muted-foreground">
              <tr>
                <th className="px-4 py-2 font-medium">Title</th>
                <th className="px-4 py-2 font-medium">Status</th>
                <th className="px-4 py-2 font-medium">Location</th>
                <th className="px-4 py-2 font-medium">Type</th>
                <th className="px-4 py-2 text-right font-medium">Applicants</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {jobs.data.map((job) => (
                <tr key={job.id} className="hover:bg-muted/30">
                  <td className="px-4 py-3">
                    <Link href={`/jobs/${job.id}`} className="font-medium hover:underline">{job.title}</Link>
                    {job.department && <p className="text-xs text-muted-foreground">{job.department}</p>}
                  </td>
                  <td className="px-4 py-3"><JobStatusBadge status={job.status} archived={!!job.archived_at} /></td>
                  <td className="px-4 py-3 text-muted-foreground">{job.location ?? "—"}</td>
                  <td className="px-4 py-3 text-muted-foreground">{job.employment_type ? EMPLOYMENT_TYPE_LABELS[job.employment_type] : "—"}</td>
                  <td className="px-4 py-3 text-right tabular-nums">{job.applicant_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
