"use client";

import { useRef, useState, type FormEvent } from "react";

import { FormMessage } from "@/components/auth/auth-card";
import { CriteriaSuggestions, type AppliedCriteria } from "@/components/jobs/criteria-suggestions";
import { SkillInput } from "@/components/jobs/skill-input";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { EMPLOYMENT_TYPE_LABELS } from "@/lib/constants";
import type { EmploymentType, Job, JobCreate } from "@/services/types";

const selectClass = "h-8 w-full rounded-lg border bg-background px-2 text-sm";

/** Create/edit job form. Calls `onSubmit` with the API body. */
export function JobForm({
  initial,
  submitLabel,
  pending,
  error,
  onSubmit,
}: {
  initial?: Job;
  submitLabel: string;
  pending: boolean;
  error: string | null;
  onSubmit: (body: JobCreate) => void;
}) {
  const [required, setRequired] = useState<string[]>(initial?.required_skills ?? []);
  const [preferred, setPreferred] = useState<string[]>(initial?.preferred_skills ?? []);
  const [localError, setLocalError] = useState<string | null>(null);
  const formRef = useRef<HTMLFormElement>(null);

  function formText() {
    const f = new FormData(formRef.current ?? undefined);
    return { title: String(f.get("title") ?? ""), description: String(f.get("description") ?? "") };
  }

  function applyCriteria(c: AppliedCriteria) {
    // Merge without duplicates (case-insensitive); a skill can't be both required and preferred.
    const merge = (current: string[], added: string[], exclude: string[]) => {
      const seen = new Set([...current, ...exclude].map((s) => s.toLowerCase()));
      return [...current, ...added.filter((s) => !seen.has(s.toLowerCase()))];
    };
    const nextRequired = merge(required, c.required, []);
    setRequired(nextRequired);
    setPreferred(merge(preferred, c.preferred, nextRequired));
    // Fill the experience boxes only if the recruiter left them empty.
    const form = formRef.current;
    for (const [name, value] of [["experience_min", c.experienceMin], ["experience_max", c.experienceMax]] as const) {
      const input = form?.elements.namedItem(name) as HTMLInputElement | null;
      if (input && input.value === "" && value !== null) input.value = String(value);
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const f = new FormData(event.currentTarget);
    const text = (name: string) => String(f.get(name) ?? "").trim() || null;
    const num = (name: string) => (text(name) === null ? null : Number(text(name)));
    const min = num("experience_min");
    const max = num("experience_max");
    if (min !== null && max !== null && min > max) {
      setLocalError("Minimum experience can't be more than maximum.");
      return;
    }
    setLocalError(null);
    onSubmit({
      title: String(f.get("title")).trim(),
      department: text("department"),
      location: text("location"),
      employment_type: (text("employment_type") as EmploymentType | null) ?? null,
      experience_min: min,
      experience_max: max,
      description: String(f.get("description") ?? ""),
      required_skills: required,
      preferred_skills: preferred,
    });
  }

  return (
    <form ref={formRef} onSubmit={handleSubmit} className="flex max-w-2xl flex-col gap-5">
      {(localError || error) && <FormMessage kind="error">{localError ?? error}</FormMessage>}

      <div className="flex flex-col gap-1.5">
        <Label htmlFor="title">Job title</Label>
        <Input id="title" name="title" required minLength={2} maxLength={200} defaultValue={initial?.title} />
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="department">Department</Label>
          <Input id="department" name="department" maxLength={100} defaultValue={initial?.department ?? ""} />
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="location">Location</Label>
          <Input id="location" name="location" maxLength={120} placeholder="Remote, Bengaluru…" defaultValue={initial?.location ?? ""} />
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="employment_type">Type</Label>
          <select id="employment_type" name="employment_type" defaultValue={initial?.employment_type ?? ""} className={selectClass}>
            <option value="">Not specified</option>
            {Object.entries(EMPLOYMENT_TYPE_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </div>
      </div>

      <fieldset className="flex flex-col gap-1.5">
        <legend className="mb-1.5 text-sm font-medium">Experience (years)</legend>
        <div className="flex items-center gap-2">
          <Label htmlFor="experience_min" className="sr-only">Minimum years</Label>
          <Input id="experience_min" name="experience_min" type="number" min={0} max={60} placeholder="Min" className="w-24" defaultValue={initial?.experience_min ?? ""} />
          <span className="text-sm text-muted-foreground">to</span>
          <Label htmlFor="experience_max" className="sr-only">Maximum years</Label>
          <Input id="experience_max" name="experience_max" type="number" min={0} max={60} placeholder="Max" className="w-24" defaultValue={initial?.experience_max ?? ""} />
        </div>
      </fieldset>

      <div className="flex flex-col gap-1.5">
        <Label htmlFor="required-skills">Required skills</Label>
        <SkillInput id="required-skills" value={required} onChange={setRequired} />
      </div>
      <div className="flex flex-col gap-1.5">
        <Label htmlFor="preferred-skills">Preferred skills</Label>
        <SkillInput id="preferred-skills" value={preferred} onChange={setPreferred} />
      </div>

      <div className="flex flex-col gap-1.5">
        <Label htmlFor="description">Description</Label>
        <Textarea id="description" name="description" rows={8} maxLength={20000} defaultValue={initial?.description ?? ""} placeholder="Responsibilities, requirements, team…" />
      </div>

      <CriteriaSuggestions getText={formText} onApply={applyCriteria} />

      <div>
        <Button type="submit" disabled={pending}>
          {pending ? "Saving…" : submitLabel}
        </Button>
      </div>
    </form>
  );
}
