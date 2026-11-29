"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";

import { AuthCard, FormMessage } from "@/components/auth/auth-card";
import { Field } from "@/components/auth/field";
import { Button } from "@/components/ui/button";
import { errorMessage } from "@/lib/api-client";
import { useOrg } from "@/lib/org-context";
import { createOrganization } from "@/services/organizations";

export default function OnboardingPage() {
  const router = useRouter();
  const { me, refreshMe, switchOrg } = useOrg();
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const isFirst = (me?.memberships.length ?? 0) === 0;

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const name = String(new FormData(event.currentTarget).get("name"));
    setPending(true);
    setError(null);
    try {
      const org = await createOrganization(name);
      await refreshMe();
      switchOrg(org.id);
      router.replace("/dashboard");
    } catch (e) {
      setError(errorMessage(e));
      setPending(false);
    }
  }

  return (
    <AuthCard
      title={isFirst ? "Create your workspace" : "Create another organization"}
      description="An organization holds your jobs, candidates and team. You'll be its owner."
    >
      {error && <FormMessage kind="error">{error}</FormMessage>}
      <form onSubmit={onSubmit} className="flex flex-col gap-4">
        <Field
          label="Organization name"
          id="name"
          placeholder="Acme Recruiting"
          minLength={2}
          maxLength={120}
          required
          autoFocus
        />
        <Button type="submit" disabled={pending}>
          {pending ? "Creating…" : "Create organization"}
        </Button>
      </form>
      {!isFirst && (
        <Button variant="ghost" onClick={() => router.back()}>
          Cancel
        </Button>
      )}
      <p className="text-center text-xs text-muted-foreground">
        Been invited to a team? Open the invitation link you were sent instead.
      </p>
    </AuthCard>
  );
}
