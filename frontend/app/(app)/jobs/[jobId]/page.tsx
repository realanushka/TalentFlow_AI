"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";
import { Suspense, useState } from "react";

import { FormMessage } from "@/components/auth/auth-card";
import { EmptyState } from "@/components/common/empty-state";
import { PageHeader } from "@/components/common/page-header";
import { JobStatusBadge } from "@/components/jobs/job-status-badge";
import { ErrorState, FullPageMessage } from "@/components/layout/states";
import { Button, buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { CardsSkeleton, ListSkeleton } from "@/components/ui/skeleton";
import { usePermissions } from "@/hooks/use-permissions";
import { errorMessage } from "@/lib/api-client";
import { EMPLOYMENT_TYPE_LABELS, JOB_STATUS_LABELS, JOB_STATUS_NEXT, STAGE_LABELS } from "@/lib/constants";
import { listApplications } from "@/services/applications";
import { archiveJob, changeJobStatus, getJob, restoreJob } from "@/services/jobs";
import type { JobStatus } from "@/services/types";

function JobDetail() {
  const { jobId } = useParams<{ jobId: string }>();
  const { can } = usePermissions();
  const queryClient = useQueryClient();
  const [actionError, setActionError] = useState<string | null>(null);

  const job = useQuery({ queryKey: ["job", jobId], queryFn: () => getJob(jobId) });
  const applicants = useQuery({
    queryKey: ["applications", { jobId }],
    queryFn: () => listApplications({ jobId }),
  });

  const refresh = () => {
    setActionError(null);
    return queryClient.invalidateQueries({ queryKey: ["job", jobId] }).then(() =>
      queryClient.invalidateQueries({ queryKey: ["jobs"] }),
    );
  };
  const onError = (e: unknown) => setActionError(errorMessage(e));
  const setStatus = useMutation({ mutationFn: (s: JobStatus) => changeJobStatus(jobId, s), onSuccess: refresh, onError });
  const archive = useMutation({ mutationFn: () => archiveJob(jobId), onSuccess: refresh, onError });
  const restore = useMutation({ mutationFn: () => restoreJob(jobId), onSuccess: refresh, onError });

  if (job.isLoading) return <CardsSkeleton cards={2} label="Loading job" />;
  if (job.error) return <ErrorState message={errorMessage(job.error)} onRetry={() => job.refetch()} />;
  if (!job.data) return null;
  const j = job.data;
  const archived = !!j.archived_at;
  const canWrite = can("jobs:write");

  return (
    <div className="flex max-w-5xl flex-col gap-6">
      <PageHeader
        title={j.title}
        description={
          <span className="flex flex-wrap items-center gap-2">
            <JobStatusBadge status={j.status} archived={archived} />
            {[j.department, j.location, j.employment_type && EMPLOYMENT_TYPE_LABELS[j.employment_type]]
              .filter(Boolean)
              .join(" · ")}
          </span>
        }
        actions={
          canWrite && (
            <>
              {!archived && can("candidates:write") && (
                <Link href={`/jobs/${j.id}/upload`} className={buttonVariants()}>Upload resumes</Link>
              )}
              {!archived && (
                <Link href={`/jobs/${j.id}/edit`} className={buttonVariants({ variant: "outline" })}>Edit</Link>
              )}
            </>
          )
        }
      />

      {actionError && <FormMessage kind="error">{actionError}</FormMessage>}

      {canWrite && (
        <div className="flex flex-wrap items-center gap-2 text-sm">
          {archived ? (
            <Button variant="outline" size="sm" onClick={() => restore.mutate()}>Restore job</Button>
          ) : (
            <>
              <span className="text-muted-foreground">Move to:</span>
              {JOB_STATUS_NEXT[j.status].map((s) => (
                <Button key={s} variant="outline" size="sm" disabled={setStatus.isPending} onClick={() => setStatus.mutate(s)}>
                  {JOB_STATUS_LABELS[s]}
                </Button>
              ))}
              <Button variant="ghost" size="sm" onClick={() => archive.mutate()}>Archive</Button>
            </>
          )}
        </div>
      )}

      <div className="grid gap-6 md:grid-cols-3">
        <Card className="md:col-span-2">
          <CardHeader><CardTitle className="text-base">Description</CardTitle></CardHeader>
          <CardContent>
            {j.description ? (
              <p className="whitespace-pre-wrap text-sm leading-relaxed">{j.description}</p>
            ) : (
              <p className="text-sm text-muted-foreground">No description yet.</p>
            )}
          </CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle className="text-base">Requirements</CardTitle></CardHeader>
          <CardContent className="flex flex-col gap-4 text-sm">
            <div>
              <p className="mb-1 text-xs uppercase tracking-wide text-muted-foreground">Experience</p>
              <p>
                {j.experience_min == null && j.experience_max == null
                  ? "Not specified"
                  : `${j.experience_min ?? 0}–${j.experience_max ?? "any"} years`}
              </p>
            </div>
            <SkillList label="Required skills" skills={j.required_skills} />
            <SkillList label="Preferred skills" skills={j.preferred_skills} />
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader><CardTitle className="text-base">Applicants ({j.applicant_count})</CardTitle></CardHeader>
        <CardContent>
          {applicants.isLoading ? (
            <ListSkeleton rows={3} label="Loading applicants" />
          ) : !applicants.data?.length ? (
            <EmptyState title="No applicants yet" description={archived ? undefined : "Upload resumes to add candidates to this job."} />
          ) : (
            <ul className="divide-y">
              {applicants.data.map((a) => (
                <li key={a.id} className="flex items-center justify-between gap-3 py-3">
                  <Link href={`/candidates/${a.candidate_id}`} className="font-medium hover:underline">{a.candidate_name}</Link>
                  <span className="rounded-full bg-muted px-2 py-0.5 text-xs">{STAGE_LABELS[a.stage]}</span>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function SkillList({ label, skills }: { label: string; skills: string[] }) {
  return (
    <div>
      <p className="mb-1 text-xs uppercase tracking-wide text-muted-foreground">{label}</p>
      {skills.length ? (
        <ul className="flex flex-wrap gap-1.5">
          {skills.map((s) => (
            <li key={s} className="rounded-full bg-muted px-2.5 py-0.5">{s}</li>
          ))}
        </ul>
      ) : (
        <p className="text-muted-foreground">None</p>
      )}
    </div>
  );
}

export default function JobDetailPage() {
  return (
    <Suspense fallback={<FullPageMessage>Loading job…</FullPageMessage>}>
      <JobDetail />
    </Suspense>
  );
}
