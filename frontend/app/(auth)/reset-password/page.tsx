"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";

import { AuthCard, FormMessage } from "@/components/auth/auth-card";
import { Field } from "@/components/auth/field";
import { Button, buttonVariants } from "@/components/ui/button";
import { useSession } from "@/hooks/use-session";
import { errorMessage } from "@/lib/api-client";
import { getSupabase } from "@/lib/supabase";

// Reached from the email link via /auth/callback, which signs the user in first.
export default function ResetPasswordPage() {
  const router = useRouter();
  const { session, loading } = useSession();
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const password = String(form.get("password"));
    if (password !== String(form.get("confirm"))) {
      setError("Passwords do not match.");
      return;
    }
    setPending(true);
    setError(null);
    try {
      const { error } = await getSupabase().auth.updateUser({ password });
      if (error) throw error;
      router.replace("/dashboard");
    } catch (e) {
      setError(errorMessage(e));
      setPending(false);
    }
  }

  if (loading) return null;

  if (!session) {
    return (
      <AuthCard title="Link expired" description="This reset link is invalid or has expired.">
        <Link href="/forgot-password" className={buttonVariants()}>
          Request a new link
        </Link>
      </AuthCard>
    );
  }

  return (
    <AuthCard title="Choose a new password">
      {error && <FormMessage kind="error">{error}</FormMessage>}
      <form onSubmit={onSubmit} className="flex flex-col gap-4">
        <Field label="New password" id="password" type="password" autoComplete="new-password" minLength={8} required />
        <Field label="Confirm password" id="confirm" type="password" autoComplete="new-password" minLength={8} required />
        <Button type="submit" disabled={pending}>
          {pending ? "Saving…" : "Save password"}
        </Button>
      </form>
    </AuthCard>
  );
}
