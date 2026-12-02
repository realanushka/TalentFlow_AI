"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";
import { Suspense } from "react";

import { PageHeader } from "@/components/common/page-header";
import { InterviewKit } from "@/components/interviews/interview-kit";
import { ErrorState, FullPageMessage } from "@/components/layout/states";
import { MatchView } from "@/components/matching/match-view";
import { NoteList } from "@/components/notes/note-list";
import { StageHistory } from "@/components/pipeline/stage-history";
import { StageSelect } from "@/components/pipeline/stage-mover";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { CardsSkeleton } from "@/components/ui/skeleton";
import { usePermissions } from "@/hooks/use-permissions";
import { errorMessage } from "@/lib/api-client";
import { getApplication } from "@/services/matching";

function ApplicationWorkspace() {
  const { applicationId } = useParams<{ applicationId: string }>();
  const { can } = usePermissions();
  const queryClient = useQueryClient();
  const application = useQuery({ queryKey: ["application", applicationId], queryFn: () => getApplication(applicationId) });
  const refresh = () => {
    void queryClient.invalidateQueries({ queryKey: ["application", applicationId] });
    void queryClient.invalidateQueries({ queryKey: ["history"] });
    void queryClient.invalidateQueries({ queryKey: ["board"] });
  };

  if (application.isLoading) return <CardsSkeleton cards={3} label="Loading application" />;
  if (application.error) return <ErrorState message={errorMessage(application.error)} onRetry={() => application.refetch()} />;
  if (!application.data) return null;
  const a = application.data;

  return (
    <div className="flex max-w-6xl flex-col gap-6">
      <PageHeader
        title={
          <Link href={`/candidates/${a.candidate_id}`} className="hover:underline">
            {a.candidate_name}
          </Link>
        }
        description={
          <>
            Applied to{" "}
            <Link href={`/jobs/${a.job_id}`} className="font-medium text-foreground hover:underline">
              {a.job_title}
            </Link>
          </>
        }
        actions={<StageSelect applicationId={a.id} stage={a.stage} onMoved={refresh} disabled={!can("pipeline:write")} />}
      />
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="flex flex-col gap-6 lg:col-span-2">
          <MatchView applicationId={a.id} canRefresh={can("candidates:write")} />
          <InterviewKit applicationId={a.id} canEdit={can("candidates:write")} />
        </div>
        <div className="flex flex-col gap-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Stage history</CardTitle>
            </CardHeader>
            <CardContent>
              <StageHistory applicationId={a.id} />
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Notes</CardTitle>
            </CardHeader>
            <CardContent>
              <NoteList applicationId={a.id} />
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

export default function ApplicationPage() {
  return (
    <Suspense fallback={<FullPageMessage>Loading application…</FullPageMessage>}>
      <ApplicationWorkspace />
    </Suspense>
  );
}
