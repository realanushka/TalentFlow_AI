import type { MatchComponent } from "@/services/types";

/** One bar per scoring component, with its weight. Unmeasured parts say so instead of showing 0. */
export function ComponentBars({ components }: { components: MatchComponent[] }) {
  return (
    <ul className="flex flex-col gap-3">
      {components.map((c) => {
        const pct = c.score === null ? null : Math.round(c.score * 100);
        return (
          <li key={c.key} className="flex flex-col gap-1">
            <div className="flex items-baseline justify-between gap-2 text-sm">
              <span>
                {c.label} <span className="text-xs text-muted-foreground">· weight {Math.round(c.weight * 100)}%</span>
              </span>
              <span className="tabular-nums text-muted-foreground">{pct === null ? "not measured" : `${pct}%`}</span>
            </div>
            <div
              className="h-2 overflow-hidden rounded-full bg-muted"
              role="meter"
              aria-label={c.label}
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={pct ?? undefined}
              aria-valuetext={pct === null ? "not measured" : `${pct} percent`}
            >
              {pct !== null && <div className="h-full rounded-full bg-primary" style={{ width: `${pct}%` }} />}
            </div>
            {c.key.endsWith("_skills") && typeof c.detail.total === "number" && c.detail.total > 0 && (
              <span className="text-xs text-muted-foreground">
                {String(c.detail.matched)} of {String(c.detail.total)} found
              </span>
            )}
          </li>
        );
      })}
    </ul>
  );
}
