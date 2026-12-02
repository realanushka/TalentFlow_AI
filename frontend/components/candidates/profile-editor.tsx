"use client";

import { useMutation } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import { FormMessage } from "@/components/auth/auth-card";
import { Evidence, ExtractedField, SourceBadge } from "@/components/candidates/extracted-field";
import { SkillInput } from "@/components/jobs/skill-input";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { errorMessage } from "@/lib/api-client";
import { updateCandidate } from "@/services/candidates";
import type { Candidate, CandidateUpdate, CorrectableField, ProfileField } from "@/services/types";

const FIELDS: { key: Exclude<CorrectableField, "skills">; label: string; type?: string }[] = [
  { key: "full_name", label: "Full name" },
  { key: "headline", label: "Current title" },
  { key: "email", label: "Email", type: "email" },
  { key: "phone", label: "Phone" },
  { key: "location", label: "Location" },
  { key: "total_experience_years", label: "Experience (years)", type: "number" },
];

function display(field: ProfileField, key: string) {
  if (field.value === null || field.value === undefined) return null;
  return key === "total_experience_years" ? `${field.value} years` : String(field.value);
}

/** Profile with AI evidence; recruiters can correct any field (corrections always win). */
export function ProfileEditor({ candidate, canEdit, onSaved }: { candidate: Candidate; canEdit: boolean; onSaved: () => void }) {
  const p = candidate.profile;
  const [editing, setEditing] = useState(false);
  const [skills, setSkills] = useState<string[]>([]);
  const save = useMutation({
    mutationFn: (body: CandidateUpdate) => updateCandidate(candidate.id, body),
    onSuccess: () => {
      setEditing(false);
      onSaved();
    },
  });
  const usableSkills = p.skills.filter((s) => !s.flagged).map((s) => s.name);

  function startEditing() {
    setSkills(usableSkills);
    setEditing(true);
  }

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const f = new FormData(event.currentTarget);
    const body: CandidateUpdate = {};
    for (const { key } of FIELDS) {
      const raw = String(f.get(key) ?? "").trim();
      const current = p[key].value === null ? "" : String(p[key].value);
      if (raw === current) continue; // only send real corrections
      if (key === "total_experience_years") body[key] = raw === "" ? null : Number(raw);
      else body[key] = raw === "" ? null : raw;
    }
    const sameSkills = skills.length === usableSkills.length && skills.every((s, i) => s === usableSkills[i]);
    if (!sameSkills) body.skills = skills;
    if (Object.keys(body).length === 0) {
      setEditing(false);
      return;
    }
    save.mutate(body);
  }

  const verifiedFields = FIELDS.filter(({ key }) => p[key].source === "recruiter").map(({ key }) => key);
  const resettable: CorrectableField[] = [...verifiedFields, ...(p.skills_source === "recruiter" ? (["skills"] as const) : [])];

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center justify-between gap-2 text-base">
          Profile
          {canEdit && !editing && (
            <Button size="sm" variant="outline" onClick={startEditing}>
              Correct
            </Button>
          )}
        </CardTitle>
        <ExtractionNote candidate={candidate} />
      </CardHeader>
      <CardContent>
        {editing ? (
          <form onSubmit={onSubmit} className="flex flex-col gap-3">
            {save.error && <FormMessage kind="error">{errorMessage(save.error)}</FormMessage>}
            {FIELDS.map(({ key, label, type }) => (
              <div key={key} className="flex flex-col gap-1.5">
                <Label htmlFor={`p-${key}`}>{label}</Label>
                <Input
                  id={`p-${key}`}
                  name={key}
                  type={type ?? "text"}
                  defaultValue={p[key].value === null ? "" : String(p[key].value)}
                  {...(type === "number" ? { min: 0, max: 60, step: 0.5 } : { maxLength: 200 })}
                />
              </div>
            ))}
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="p-skills">Skills</Label>
              <SkillInput id="p-skills" value={skills} onChange={setSkills} />
            </div>
            <p className="text-xs text-muted-foreground">Your corrections are kept even if the resume is processed again.</p>
            <div className="flex gap-2">
              <Button type="submit" size="sm" disabled={save.isPending}>
                {save.isPending ? "Saving…" : "Save corrections"}
              </Button>
              <Button type="button" size="sm" variant="ghost" onClick={() => setEditing(false)}>
                Cancel
              </Button>
            </div>
          </form>
        ) : (
          <div className="flex flex-col gap-5">
            <dl className="flex flex-col gap-3">
              {FIELDS.map(({ key, label }) => (
                <ExtractedField key={key} label={label} value={display(p[key], key)} origin={p[key]} />
              ))}
              {p.experience_reasoning && (
                <p className="-mt-2 text-xs text-muted-foreground">AI estimate: {p.experience_reasoning}</p>
              )}
            </dl>
            <section aria-labelledby="skills-heading" className="flex flex-col gap-2">
              <h3 id="skills-heading" className="text-xs text-muted-foreground">
                Skills {p.skills_source === "recruiter" && <SourceBadge origin={{ source: "recruiter" }} />}
              </h3>
              {p.skills.length === 0 ? (
                <p className="text-sm text-muted-foreground">None found</p>
              ) : (
                <ul className="flex flex-col gap-1.5">
                  {p.skills.map((s) => (
                    <li key={`${s.source}-${s.name}`} className="flex flex-col gap-0.5">
                      <span className="flex items-center gap-2 text-sm">
                        <span className={s.flagged ? "text-muted-foreground line-through decoration-amber-500/60" : ""}>{s.name}</span>
                        {s.source !== "recruiter" && <SourceBadge origin={s} />}
                      </span>
                      <Evidence origin={s} />
                    </li>
                  ))}
                </ul>
              )}
            </section>
            {canEdit && resettable.length > 0 && (
              <ResetCorrections candidateId={candidate.id} fields={resettable} onSaved={onSaved} />
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function ExtractionNote({ candidate }: { candidate: Candidate }) {
  const info = candidate.profile.extraction;
  const latest = candidate.documents[0];
  if (latest && (latest.status === "uploaded" || latest.status === "processing")) {
    return <p className="text-xs text-muted-foreground">Reading the resume… fields fill in automatically.</p>;
  }
  if (info.status === "ai_off") {
    return <p className="text-xs text-muted-foreground">AI extraction is switched off on this server. Fill in fields by hand.</p>;
  }
  if (info.status !== "parsed") return null;
  return (
    <p className="text-xs text-muted-foreground">
      Extracted by AI from the resume. Check values against the evidence.
      {info.flagged_count > 0 && ` ${info.flagged_count} value(s) could not be verified.`}
      {info.email_conflict && " The resume's email belongs to another candidate, so it was not copied."}
    </p>
  );
}

const FIELD_LABELS: Record<CorrectableField, string> = {
  full_name: "name",
  email: "email",
  phone: "phone",
  location: "location",
  headline: "title",
  total_experience_years: "experience",
  skills: "skills",
};

function ResetCorrections({ candidateId, fields, onSaved }: { candidateId: string; fields: CorrectableField[]; onSaved: () => void }) {
  const reset = useMutation({ mutationFn: (field: CorrectableField) => updateCandidate(candidateId, { reset: [field] }), onSuccess: onSaved });
  return (
    <div className="flex flex-wrap items-center gap-1.5 text-xs text-muted-foreground">
      Use the AI value again for:
      {fields.map((f) => (
        <Button key={f} size="xs" variant="ghost" disabled={reset.isPending} onClick={() => reset.mutate(f)}>
          {FIELD_LABELS[f]}
        </Button>
      ))}
    </div>
  );
}

/** Work history, education, projects and certifications (read-only, with evidence flags). */
export function ProfileHistory({ candidate }: { candidate: Candidate }) {
  const p = candidate.profile;
  type Row = Record<string, unknown>;
  const text = (r: Row, k: string) => (typeof r[k] === "string" ? (r[k] as string) : null);
  const sections: { title: string; rows: Row[]; render: (r: Row) => string }[] = [
    {
      title: "Experience",
      rows: p.work_history,
      render: (r) =>
        [[text(r, "title"), text(r, "employer")].filter(Boolean).join(" at "), [text(r, "start"), text(r, "end")].filter(Boolean).join(" – ")]
          .filter(Boolean)
          .join(" · "),
    },
    {
      title: "Education",
      rows: p.education,
      render: (r) => [text(r, "degree"), text(r, "field_of_study"), text(r, "institution"), text(r, "end_year")].filter(Boolean).join(", "),
    },
    { title: "Projects", rows: p.projects, render: (r) => [text(r, "name"), text(r, "description")].filter(Boolean).join(" – ") },
    { title: "Certifications", rows: p.certifications, render: (r) => text(r, "value") ?? "" },
  ];
  if (sections.every((s) => s.rows.length === 0)) return null;
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Experience and education</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-5">
        {sections
          .filter((s) => s.rows.length > 0)
          .map((s) => (
            <section key={s.title}>
              <h3 className="mb-2 text-xs uppercase tracking-wide text-muted-foreground">{s.title}</h3>
              <ul className="flex flex-col gap-2">
                {s.rows.map((r, i) => (
                  <li key={i} className="flex flex-col gap-0.5 text-sm">
                    <span className={r.flagged ? "text-muted-foreground line-through decoration-amber-500/60" : ""}>{s.render(r)}</span>
                    <Evidence origin={{ source: "extracted", evidence: text(r, "evidence"), flagged: Boolean(r.flagged) }} />
                  </li>
                ))}
              </ul>
            </section>
          ))}
      </CardContent>
    </Card>
  );
}
