import { cn } from "@/lib/utils";

export const BAND_LABELS: Record<string, string> = {
  strong: "Strong evidence",
  moderate: "Moderate evidence",
  limited: "Limited evidence",
  insufficient: "Not enough information",
};

const BAND_STYLES: Record<string, string> = {
  strong: "bg-emerald-500/10 text-emerald-800 ring-emerald-500/30 dark:text-emerald-300",
  moderate: "bg-sky-500/10 text-sky-800 ring-sky-500/30 dark:text-sky-300",
  limited: "bg-muted text-muted-foreground ring-border",
  insufficient: "bg-muted text-muted-foreground ring-border",
};

/** Score with its band. The band leads: the number alone suggests more precision than it has. */
export function ScoreBand({ score, band, size = "md" }: { score: number | null | undefined; band: string | null | undefined; size?: "sm" | "md" }) {
  if (score === null || score === undefined || !band) return null;
  const label = BAND_LABELS[band] ?? band;
  if (size === "sm") {
    return (
      <span
        className={cn("inline-flex items-center gap-1 rounded-full px-1.5 text-[11px] tabular-nums ring-1 ring-inset", BAND_STYLES[band])}
        title={`Match: ${label} (${score}/100). An assistance signal, not a decision.`}
      >
        {band === "insufficient" ? "?" : score}
        <span className="sr-only">match score, {label}</span>
      </span>
    );
  }
  return (
    <div className={cn("inline-flex items-baseline gap-3 rounded-xl px-4 py-2 ring-1 ring-inset", BAND_STYLES[band])}>
      {band !== "insufficient" && (
        <span className="text-3xl font-semibold tabular-nums">
          {score}
          <span className="text-sm font-normal opacity-70">/100</span>
        </span>
      )}
      <span className="text-sm font-medium">{label}</span>
    </div>
  );
}
