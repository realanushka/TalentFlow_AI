"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useState, type FormEvent } from "react";

import { AuthCard, FormMessage } from "@/components/auth/auth-card";
import { Field } from "@/components/auth/field";
import { Button } from "@/components/ui/button";
import { errorMessage } from "@/lib/api-client";
import { authCallbackUrl, getSupabase, safeNext } from "@/lib/supabase";

function SignupForm() {
  const next = safeNext(useSearchParams().get("next"));
  const [error, setError] = useState<string | null>(null);
  const [sentTo, setSentTo] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const email = String(form.get("email"));
    const password = String(form.get("password"));
    if (password !== String(form.get("confirm"))) {
      setError("Passwords do not match.");
      return;
    }
    setPending(true);
    setError(null);
    try {
      const { error } = await getSupabase().auth.signUp({
        email,
        password,
        options: { emailRedirectTo: authCallbackUrl(next) },
      });
      if (error) throw error;
      setSentTo(email);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setPending(false);
    }
  }

  if (sentTo) {
    return (
      <AuthCard title="Check your email" description={`We sent a verification link to ${sentTo}.`}>
        <p className="text-sm text-muted-foreground">
          Open the link to verify your account. You&apos;ll be signed in automatically.
        </p>
      </AuthCard>
    );
  }

  return (
    <AuthCard
      title="Create your account"
      description="Free during beta. No credit card needed."
      footer={
        <>
          Already have an account?{" "}
          <Link href="/login" className="font-medium text-foreground underline-offset-4 hover:underline">
            Sign in
          </Link>
        </>
      }
    >
      {error && <FormMessage kind="error">{error}</FormMessage>}
      <form onSubmit={onSubmit} className="flex flex-col gap-4">
        <Field label="Work email" id="email" type="email" autoComplete="email" required />
        <Field
          label="Password"
          id="password"
          type="password"
          autoComplete="new-password"
          minLength={8}
          required
        />
        <Field
          label="Confirm password"
          id="confirm"
          type="password"
          autoComplete="new-password"
          minLength={8}
          required
        />
        <p className="text-xs text-muted-foreground">
          By creating an account you agree to the{" "}
          <Link href="/terms" className="underline underline-offset-4 hover:text-foreground">beta terms</Link> and the{" "}
          <Link href="/privacy" className="underline underline-offset-4 hover:text-foreground">privacy notice</Link>.
        </p>
        <Button type="submit" disabled={pending}>
          {pending ? "Creating account…" : "Create account"}
        </Button>
      </form>
    </AuthCard>
  );
}

export default function SignupPage() {
  return (
    <Suspense>
      <SignupForm />
    </Suspense>
  );
}
