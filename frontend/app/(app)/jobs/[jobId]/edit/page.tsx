"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useParams, useRouter } from "next/navigation";
import { Suspense } from "react";

import { PageHeader } from "@/components/common/page-header";
import { JobForm } from "@/components/jobs/job-form";
import { ErrorState, FullPageMessage } from "@/components/layout/states";
import { CardsSkeleton } from "@/components/ui/skeleton";
import { errorMessage } from "@/lib/api-client";
import { getJob, updateJob } from "@/services/jobs";
import type { JobCreate } from "@/services/types";

function EditJob() {
  const { jobId } = useParams<{ jobId: string }>();
  const router = useRouter();
  const queryClient = useQueryClient();
  const job = useQuery({ queryKey: ["job", jobId], queryFn: () => getJob(jobId) });
  const save = useMutation({
    mutationFn: (body: JobCreate) => updateJob(jobId, body),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["job", jobId] });
      await queryClient.invalidateQueries({ queryKey: ["jobs"] });
      router.push(`/jobs/${jobId}`);
    },
  });

  if (job.isLoading) return <CardsSkeleton cards={1} label="Loading job" />;
  if (job.error) return <ErrorState message={errorMessage(job.error)} onRetry={() => job.refetch()} />;
  if (!job.data) return null;

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title={`Edit: ${job.data.title}`} />
      <JobForm
        initial={job.data}
        submitLabel="Save changes"
        pending={save.isPending}
        error={save.error ? errorMessage(save.error) : null}
        onSubmit={(body) => save.mutate(body)}
      />
    </div>
  );
}

export default function EditJobPage() {
  return (
    <Suspense fallback={<FullPageMessage>Loading job…</FullPageMessage>}>
      <EditJob />
    </Suspense>
  );
}
