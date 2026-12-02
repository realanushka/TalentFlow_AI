"use client";

import { useMutation } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import { FormMessage } from "@/components/auth/auth-card";
import { Modal } from "@/components/common/modal";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { errorMessage } from "@/lib/api-client";
import { CLOSED_STAGES, STAGE_LABELS, allowedNextStages } from "@/lib/constants";
import { moveStage } from "@/services/applications";
import type { PipelineStage } from "@/services/types";

/** Asks for a reason when rejecting/withdrawing, then moves the application. */
export function useStageMove(onMoved: () => void) {
  const [pending, setPending] = useState<{ id: string; from: PipelineStage; to: PipelineStage } | null>(null);
  const [error, setError] = useState<string | null>(null);

  const mutation = useMutation({
    mutationFn: (v: { id: string; from: PipelineStage; to: PipelineStage; reason?: string }) =>
      moveStage(v.id, { to_stage: v.to, expected_stage: v.from, reason: v.reason ?? null }),
    onSuccess: () => {
      setPending(null);
      setError(null);
      onMoved();
    },
    onError: (e) => {
      setError(errorMessage(e));
      onMoved(); // refresh: a 409 means someone else moved it
    },
  });

  function request(id: string, from: PipelineStage, to: PipelineStage) {
    setError(null);
    if (from === to) return;
    if (CLOSED_STAGES.includes(to)) setPending({ id, from, to });
    else mutation.mutate({ id, from, to });
  }

  function onReason(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!pending) return;
    const reason = String(new FormData(event.currentTarget).get("reason") ?? "").trim();
    mutation.mutate({ ...pending, reason });
  }

  const dialog = (
    <Modal
      open={!!pending}
      onClose={() => setPending(null)}
      title={pending ? `Move to ${STAGE_LABELS[pending.to]}` : ""}
    >
      <form onSubmit={onReason} className="flex flex-col gap-3">
        {error && <FormMessage kind="error">{error}</FormMessage>}
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="stage-reason">Reason (visible to your team)</Label>
          <Textarea id="stage-reason" name="reason" required maxLength={500} rows={3} autoFocus />
        </div>
        <div className="flex justify-end gap-2">
          <Button type="button" variant="ghost" onClick={() => setPending(null)}>Cancel</Button>
          <Button type="submit" variant="destructive" disabled={mutation.isPending}>
            {mutation.isPending ? "Saving…" : "Confirm"}
          </Button>
        </div>
      </form>
    </Modal>
  );

  return { request, dialog, error: pending ? null : error, busy: mutation.isPending };
}

/** Dropdown for moving one application. */
export function StageSelect({
  applicationId,
  stage,
  onMoved,
  disabled,
}: {
  applicationId: string;
  stage: PipelineStage;
  onMoved: () => void;
  disabled?: boolean;
}) {
  const { request, dialog, error, busy } = useStageMove(onMoved);
  const options = allowedNextStages(stage);
  return (
    <div className="flex flex-col items-end gap-1">
      <label htmlFor={`stage-${applicationId}`} className="sr-only">Stage</label>
      <select
        id={`stage-${applicationId}`}
        value={stage}
        disabled={disabled || busy || options.length === 0}
        onChange={(e) => request(applicationId, stage, e.target.value as PipelineStage)}
        className="h-8 rounded-lg border bg-background px-2 text-sm"
      >
        <option value={stage}>{STAGE_LABELS[stage]}</option>
        {options.map((s) => (
          <option key={s} value={s}>→ {STAGE_LABELS[s]}</option>
        ))}
      </select>
      {error && <p role="alert" className="max-w-64 text-right text-xs text-destructive">{error}</p>}
      {dialog}
    </div>
  );
}
