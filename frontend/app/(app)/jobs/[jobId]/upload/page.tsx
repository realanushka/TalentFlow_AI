"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";
import { Suspense } from "react";

import { UploadDropzone } from "@/components/candidates/upload-dropzone";
import { PageHeader } from "@/components/common/page-header";
import { FullPageMessage } from "@/components/layout/states";
import { getJob } from "@/services/jobs";

function UploadForJob() {
  const { jobId } = useParams<{ jobId: string }>();
  const queryClient = useQueryClient();
  const job = useQuery({ queryKey: ["job", jobId], queryFn: () => getJob(jobId) });

  return (
    <div className="flex max-w-3xl flex-col gap-6">
      <PageHeader
        title="Upload resumes"
        description={
          job.data ? (
            <>
              Each resume becomes a candidate who has applied to{" "}
              <Link href={`/jobs/${jobId}`} className="font-medium text-foreground hover:underline">
                {job.data.title}
              </Link>
              . Text is extracted automatically.
            </>
          ) : undefined
        }
      />
      <UploadDropzone
        jobId={jobId}
        onUploaded={() => {
          void queryClient.invalidateQueries({ queryKey: ["applications", { jobId }] });
          void queryClient.invalidateQueries({ queryKey: ["job", jobId] });
        }}
      />
    </div>
  );
}

export default function UploadPage() {
  return (
    <Suspense fallback={<FullPageMessage>Loading…</FullPageMessage>}>
      <UploadForJob />
    </Suspense>
  );
}
