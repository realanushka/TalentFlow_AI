"use client";

import { useQuery } from "@tanstack/react-query";

import { STAGE_LABELS } from "@/lib/constants";
import { getHistory } from "@/services/applications";

/** Timeline of stage changes: who moved it, when, and why. */
export function StageHistory({ applicationId }: { applicationId: string }) {
  const history = useQuery({
    queryKey: ["history", applicationId],
    queryFn: () => getHistory(applicationId),
  });
  if (history.isLoading) return <p className="text-xs text-muted-foreground">Loading history…</p>;
  if (!history.data?.length) return null;
  return (
    <ol className="flex flex-col gap-2 border-l pl-4">
      {history.data.map((h) => (
        <li key={h.id} className="text-xs">
          <span className="font-medium">
            {h.from_stage ? `${STAGE_LABELS[h.from_stage]} → ${STAGE_LABELS[h.to_stage]}` : `Added as ${STAGE_LABELS[h.to_stage]}`}
          </span>
          <span className="text-muted-foreground">
            {" "}· {h.actor_email ?? "system"} · {new Date(h.created_at).toLocaleString()}
          </span>
          {h.reason && <p className="mt-0.5 text-muted-foreground">Reason: {h.reason}</p>}
        </li>
      ))}
    </ol>
  );
}
