"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Circle, Pencil, Sparkles, Trash2 } from "lucide-react";
import { useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { ListSkeleton } from "@/components/ui/skeleton";
import { errorMessage } from "@/lib/api-client";
import { addQuestion, approveQuestion, deleteQuestion, generateKit, getKit, updateQuestion } from "@/services/interviews";
import type { InterviewKit as Kit, InterviewQuestion } from "@/services/types";

/** Interview questions by competency: AI drafts that recruiters edit and approve. */
export function InterviewKit({ applicationId, canEdit }: { applicationId: string; canEdit: boolean }) {
  const queryClient = useQueryClient();
  const key = ["interview-kit", applicationId];
  const kit = useQuery({ queryKey: key, queryFn: () => getKit(applicationId) });
  const setKit = (data: Kit) => queryClient.setQueryData(key, data);
  const reload = () => void queryClient.invalidateQueries({ queryKey: key });
  const generate = useMutation({ mutationFn: () => generateKit(applicationId), onSuccess: setKit });
  const [showApprovedOnly, setShowApprovedOnly] = useState(false);

  const data = kit.data;
  const hasQuestions = !!data && data.total_count > 0;

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex flex-wrap items-center justify-between gap-2 text-base">
          Interview kit
          <span className="flex items-center gap-2">
            {hasQuestions && (
              <label className="flex items-center gap-1.5 text-xs font-normal text-muted-foreground">
                <input type="checkbox" checked={showApprovedOnly} onChange={(e) => setShowApprovedOnly(e.target.checked)} />
                Approved only
              </label>
            )}
            {canEdit && (
              <Button size="sm" variant="outline" onClick={() => generate.mutate()} disabled={generate.isPending}>
                <Sparkles aria-hidden data-icon="inline-start" />
                {generate.isPending ? "Generating…" : hasQuestions ? "Suggest more" : "Suggest questions"}
              </Button>
            )}
          </span>
        </CardTitle>
        {hasQuestions && (
          <p className="text-xs text-muted-foreground">
            {data.approved_count} of {data.total_count} approved. AI suggestions are drafts until a recruiter approves them.
          </p>
        )}
      </CardHeader>
      <CardContent className="flex flex-col gap-5">
        {kit.isLoading && <ListSkeleton rows={3} label="Loading interview kit" />}
        {(kit.error || generate.error) && (
          <p role="alert" className="text-sm text-destructive">{errorMessage(kit.error ?? generate.error)}</p>
        )}
        {data && !hasQuestions && (
          <p className="text-sm text-muted-foreground">
            No questions yet. {canEdit ? "Ask the AI for job-related questions based on this job and the candidate's profile, or write your own." : ""}
          </p>
        )}
        {data?.candidate_summary && (
          <section className="rounded-lg bg-muted/40 p-3">
            <h3 className="mb-1 text-xs uppercase tracking-wide text-muted-foreground">Candidate summary (AI)</h3>
            <p className="text-sm">{data.candidate_summary}</p>
          </section>
        )}
        {data?.groups.map((group) => {
          const questions = showApprovedOnly ? group.questions.filter((q) => q.approved) : group.questions;
          if (!questions.length) return null;
          return (
            <section key={group.competency}>
              <h3 className="mb-2 text-sm font-medium">{group.competency}</h3>
              <ol className="flex flex-col gap-3">
                {questions.map((q) => (
                  <QuestionItem key={q.id} question={q} canEdit={canEdit} onChanged={reload} />
                ))}
              </ol>
            </section>
          );
        })}
        {canEdit && data && <AddQuestion applicationId={applicationId} competencies={data.groups.map((g) => g.competency)} onAdded={reload} />}
        {data?.prompt_version && (
          <p className="text-[11px] text-muted-foreground">
            Suggested with {data.prompt_version} · {data.model_version}
          </p>
        )}
      </CardContent>
    </Card>
  );
}

