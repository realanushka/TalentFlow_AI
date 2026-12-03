"use client";

import { useMutation } from "@tanstack/react-query";
import { MessageSquarePlus } from "lucide-react";
import { usePathname } from "next/navigation";
import { useState, type FormEvent } from "react";

import { FormMessage } from "@/components/auth/auth-card";
import { Modal } from "@/components/common/modal";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { errorMessage } from "@/lib/api-client";
import { routeTemplate } from "@/lib/legal";
import { sendFeedback } from "@/services/feedback";
import type { FeedbackCategory } from "@/services/types";

const CATEGORIES: { value: FeedbackCategory; label: string; hint: string }[] = [
  { value: "bug", label: "Something's broken", hint: "An error, wrong result or something that didn't work" },
  { value: "ux", label: "Confusing", hint: "Hard to find, understand or use" },
  { value: "feature", label: "Idea", hint: "Something you wish it did" },
  { value: "other", label: "Other", hint: "Anything else" },
];

/** Beta feedback from any page. Sends the page's route (ids removed), never its contents. */
export function FeedbackButton() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const [category, setCategory] = useState<FeedbackCategory>("bug");
  const [rating, setRating] = useState<number | null>(null);
  const send = useMutation({ mutationFn: sendFeedback });

  function close() {
    setOpen(false);
    setCategory("bug");
    setRating(null);
    send.reset();
  }

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const message = String(new FormData(event.currentTarget).get("message") ?? "").trim();
    send.mutate({ category, message, page: routeTemplate(pathname), rating });
  }

  return (
    <>
      <Button variant="ghost" size="sm" onClick={() => setOpen(true)}>
        <MessageSquarePlus aria-hidden data-icon="inline-start" />
        <span className="hidden sm:inline">Feedback</span>
        <span className="sr-only sm:hidden">Send feedback</span>
      </Button>
      <Modal open={open} onClose={close} title="Send feedback">
        {send.isSuccess ? (
          <div className="flex flex-col gap-4">
            <FormMessage kind="success">Thank you! We read every message.</FormMessage>
            <div className="flex justify-end">
              <Button onClick={close}>Close</Button>
            </div>
          </div>
        ) : (
          <form onSubmit={onSubmit} className="flex flex-col gap-4">
            {send.error && <FormMessage kind="error">{errorMessage(send.error)}</FormMessage>}
            <fieldset className="flex flex-col gap-2">
              <legend className="mb-1 text-sm font-medium">What kind of feedback?</legend>
              {CATEGORIES.map((c) => (
                <label key={c.value} className="flex cursor-pointer items-start gap-2 rounded-lg border p-2 text-sm has-[:checked]:border-primary has-[:checked]:bg-primary/5">
                  <input type="radio" name="category" value={c.value} checked={category === c.value} onChange={() => setCategory(c.value)} className="mt-0.5" />
                  <span>
                    <span className="font-medium">{c.label}</span>
                    <span className="block text-xs text-muted-foreground">{c.hint}</span>
                  </span>
                </label>
              ))}
            </fieldset>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="feedback-message">Tell us more</Label>
              <Textarea id="feedback-message" name="message" rows={4} minLength={3} maxLength={2000} required placeholder="What happened, or what would help?" />
              <p className="text-xs text-muted-foreground">Please don&apos;t include candidates&apos; personal details. We record which page you were on, nothing else.</p>
            </div>
            <fieldset>
              <legend className="mb-1.5 text-sm font-medium">How useful is TalentFlow so far? (optional)</legend>
              <div className="flex gap-1.5">
                {[1, 2, 3, 4, 5].map((n) => (
                  <Button key={n} type="button" size="sm" variant={rating === n ? "default" : "outline"} aria-pressed={rating === n} onClick={() => setRating(rating === n ? null : n)}>
                    {n}
                  </Button>
                ))}
              </div>
              <p className="mt-1 text-xs text-muted-foreground">1 = not useful, 5 = very useful</p>
            </fieldset>
            <div className="flex justify-end gap-2">
              <Button type="button" variant="ghost" onClick={close}>Cancel</Button>
              <Button type="submit" disabled={send.isPending}>{send.isPending ? "Sending…" : "Send"}</Button>
            </div>
          </form>
        )}
      </Modal>
    </>
  );
}
