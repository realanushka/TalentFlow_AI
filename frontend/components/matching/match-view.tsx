"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, HelpCircle, Info, RefreshCw, X } from "lucide-react";

import { ComponentBars } from "@/components/matching/component-bars";
import { ScoreBand } from "@/components/matching/score-band";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { CardsSkeleton } from "@/components/ui/skeleton";
import { errorMessage } from "@/lib/api-client";
import { getMatch, refreshMatch } from "@/services/matching";
import type { Match, SkillEvidence } from "@/services/types";

/** Explainable match: band + score, component bars, skills with evidence, gaps, uncertainty. */
export function MatchView({ applicationId, canRefresh }: { applicationId: string; canRefresh: boolean }) {
  const queryClient = useQueryClient();
  const key = ["match", applicationId];
  const match = useQuery({
    queryKey: key,
    queryFn: () => getMatch(applicationId),
    // Scores are computed in the background after uploads and edits.
    refetchInterval: (q) => (q.state.data?.status === "pending" ? 3000 : false),
  });
  const refresh = useMutation({
    mutationFn: () => refreshMatch(applicationId),
    onSuccess: (data) => {
      queryClient.setQueryData(key, data);
      void queryClient.invalidateQueries({ queryKey: ["board"] });
    },
  });

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center justify-between gap-2 text-base">
          AI match
          {canRefresh && match.data?.status === "ready" && (
            <Button size="sm" variant="ghost" onClick={() => refresh.mutate()} disabled={refresh.isPending}>
              <RefreshCw aria-hidden data-icon="inline-start" className={refresh.isPending ? "animate-spin" : ""} />
              Recalculate
            </Button>
          )}
        </CardTitle>
      </CardHeader>
      <CardContent>
        {match.isLoading && <CardsSkeleton cards={1} label="Loading match" />}
        {match.error && <p role="alert" className="text-sm text-destructive">{errorMessage(match.error)}</p>}
        {refresh.error && <p role="alert" className="text-sm text-destructive">{errorMessage(refresh.error)}</p>}
        {match.data?.status === "pending" && (
          <p className="text-sm text-muted-foreground">Calculating… this updates automatically once the resume has been read.</p>
        )}
        {match.data?.match && <MatchDetails match={match.data.match} />}
      </CardContent>
    </Card>
  );
}

function MatchDetails({ match }: { match: Match }) {
  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-3">
        <ScoreBand score={match.score} band={match.band} />
        <p className="text-sm">{match.summary}</p>
      </div>

      <section aria-labelledby="breakdown">
        <h3 id="breakdown" className="mb-3 text-xs uppercase tracking-wide text-muted-foreground">How the score is made up</h3>
        <ComponentBars components={match.components} />
      </section>

      <div className="grid gap-6 sm:grid-cols-2">
        <SkillList title="Required skills" matched={match.matched_required} missing={match.missing_required} />
        <SkillList title="Preferred skills" matched={match.matched_preferred} missing={match.missing_preferred} />
      </div>

      <ExperienceBlock experience={match.experience} />

      {match.uncertain.length > 0 && (
        <section aria-labelledby="uncertain" className="rounded-lg bg-amber-500/10 p-3">
          <h3 id="uncertain" className="mb-1 flex items-center gap-1.5 text-sm font-medium text-amber-900 dark:text-amber-200">
            <HelpCircle aria-hidden className="size-4" /> Uncertain or unknown
          </h3>
          <ul className="list-disc pl-5 text-sm text-amber-900 dark:text-amber-200">
            {match.uncertain.map((u) => (
              <li key={u}>{u}</li>
            ))}
          </ul>
        </section>
      )}

      <p className="flex gap-2 rounded-lg border p-3 text-xs text-muted-foreground">
        <Info aria-hidden className="mt-0.5 size-4 shrink-0" />
        <span>
          <strong className="font-medium text-foreground">Assistance signal. </strong>
          {match.disclaimer}
        </span>
      </p>
      <p className="text-[11px] text-muted-foreground">
        Scoring {match.scoring_version}
        {match.prompt_version && ` · profile from ${match.prompt_version}`}
        {match.model_version && ` · embeddings ${match.model_version}`} · {new Date(match.created_at).toLocaleString()}
      </p>
    </div>
  );
}

function SkillList({ title, matched, missing }: { title: string; matched: SkillEvidence[]; missing: string[] }) {
  if (matched.length === 0 && missing.length === 0) {
    return (
      <section>
        <h3 className="mb-2 text-xs uppercase tracking-wide text-muted-foreground">{title}</h3>
        <p className="text-sm text-muted-foreground">None set on the job.</p>
      </section>
    );
  }
  return (
    <section>
      <h3 className="mb-2 text-xs uppercase tracking-wide text-muted-foreground">{title}</h3>
      <ul className="flex flex-col gap-2">
        {matched.map((s) => (
          <li key={s.skill} className="flex flex-col gap-0.5 text-sm">
            <span className="flex items-center gap-1.5">
              <Check aria-hidden className="size-4 text-emerald-600" />
              <span>{s.skill}</span>
              <span className="sr-only">found</span>
              {s.via === "resume_text" && <span className="text-xs text-muted-foreground">(mentioned in resume)</span>}
              {s.candidate_skill && s.candidate_skill.toLowerCase() !== s.skill.toLowerCase() && (
                <span className="text-xs text-muted-foreground">as “{s.candidate_skill}”</span>
              )}
            </span>
            {s.evidence && (
              <details className="pl-6 text-xs text-muted-foreground">
                <summary className="cursor-pointer select-none">Evidence</summary>
                <blockquote className="mt-1 border-l-2 pl-2 italic">“{s.evidence}”</blockquote>
              </details>
            )}
          </li>
        ))}
        {missing.map((name) => (
          <li key={name} className="flex items-center gap-1.5 text-sm text-muted-foreground">
            <X aria-hidden className="size-4 text-destructive" />
            <span>{name}</span>
            <span className="sr-only">no evidence found</span>
          </li>
        ))}
      </ul>
    </section>
  );
}

function ExperienceBlock({ experience }: { experience: Record<string, unknown> }) {
  const years = experience.candidate_years as number | null | undefined;
  const lo = experience.job_min as number | null | undefined;
  const hi = experience.job_max as number | null | undefined;
  const wanted = lo != null && hi != null ? `${lo}–${hi}` : lo != null ? `${lo}+` : hi != null ? `up to ${hi}` : "not set";
  return (
    <section>
      <h3 className="mb-2 text-xs uppercase tracking-wide text-muted-foreground">Experience</h3>
      <p className="text-sm">
        Candidate: {years != null ? `about ${years} years` : "unknown"}
        {experience.source === "recruiter" && " (verified by a recruiter)"} · Job: {wanted} years
      </p>
      {typeof experience.reasoning === "string" && experience.reasoning && (
        <p className="text-xs text-muted-foreground">AI estimate: {experience.reasoning}</p>
      )}
    </section>
  );
}
