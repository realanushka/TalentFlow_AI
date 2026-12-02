"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useState, type DragEvent } from "react";

import { PageHeader } from "@/components/common/page-header";
import { ErrorState } from "@/components/layout/states";
import { ScoreBand } from "@/components/matching/score-band";
import { useStageMove } from "@/components/pipeline/stage-mover";
import { ListSkeleton } from "@/components/ui/skeleton";
import { usePermissions } from "@/hooks/use-permissions";
import { errorMessage } from "@/lib/api-client";
import { STAGE_LABELS, allowedNextStages } from "@/lib/constants";
import { cn } from "@/lib/utils";
import { getBoard } from "@/services/applications";
import { listJobs } from "@/services/jobs";
import type { BoardCard, PipelineStage } from "@/services/types";

function daysSince(iso: string): number {
  return Math.max(0, Math.floor((Date.now() - new Date(iso).getTime()) / 86_400_000));
}

export default function PipelinePage() {
  const { can } = usePermissions();
  const canMove = can("pipeline:write");
  const queryClient = useQueryClient();
  const [jobId, setJobId] = useState("");
  const [dragging, setDragging] = useState<BoardCard | null>(null);
  const [over, setOver] = useState<PipelineStage | null>(null);

  const jobs = useQuery({ queryKey: ["jobs", {}], queryFn: () => listJobs() });
  const board = useQuery({
    queryKey: ["board", jobId],
    queryFn: () => getBoard(jobId || undefined),
    placeholderData: (prev) => prev,
  });
  const { request, dialog, error } = useStageMove(() => {
    void queryClient.invalidateQueries({ queryKey: ["board"] });
    void queryClient.invalidateQueries({ queryKey: ["candidate"] });
  });

  function onDrop(e: DragEvent<HTMLElement>, to: PipelineStage) {
    e.preventDefault();
    setOver(null);
    if (dragging && allowedNextStages(dragging.stage).includes(to)) {
      request(dragging.application_id, dragging.stage, to);
    }
    setDragging(null);
  }

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="Pipeline"
        description={canMove ? "Drag a card to another column to move it." : "Read-only view."}
        actions={
          <>
            <label htmlFor="pipeline-job" className="sr-only">Filter by job</label>
            <select id="pipeline-job" value={jobId} onChange={(e) => setJobId(e.target.value)} className="h-8 rounded-lg border bg-background px-2 text-sm">
              <option value="">All jobs</option>
              {jobs.data?.map((j) => (
                <option key={j.id} value={j.id}>{j.title}</option>
              ))}
            </select>
          </>
        }
      />
      {error && <p role="alert" className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive">{error}</p>}

      {board.error ? (
        <ErrorState message={errorMessage(board.error)} onRetry={() => board.refetch()} />
      ) : board.isLoading ? (
        <ListSkeleton rows={4} label="Loading pipeline" />
      ) : (
        <div className="flex gap-3 overflow-x-auto pb-4">
          {board.data?.columns.map((col) => {
            const droppable = !!dragging && allowedNextStages(dragging.stage).includes(col.stage);
            return (
              <section
                key={col.stage}
                aria-label={`${STAGE_LABELS[col.stage]} column`}
                onDragOver={(e) => {
                  if (droppable) {
                    e.preventDefault();
                    setOver(col.stage);
                  }
                }}
                onDragLeave={() => setOver((s) => (s === col.stage ? null : s))}
                onDrop={(e) => onDrop(e, col.stage)}
                className={cn(
                  "flex w-60 shrink-0 flex-col gap-2 rounded-xl bg-muted/40 p-2 transition-colors",
                  over === col.stage && "bg-primary/10 ring-2 ring-primary/40",
                  dragging && !droppable && "opacity-50",
                )}
              >
                <h2 className="flex items-center justify-between px-1 py-1 text-sm font-medium">
                  {STAGE_LABELS[col.stage]}
                  <span className="rounded-full bg-background px-2 text-xs tabular-nums text-muted-foreground">{col.count}</span>
                </h2>
                {col.cards.map((card) => (
                  <article
                    key={card.application_id}
                    draggable={canMove && card.stage !== "hired"}
                    onDragStart={() => setDragging(card)}
                    onDragEnd={() => {
                      setDragging(null);
                      setOver(null);
                    }}
                    className={cn(
                      "rounded-lg border bg-background p-3 text-sm shadow-xs",
                      canMove && card.stage !== "hired" && "cursor-grab active:cursor-grabbing",
                    )}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <Link href={`/candidates/${card.candidate_id}`} className="min-w-0 truncate font-medium hover:underline">
                        {card.candidate_name}
                      </Link>
                      <ScoreBand score={card.match_score} band={card.match_band} size="sm" />
                    </div>
                    <p className="truncate text-xs text-muted-foreground">{card.job_title}</p>
                    <p className="mt-1 flex justify-between text-xs text-muted-foreground">
                      <span>{daysSince(card.stage_changed_at)}d in stage</span>
                      <Link href={`/applications/${card.application_id}`} className="hover:text-foreground hover:underline">
                        Match
                      </Link>
                    </p>
                  </article>
                ))}
                {col.cards.length === 0 && <p className="px-1 py-4 text-center text-xs text-muted-foreground">Empty</p>}
              </section>
            );
          })}
        </div>
      )}
      {dialog}
    </div>
  );
}
