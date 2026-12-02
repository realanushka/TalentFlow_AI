"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";

import { PageHeader } from "@/components/common/page-header";
import { JobForm } from "@/components/jobs/job-form";
import { errorMessage } from "@/lib/api-client";
import { createJob } from "@/services/jobs";

export default function NewJobPage() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const create = useMutation({
    mutationFn: createJob,
    onSuccess: async (job) => {
      await queryClient.invalidateQueries({ queryKey: ["jobs"] });
      router.push(`/jobs/${job.id}`);
    },
  });

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title="New job" description="Saved as a draft. Open it when you're ready to add candidates." />
      <JobForm
        submitLabel="Create job"
        pending={create.isPending}
        error={create.error ? errorMessage(create.error) : null}
        onSubmit={(body) => create.mutate(body)}
      />
    </div>
  );
}
