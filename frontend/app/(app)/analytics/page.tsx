"use client";

import { useQuery } from "@tanstack/react-query";
import { Info } from "lucide-react";
import Link from "next/link";

import { PageHeader } from "@/components/common/page-header";
import { ErrorState } from "@/components/layout/states";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ListSkeleton } from "@/components/ui/skeleton";
import { errorMessage } from "@/lib/api-client";
import { STAGE_LABELS } from "@/lib/constants";
import { getAnalyticsOverview } from "@/services/analytics";
import type { Metric } from "@/services/types";

function formatValue(m: Metric) {
  if (m.value === null) return "—";
  if (m.unit === "percent") return `${m.value}%`;
  if (m.unit === "days") return `${m.value} d`;
  return String(m.value);
}

/** The definition is always reachable: hover/focus shows it, and screen readers get it as a description. */
function Definition({ id, text }: { id: string; text: string }) {
  return (
    <span className="group relative inline-flex">
      <button type="button" aria-describedby={id} className="rounded-full text-muted-foreground hover:text-foreground focus-visible:outline-2">
        <Info aria-hidden className="size-3.5" />
        <span className="sr-only">How this is counted</span>
      </button>
      <span
        id={id}
        role="tooltip"
        className="invisible absolute top-5 left-1/2 z-10 w-64 -translate-x-1/2 rounded-md border bg-popover p-2 text-xs font-normal text-popover-foreground shadow-md group-focus-within:visible group-hover:visible"
      >
        {text}
      </span>
    </span>
  );
}

export default function AnalyticsPage() {
  const overview = useQuery({ queryKey: ["analytics"], queryFn: getAnalyticsOverview });

  if (overview.error) return <ErrorState message={errorMessage(overview.error)} onRetry={() => overview.refetch()} />;
  const data = overview.data;
  const maxStage = Math.max(1, ...(data?.by_stage.map((s) => s.count) ?? [1]));
  const maxJob = Math.max(1, ...(data?.per_job.map((j) => j.count) ?? [1]));

  return (
    <div className="flex max-w-6xl flex-col gap-6">
      <PageHeader
        title="Analytics"
        description={
          data
            ? `Rates and averages need at least ${data.min_sample_size} data points; below that they show "not enough data".`
            : undefined
        }
      />
      {overview.isLoading && <ListSkeleton rows={4} label="Loading analytics" />}
      {data && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {data.metrics.map((m) => (
              <Card key={m.key}>
                <CardContent className="flex flex-col gap-1 pt-4">
                  <span className="flex items-center gap-1.5 text-sm text-muted-foreground">
                    {m.label}
                    <Definition id={`def-${m.key}`} text={m.definition} />
                  </span>
                  {m.insufficient_data ? (
                    <span className="text-sm text-muted-foreground">
                      Not enough data{m.sample_size !== null && ` (${m.sample_size} of ${data.min_sample_size} needed)`}
                    </span>
                  ) : (
                    <span className="text-2xl font-semibold tabular-nums">{formatValue(m)}</span>
                  )}
                  {!m.insufficient_data && m.sample_size !== null && (
                    <span className="text-xs text-muted-foreground">n = {m.sample_size}</span>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Applications by stage</CardTitle>
              </CardHeader>
              <CardContent>
                <table className="w-full text-sm">
                  <caption className="sr-only">Number of applications in each pipeline stage</caption>
                  <tbody>
                    {data.by_stage.map((s) => (
                      <tr key={s.stage}>
                        <th scope="row" className="w-28 py-1 pr-3 text-left font-normal text-muted-foreground">{STAGE_LABELS[s.stage]}</th>
                        <td className="py-1">
                          <div className="flex items-center gap-2">
                            <div className="h-2 rounded-full bg-primary" style={{ width: `${(s.count / maxStage) * 100}%`, minWidth: s.count ? 4 : 0 }} />
                            <span className="tabular-nums">{s.count}</span>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">Applications per job</CardTitle>
              </CardHeader>
              <CardContent>
                {data.per_job.length === 0 ? (
                  <p className="text-sm text-muted-foreground">No jobs yet.</p>
                ) : (
                  <table className="w-full text-sm">
                    <caption className="sr-only">Number of applications for each job (top 10)</caption>
                    <tbody>
                      {data.per_job.map((j) => (
                        <tr key={j.job_id}>
                          <th scope="row" className="max-w-40 truncate py-1 pr-3 text-left font-normal">
                            <Link href={`/jobs/${j.job_id}`} className="hover:underline">{j.title}</Link>
                          </th>
                          <td className="py-1">
                            <div className="flex items-center gap-2">
                              <div className="h-2 rounded-full bg-primary" style={{ width: `${(j.count / maxJob) * 100}%`, minWidth: j.count ? 4 : 0 }} />
                              <span className="tabular-nums">{j.count}</span>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-1.5 text-base">
                Average time in stage
                <Definition id="def-time-in-stage" text={data.time_in_stage_definition} />
              </CardTitle>
            </CardHeader>
            <CardContent>
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs text-muted-foreground">
                    <th scope="col" className="py-1 font-normal">Stage</th>
                    <th scope="col" className="py-1 font-normal">Average</th>
                    <th scope="col" className="py-1 font-normal">Finished stays (n)</th>
                  </tr>
                </thead>
                <tbody>
                  {data.time_in_stage.map((t) => (
                    <tr key={t.stage} className="border-t">
                      <td className="py-1.5">{STAGE_LABELS[t.stage]}</td>
                      <td className="py-1.5 tabular-nums">{t.insufficient_data ? <span className="text-muted-foreground">Not enough data</span> : `${t.avg_days} days`}</td>
                      <td className="py-1.5 tabular-nums">{t.sample_size}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}
