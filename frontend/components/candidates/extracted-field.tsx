import { AlertTriangle, Sparkles, UserCheck } from "lucide-react";
import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

export type FieldOrigin = {
  source?: string | null;
  confidence?: string | null;
  evidence?: string | null;
  flagged?: boolean;
};

/** Where a value came from: AI extraction (with its confidence) or a recruiter edit. */
export function SourceBadge({ origin }: { origin: FieldOrigin }) {
  if (origin.source === "recruiter") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/10 px-1.5 text-[11px] text-emerald-700 dark:text-emerald-400">
        <UserCheck aria-hidden className="size-3" /> Verified
      </span>
    );
  }
  if (origin.source !== "extracted") return null;
  if (origin.flagged) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/15 px-1.5 text-[11px] text-amber-800 dark:text-amber-300">
        <AlertTriangle aria-hidden className="size-3" /> Unverified
      </span>
    );
  }
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full px-1.5 text-[11px]",
        origin.confidence === "low" ? "bg-amber-500/10 text-amber-800 dark:text-amber-300" : "bg-sky-500/10 text-sky-700 dark:text-sky-300",
      )}
    >
      <Sparkles aria-hidden className="size-3" /> AI{origin.confidence ? ` · ${origin.confidence}` : ""}
    </span>
  );
}

/** The resume quote that backs an extracted value, collapsed by default. */
export function Evidence({ origin }: { origin: FieldOrigin }) {
  if (origin.source !== "extracted") return null;
  if (origin.flagged) {
    return (
      <p className="text-xs text-amber-800 dark:text-amber-300">
        The quoted evidence was not found in the resume. Check this value before relying on it.
      </p>
    );
  }
  if (!origin.evidence) return null;
  return (
    <details className="text-xs text-muted-foreground">
      <summary className="cursor-pointer select-none">Evidence</summary>
      <blockquote className="mt-1 border-l-2 pl-2 italic">“{origin.evidence}”</blockquote>
    </details>
  );
}

/** One profile value with its origin badge and evidence. */
export function ExtractedField({ label, value, origin }: { label: string; value: ReactNode; origin: FieldOrigin }) {
  const empty = value === null || value === undefined || value === "";
  return (
    <div className="flex flex-col gap-0.5">
      <dt className="flex items-center gap-2 text-xs text-muted-foreground">
        {label}
        {!empty && <SourceBadge origin={origin} />}
      </dt>
      <dd className={cn("text-sm", origin.flagged && "text-muted-foreground line-through decoration-amber-500/60")}>
        {empty ? <span className="text-muted-foreground">Not found</span> : value}
      </dd>
      {!empty && <Evidence origin={origin} />}
    </div>
  );
}
