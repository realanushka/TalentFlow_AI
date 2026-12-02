"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useState } from "react";

import { ProcessingStatus } from "@/components/candidates/processing-status";
import { UploadDropzone } from "@/components/candidates/upload-dropzone";
import { EmptyState } from "@/components/common/empty-state";
import { Modal } from "@/components/common/modal";
import { PageHeader } from "@/components/common/page-header";
import { ErrorState } from "@/components/layout/states";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ListSkeleton } from "@/components/ui/skeleton";
import { usePermissions } from "@/hooks/use-permissions";
import { errorMessage } from "@/lib/api-client";
import { BOARD_STAGES, STAGE_LABELS } from "@/lib/constants";
import { listCandidates } from "@/services/candidates";
import type { PipelineStage } from "@/services/types";

export default function CandidatesPage() {
  const { can } = usePermissions();
  const [q, setQ] = useState("");
  const [stage, setStage] = useState<PipelineStage | "">("");
  const [uploadOpen, setUploadOpen] = useState(false);
  const candidates = useQuery({
    queryKey: ["candidates", { q, stage }],
    queryFn: () => listCandidates({ q: q.trim(), stage }),
    placeholderData: (prev) => prev,
  });

  return (
    <div className="flex max-w-6xl flex-col gap-6">
      <PageHeader
        title="Candidates"
        description="Everyone in your talent pool."
        actions={can("candidates:write") && <Button onClick={() => setUploadOpen(true)}>Upload resumes</Button>}
      />

      <div className="flex flex-wrap items-center gap-3">
        <label htmlFor="cand-search" className="sr-only">Search candidates</label>
        <Input id="cand-search" placeholder="Name, email, skill or file name…" value={q} onChange={(e) => setQ(e.target.value)} className="max-w-xs" />
        <label htmlFor="cand-stage" className="sr-only">Stage</label>
        <select id="cand-stage" value={stage} onChange={(e) => setStage(e.target.value as PipelineStage | "")} className="h-8 rounded-lg border bg-background px-2 text-sm">
          <option value="">Any stage</option>
          {BOARD_STAGES.map((s) => (
            <option key={s} value={s}>{STAGE_LABELS[s]}</option>
          ))}
        </select>
      </div>

      {candidates.error ? (
        <ErrorState message={errorMessage(candidates.error)} onRetry={() => candidates.refetch()} />
      ) : candidates.isLoading ? (
        <ListSkeleton rows={6} label="Loading candidates" />
      ) : !candidates.data?.length ? (
        <EmptyState
          title={q || stage ? "No candidates match" : "No candidates yet"}
          description={q || stage ? "Try a different search." : "Upload resumes from a job page, or here without a job."}
        />
      ) : (
        <div className="overflow-x-auto rounded-lg border">
          <table className="w-full text-sm">
            <thead className="bg-muted/50 text-left text-xs uppercase tracking-wide text-muted-foreground">
              <tr>
                <th className="px-4 py-2 font-medium">Candidate</th>
                <th className="px-4 py-2 font-medium">Applications</th>
                <th className="px-4 py-2 font-medium">Added</th>
                <th className="px-4 py-2 text-right font-medium">Resume</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {candidates.data.map((c) => (
                <tr key={c.id} className="hover:bg-muted/30">
                  <td className="px-4 py-3">
                    <Link href={`/candidates/${c.id}`} className="font-medium hover:underline">{c.display_name}</Link>
                    {c.email && <p className="text-xs text-muted-foreground">{c.email}</p>}
                  </td>
                  <td className="px-4 py-3 tabular-nums">{c.application_count}</td>
                  <td className="px-4 py-3 text-muted-foreground">{new Date(c.created_at).toLocaleDateString()}</td>
                  <td className="px-4 py-3 text-right">
                    {c.latest_document ? (
                      <ProcessingStatus status={c.latest_document.status} errorCode={c.latest_document.error_code} />
                    ) : (
                      <span className="text-xs text-muted-foreground">—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <Modal open={uploadOpen} onClose={() => setUploadOpen(false)} title="Upload resumes">
        <p className="text-sm text-muted-foreground">These candidates won&apos;t be linked to a job. You can add them to one later.</p>
        <UploadDropzone onUploaded={() => void candidates.refetch()} />
        <div className="flex justify-end">
          <Button variant="outline" onClick={() => setUploadOpen(false)}>Done</Button>
        </div>
      </Modal>
    </div>
  );
}
