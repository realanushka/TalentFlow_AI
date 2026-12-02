"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Trash2 } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Modal } from "@/components/common/modal";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { errorMessage } from "@/lib/api-client";
import { deleteCandidate } from "@/services/candidates";

/** Permanent deletion (admins/owners). Typing DELETE guards against accidental clicks. */
export function DeleteCandidate({ candidateId, name }: { candidateId: string; name: string }) {
  const [open, setOpen] = useState(false);
  const [confirmText, setConfirmText] = useState("");
  const router = useRouter();
  const queryClient = useQueryClient();
  const remove = useMutation({
    mutationFn: () => deleteCandidate(candidateId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["candidates"] });
      void queryClient.invalidateQueries({ queryKey: ["board"] });
      router.replace("/candidates");
    },
  });
  const close = () => {
    setOpen(false);
    setConfirmText("");
    remove.reset();
  };

  return (
    <>
      <Button variant="outline" size="sm" onClick={() => setOpen(true)} className="text-destructive">
        <Trash2 aria-hidden data-icon="inline-start" />
        Delete candidate
      </Button>
      <Modal open={open} onClose={close} title={`Delete ${name}?`}>
        <p className="text-sm text-muted-foreground">
          This permanently deletes the candidate, their resume files, applications, notes, match results and
          interview questions. It can&apos;t be undone. The audit log keeps a record that a deletion happened, without
          any personal details.
        </p>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="confirm-delete">Type DELETE to confirm</Label>
          <Input id="confirm-delete" value={confirmText} onChange={(e) => setConfirmText(e.target.value)} autoComplete="off" />
        </div>
        {remove.error && (
          <p role="alert" className="text-sm text-destructive">
            {errorMessage(remove.error)}
          </p>
        )}
        <div className="flex justify-end gap-2">
          <Button variant="ghost" onClick={close}>
            Cancel
          </Button>
          <Button variant="destructive" disabled={confirmText !== "DELETE" || remove.isPending} onClick={() => remove.mutate()}>
            {remove.isPending ? "Deleting…" : "Delete permanently"}
          </Button>
        </div>
      </Modal>
    </>
  );
}
