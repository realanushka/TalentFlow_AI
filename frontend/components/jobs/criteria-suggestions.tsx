"use client";

import { useMutation } from "@tanstack/react-query";
import { Sparkles } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { errorMessage } from "@/lib/api-client";
import { suggestCriteria } from "@/services/jobs";
import type { CriteriaSuggestion, SuggestedSkill } from "@/services/types";

export type AppliedCriteria = {
  required: string[];
  preferred: string[];
  experienceMin: number | null;
  experienceMax: number | null;
};

/**
 * Asks the AI for required/preferred skills from the description. Nothing is saved:
 * the recruiter ticks what to keep, and the job is saved with the normal Save button.
 */
export function CriteriaSuggestions({
  getText,
  onApply,
}: {
  getText: () => { title: string; description: string };
  onApply: (criteria: AppliedCriteria) => void;
}) {
  const [suggestion, setSuggestion] = useState<CriteriaSuggestion | null>(null);
  const [picked, setPicked] = useState<Set<string>>(new Set());
  const [hint, setHint] = useState<string | null>(null);
  const suggest = useMutation({
    mutationFn: ({ title, description }: { title: string; description: string }) => suggestCriteria(title, description),
    onSuccess: (s) => {
      setSuggestion(s);
      // Pre-select only suggestions whose evidence was found in the text.
      setPicked(new Set([...s.required_skills, ...s.preferred_skills].filter((k) => k.verified).map((k) => k.name)));
    },
  });

  function run() {
    const { title, description } = getText();
    if (title.trim().length < 2 || description.trim().length < 30) {
      setHint("Enter a title and at least a few sentences of description first.");
      return;
    }
    setHint(null);
    suggest.mutate({ title, description });
  }

  function toggle(name: string) {
    setPicked((prev) => {
      const next = new Set(prev);
      if (next.has(name)) next.delete(name);
      else next.add(name);
      return next;
    });
  }

  function apply() {
    if (!suggestion) return;
    onApply({
      required: suggestion.required_skills.filter((s) => picked.has(s.name)).map((s) => s.name),
      preferred: suggestion.preferred_skills.filter((s) => picked.has(s.name)).map((s) => s.name),
      experienceMin: suggestion.experience_min,
      experienceMax: suggestion.experience_max,
    });
    setSuggestion(null);
  }

  return (
    <div className="flex flex-col gap-3 rounded-lg border border-dashed p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm text-muted-foreground">Let AI suggest skills and experience from the description. You choose what to keep.</p>
        <Button type="button" size="sm" variant="outline" onClick={run} disabled={suggest.isPending}>
          <Sparkles aria-hidden data-icon="inline-start" />
          {suggest.isPending ? "Reading…" : "Suggest from description"}
        </Button>
      </div>
      {hint && <p className="text-xs text-muted-foreground">{hint}</p>}
      {suggest.error && (
        <p role="alert" className="text-xs text-destructive">
          {errorMessage(suggest.error)}
        </p>
      )}
      {suggestion && (
        <div className="flex flex-col gap-3" aria-live="polite">
          <SkillGroup title="Required" skills={suggestion.required_skills} picked={picked} onToggle={toggle} />
          <SkillGroup title="Preferred" skills={suggestion.preferred_skills} picked={picked} onToggle={toggle} />
          {(suggestion.experience_min !== null || suggestion.experience_max !== null) && (
            <p className="text-sm">
              Experience: {suggestion.experience_min ?? "?"}–{suggestion.experience_max ?? "?"} years
            </p>
          )}
          {suggestion.domain && <p className="text-sm text-muted-foreground">Domain: {suggestion.domain}</p>}
          <div className="flex gap-2">
            <Button type="button" size="sm" onClick={apply}>
              Add selected to the form
            </Button>
            <Button type="button" size="sm" variant="ghost" onClick={() => setSuggestion(null)}>
              Dismiss
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}

function SkillGroup({
  title,
  skills,
  picked,
  onToggle,
}: {
  title: string;
  skills: SuggestedSkill[];
  picked: Set<string>;
  onToggle: (name: string) => void;
}) {
  if (skills.length === 0) return null;
  return (
    <fieldset>
      <legend className="mb-1 text-xs uppercase tracking-wide text-muted-foreground">{title}</legend>
      <ul className="flex flex-wrap gap-2">
        {skills.map((s) => (
          <li key={s.name}>
            <label
              className="flex cursor-pointer items-center gap-1.5 rounded-full border px-2.5 py-1 text-sm has-[:checked]:border-primary has-[:checked]:bg-primary/5"
              title={s.evidence ? `“${s.evidence}”` : undefined}
            >
              <input type="checkbox" checked={picked.has(s.name)} onChange={() => onToggle(s.name)} className="size-3.5" />
              {s.name}
              {!s.verified && <span className="text-xs text-amber-700 dark:text-amber-300">(not found in text)</span>}
            </label>
          </li>
        ))}
      </ul>
    </fieldset>
  );
}
