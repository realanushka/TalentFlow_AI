"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";

import { EmptyState } from "@/components/common/empty-state";
import { PageHeader } from "@/components/common/page-header";
import { ErrorState } from "@/components/layout/states";
import { ScoreBand } from "@/components/matching/score-band";
import { Card, CardContent } from "@/components/ui/card";
import { ListSkeleton } from "@/components/ui/skeleton";
import { errorMessage } from "@/lib/api-client";
import { listApplications } from "@/services/applications";

/** Interview workspace: everyone in the Interview stage, with a link to their interview kit. */
export default function InterviewsPage() {
  const apps = useQuery({ queryKey: ["applications", { stage: "interview" }], queryFn: () => listApplications({ stage: "interview" }) });

  return (
    <div className="flex max-w-4xl flex-col gap-6">
      <PageHeader title="Interviews" description="Candidates in the Interview stage. Open one to prepare and approve questions." />
      {apps.error && <ErrorState message={errorMessage(apps.error)} onRetry={() => apps.refetch()} />}
      {apps.isLoading && <ListSkeleton rows={4} label="Loading interviews" />}
      {apps.data && apps.data.length === 0 && (
        <EmptyState title="No one is in the Interview stage" description="Move a candidate to Interview on the pipeline board to see them here." />
      )}
      {apps.data && apps.data.length > 0 && (
        <Card>
          <CardContent className="p-0">
            <ul className="divide-y">
              {apps.data.map((a) => (
                <li key={a.id}>
                  <Link href={`/applications/${a.id}`} className="flex items-center justify-between gap-4 px-4 py-3 hover:bg-muted/40">
                    <span className="min-w-0">
                      <span className="block truncate font-medium">{a.candidate_name}</span>
                      <span className="block truncate text-xs text-muted-foreground">{a.job_title}</span>
                    </span>
                    <ScoreBand score={a.match_score} band={a.match_band} size="sm" />
                  </Link>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
