import { JOB_STATUS_LABELS } from "@/lib/constants";
import { cn } from "@/lib/utils";
import type { JobStatus } from "@/services/types";

const STYLES: Record<JobStatus, string> = {
  draft: "bg-muted text-muted-foreground",
  open: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-400",
  paused: "bg-amber-500/15 text-amber-700 dark:text-amber-400",
  closed: "bg-zinc-500/15 text-zinc-600 dark:text-zinc-400",
};

export function JobStatusBadge({ status, archived }: { status: JobStatus; archived?: boolean }) {
  if (archived) {
    return <span className="rounded-full bg-muted px-2 py-0.5 text-xs text-muted-foreground">Archived</span>;
  }
  return (
    <span className={cn("rounded-full px-2 py-0.5 text-xs font-medium", STYLES[status])}>
      {JOB_STATUS_LABELS[status]}
    </span>
  );
}
