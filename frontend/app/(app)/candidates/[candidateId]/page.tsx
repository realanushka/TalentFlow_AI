"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";
import { Suspense, useState, type FormEvent } from "react";

import { FormMessage } from "@/components/auth/auth-card";
import { ProcessingStatus } from "@/components/candidates/processing-status";
import { PageHeader } from "@/components/common/page-header";
import { ErrorState, FullPageMessage } from "@/components/layout/states";
import { NoteList } from "@/components/notes/note-list";
import { StageHistory } from "@/components/pipeline/stage-history";
import { StageSelect } from "@/components/pipeline/stage-mover";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { usePermissions } from "@/hooks/use-permissions";
import { errorMessage } from "@/lib/api-client";
import { createApplication } from "@/services/applications";
import { getCandidate, getDocumentUrl, updateCandidate } from "@/services/candidates";
import { listJobs } from "@/services/jobs";
import type { Candidate } from "@/services/types";

function CandidateProfile() {
  const { candidateId } = useParams<{ candidateId: string }>();
  const { can } = usePermissions();
  const queryClient = useQueryClient();
  const key = ["candidate", candidateId];
  const candidate = useQuery({
    queryKey: key,
    queryFn: () => getCandidate(candidateId),
    // Keep polling while the latest resume is still being processed.
    refetchInterval: (query) => {
      const status = query.state.data?.documents[0]?.status;
      return status === "uploaded" || status === "processing" ? 2000 : false;
    },
  });
  const refresh = () => {
    void queryClient.invalidateQueries({ queryKey: key });
    void queryClient.invalidateQueries({ queryKey: ["history"] });
    void queryClient.invalidateQueries({ queryKey: ["board"] });
  };

  if (candidate.isLoading) return <FullPageMessage>Loading candidate…</FullPageMessage>;
  if (candidate.error) return <ErrorState message={errorMessage(candidate.error)} onRetry={() => candidate.refetch()} />;
  if (!candidate.data) return null;
  const c = candidate.data;

  return (
    <div className="flex max-w-5xl flex-col gap-6">
      <PageHeader
        title={c.display_name}
        description={!c.full_name ? "Name will be filled in automatically once AI parsing arrives (Week 3), or edit it below." : c.email}
      />

      <div className="grid gap-6 md:grid-cols-3">
        <div className="flex flex-col gap-6 md:col-span-2">
          <Card>
            <CardHeader><CardTitle className="text-base">Applications</CardTitle></CardHeader>
            <CardContent className="flex flex-col gap-4">
              {c.applications.length === 0 && <p className="text-sm text-muted-foreground">Not linked to any job yet.</p>}
              {c.applications.map((a) => (
                <div key={a.application_id} className="rounded-lg border px-4 py-3">
                  <div className="flex items-center justify-between gap-3">
                    <Link href={`/jobs/${a.job_id}`} className="font-medium hover:underline">{a.job_title}</Link>
                    <StageSelect applicationId={a.application_id} stage={a.stage} onMoved={refresh} disabled={!can("pipeline:write")} />
                  </div>
                  <details className="mt-2" open={c.applications.length === 1}>
                  <summary className="cursor-pointer text-xs text-muted-foreground">History and notes</summary>
                  <div className="mt-4 grid gap-6 sm:grid-cols-2">
                    <section>
                      <h3 className="mb-2 text-xs uppercase tracking-wide text-muted-foreground">History</h3>
                      <StageHistory applicationId={a.application_id} />
                    </section>
                    <section>
                      <h3 className="mb-2 text-xs uppercase tracking-wide text-muted-foreground">Notes</h3>
                      <NoteList applicationId={a.application_id} />
                    </section>
                  </div>
                  </details>
                </div>
              ))}
              {can("pipeline:write") && <AddToJob candidate={c} onAdded={refresh} />}
            </CardContent>
          </Card>

          <Card>
            <CardHeader><CardTitle className="text-base">Resume text</CardTitle></CardHeader>
            <CardContent>
              {c.extracted_text ? (
                <pre className="max-h-[32rem] overflow-auto whitespace-pre-wrap rounded-lg bg-muted/40 p-4 font-sans text-sm leading-relaxed">
                  {c.extracted_text}
                </pre>
              ) : (
                <p className="text-sm text-muted-foreground">
                  {c.documents.length ? "Text will appear here once processing finishes." : "No resume uploaded."}
                </p>
              )}
            </CardContent>
          </Card>
        </div>

        <div className="flex flex-col gap-6">
          <Card>
            <CardHeader><CardTitle className="text-base">Resume files</CardTitle></CardHeader>
            <CardContent>
              {c.documents.length === 0 ? (
                <p className="text-sm text-muted-foreground">None</p>
              ) : (
                <ul className="flex flex-col gap-3">
                  {c.documents.map((d) => (
                    <li key={d.id} className="flex flex-col gap-2 text-sm">
                      <div className="flex items-start justify-between gap-2">
                        <span className="min-w-0 truncate" title={d.original_filename}>{d.original_filename}</span>
                        <ProcessingStatus status={d.status} errorCode={d.error_code} />
                      </div>
                      <ViewResumeButton documentId={d.id} />
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>
          <ContactCard candidate={c} canEdit={can("candidates:write")} onSaved={refresh} />
        </div>
      </div>
    </div>
  );
}

function ViewResumeButton({ documentId }: { documentId: string }) {
  const [error, setError] = useState<string | null>(null);
  const open = useMutation({
    mutationFn: () => getDocumentUrl(documentId),
    // Short-lived private link (≤ 5 min). Fetched on click so it's always fresh.
    onSuccess: ({ url }) => window.open(url, "_blank", "noopener,noreferrer"),
    onError: (e) => setError(errorMessage(e)),
  });
  return (
    <div>
      <Button variant="outline" size="sm" onClick={() => open.mutate()} disabled={open.isPending}>
        {open.isPending ? "Opening…" : "View PDF"}
      </Button>
      {error && <p role="alert" className="mt-1 text-xs text-destructive">{error}</p>}
    </div>
  );
}

function ContactCard({ candidate, canEdit, onSaved }: { candidate: Candidate; canEdit: boolean; onSaved: () => void }) {
  const [editing, setEditing] = useState(false);
  const save = useMutation({
    mutationFn: (body: { full_name: string | null; email: string | null; phone: string | null }) =>
      updateCandidate(candidate.id, body),
    onSuccess: () => {
      setEditing(false);
      onSaved();
    },
  });

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const f = new FormData(event.currentTarget);
    const val = (n: string) => String(f.get(n) ?? "").trim() || null;
    save.mutate({ full_name: val("full_name"), email: val("email"), phone: val("phone") });
  }

  return (
    <Card>
      <CardHeader><CardTitle className="text-base">Contact</CardTitle></CardHeader>
      <CardContent>
        {editing ? (
          <form onSubmit={onSubmit} className="flex flex-col gap-3">
            {save.error && <FormMessage kind="error">{errorMessage(save.error)}</FormMessage>}
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="c-name">Full name</Label>
              <Input id="c-name" name="full_name" defaultValue={candidate.full_name ?? ""} maxLength={200} required />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="c-email">Email</Label>
              <Input id="c-email" name="email" type="email" defaultValue={candidate.email ?? ""} />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="c-phone">Phone</Label>
              <Input id="c-phone" name="phone" defaultValue={candidate.phone ?? ""} maxLength={50} />
            </div>
            <div className="flex gap-2">
              <Button type="submit" size="sm" disabled={save.isPending}>Save</Button>
              <Button type="button" size="sm" variant="ghost" onClick={() => setEditing(false)}>Cancel</Button>
            </div>
          </form>
        ) : (
          <dl className="flex flex-col gap-2 text-sm">
            <div><dt className="text-xs text-muted-foreground">Name</dt><dd>{candidate.full_name ?? "—"}</dd></div>
            <div><dt className="text-xs text-muted-foreground">Email</dt><dd>{candidate.email ?? "—"}</dd></div>
            <div><dt className="text-xs text-muted-foreground">Phone</dt><dd>{candidate.phone ?? "—"}</dd></div>
            {canEdit && (
              <div><Button size="sm" variant="outline" onClick={() => setEditing(true)}>Edit</Button></div>
            )}
          </dl>
        )}
      </CardContent>
    </Card>
  );
}

function AddToJob({ candidate, onAdded }: { candidate: Candidate; onAdded: () => void }) {
  const jobs = useQuery({ queryKey: ["jobs", { status: "open" }], queryFn: () => listJobs({ status: "open" }) });
  const [error, setError] = useState<string | null>(null);
  const add = useMutation({
    mutationFn: (jobId: string) => createApplication(jobId, candidate.id),
    onSuccess: () => {
      setError(null);
      onAdded();
    },
    onError: (e) => setError(errorMessage(e)),
  });
  const linked = new Set(candidate.applications.map((a) => a.job_id));
  const available = (jobs.data ?? []).filter((j) => !linked.has(j.id));
  if (!available.length) return null;
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor="add-to-job" className="text-xs text-muted-foreground">Add to an open job</label>
      <select
        id="add-to-job"
        value=""
        onChange={(e) => e.target.value && add.mutate(e.target.value)}
        className="h-8 max-w-xs rounded-lg border bg-background px-2 text-sm"
      >
        <option value="">Choose a job…</option>
        {available.map((j) => (
          <option key={j.id} value={j.id}>{j.title}</option>
        ))}
      </select>
      {error && <p role="alert" className="text-xs text-destructive">{error}</p>}
    </div>
  );
}

export default function CandidatePage() {
  return (
    <Suspense fallback={<FullPageMessage>Loading candidate…</FullPageMessage>}>
      <CandidateProfile />
    </Suspense>
  );
}