function QuestionItem({ question: q, canEdit, onChanged }: { question: InterviewQuestion; canEdit: boolean; onChanged: () => void }) {
  const [editing, setEditing] = useState(false);
  const approve = useMutation({ mutationFn: () => approveQuestion(q.id, !q.approved), onSuccess: onChanged });
  const remove = useMutation({ mutationFn: () => deleteQuestion(q.id), onSuccess: onChanged });
  const save = useMutation({
    mutationFn: (body: { question: string; follow_ups: string[] }) => updateQuestion(q.id, body),
    onSuccess: () => {
      setEditing(false);
      onChanged();
    },
  });
  const error = approve.error ?? remove.error ?? save.error;

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const f = new FormData(event.currentTarget);
    const followUps = String(f.get("follow_ups") ?? "")
      .split("\n")
      .map((s) => s.trim())
      .filter(Boolean)
      .slice(0, 3);
    save.mutate({ question: String(f.get("question") ?? "").trim(), follow_ups: followUps });
  }

  return (
    <li className="rounded-lg border p-3">
      {editing ? (
        <form onSubmit={onSubmit} className="flex flex-col gap-2">
          <Label htmlFor={`q-${q.id}`} className="sr-only">Question</Label>
          <Textarea id={`q-${q.id}`} name="question" defaultValue={q.question} rows={2} required minLength={3} maxLength={1000} />
          <Label htmlFor={`f-${q.id}`} className="text-xs text-muted-foreground">Follow-ups (one per line, up to 3)</Label>
          <Textarea id={`f-${q.id}`} name="follow_ups" defaultValue={q.follow_ups.join("\n")} rows={2} />
          <p className="text-xs text-muted-foreground">Saving an edit clears the approval: approve it again when you&apos;re happy.</p>
          <div className="flex gap-2">
            <Button type="submit" size="sm" disabled={save.isPending}>Save</Button>
            <Button type="button" size="sm" variant="ghost" onClick={() => setEditing(false)}>Cancel</Button>
          </div>
        </form>
      ) : (
        <div className="flex flex-col gap-1.5">
          <div className="flex items-start justify-between gap-3">
            <p className="text-sm">{q.question}</p>
            <span className="flex shrink-0 items-center gap-1">
              {canEdit ? (
                <Button
                  size="xs"
                  variant={q.approved ? "secondary" : "outline"}
                  onClick={() => approve.mutate()}
                  disabled={approve.isPending}
                  aria-pressed={q.approved}
                >
                  {q.approved ? <CheckCircle2 aria-hidden className="text-emerald-600" /> : <Circle aria-hidden />}
                  {q.approved ? "Approved" : "Approve"}
                </Button>
              ) : (
                q.approved && <span className="text-xs text-emerald-700 dark:text-emerald-400">Approved</span>
              )}
              {canEdit && (
                <>
                  <Button size="icon-xs" variant="ghost" onClick={() => setEditing(true)} aria-label="Edit question">
                    <Pencil aria-hidden />
                  </Button>
                  <Button size="icon-xs" variant="ghost" onClick={() => remove.mutate()} disabled={remove.isPending} aria-label="Delete question">
                    <Trash2 aria-hidden />
                  </Button>
                </>
              )}
            </span>
          </div>
          {q.follow_ups.length > 0 && (
            <ul className="list-disc pl-5 text-xs text-muted-foreground">
              {q.follow_ups.map((f) => (
                <li key={f}>{f}</li>
              ))}
            </ul>
          )}
          <p className="text-[11px] text-muted-foreground">
            {q.source === "ai" ? (q.edited ? "AI suggestion, edited" : "AI suggestion") : "Written by recruiter"}
            {q.rationale && ` · ${q.rationale}`}
          </p>
        </div>
      )}
      {error && <p role="alert" className="mt-1 text-xs text-destructive">{errorMessage(error)}</p>}
    </li>
  );
}

function AddQuestion({ applicationId, competencies, onAdded }: { applicationId: string; competencies: string[]; onAdded: () => void }) {
  const [open, setOpen] = useState(false);
  const add = useMutation({
    mutationFn: (body: { competency: string; question: string }) => addQuestion(applicationId, body),
    onSuccess: () => {
      setOpen(false);
      onAdded();
    },
  });
  if (!open) {
    return (
      <div>
        <Button size="sm" variant="ghost" onClick={() => setOpen(true)}>+ Add your own question</Button>
      </div>
    );
  }
  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const f = new FormData(event.currentTarget);
    add.mutate({ competency: String(f.get("competency")).trim(), question: String(f.get("question")).trim() });
  }
  return (
    <form onSubmit={onSubmit} className="flex flex-col gap-2 rounded-lg border border-dashed p-3">
      <Label htmlFor="new-competency">Competency</Label>
      <Input id="new-competency" name="competency" list="competency-options" required maxLength={100} />
      <datalist id="competency-options">
        {competencies.map((c) => (
          <option key={c} value={c} />
        ))}
      </datalist>
      <Label htmlFor="new-question">Question</Label>
      <Textarea id="new-question" name="question" rows={2} required minLength={3} maxLength={1000} />
      {add.error && <p role="alert" className="text-xs text-destructive">{errorMessage(add.error)}</p>}
      <div className="flex gap-2">
        <Button type="submit" size="sm" disabled={add.isPending}>Add</Button>
        <Button type="button" size="sm" variant="ghost" onClick={() => setOpen(false)}>Cancel</Button>
      </div>
    </form>
  );
}
