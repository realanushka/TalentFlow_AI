"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState, type FormEvent } from "react";

import { AuthCard, FormMessage } from "@/components/auth/auth-card";
import { Field } from "@/components/auth/field";
import { Button } from "@/components/ui/button";
import { errorMessage } from "@/lib/api-client";
import { oauthErrorMessage, useProviderEnabled } from "@/lib/auth-providers";
import { authCallbackUrl, getSupabase, safeNext } from "@/lib/supabase";

function LoginForm() {
  const router = useRouter();
  const next = safeNext(useSearchParams().get("next"));
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const googleEnabled = useProviderEnabled("google");

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setPending(true);
    setError(null);
    try {
      const { error } = await getSupabase().auth.signInWithPassword({
        email: String(form.get("email")),
        password: String(form.get("password")),
      });
      if (error) throw error;
      router.replace(next);
    } catch (e) {
      setError(errorMessage(e));
      setPending(false);
    }
  }

  async function onGoogle() {
    setError(null);
    const { error } = await getSupabase().auth.signInWithOAuth({
      provider: "google",
      options: { redirectTo: authCallbackUrl(next) },
    });
    if (error) setError(oauthErrorMessage(errorMessage(error)));
  }

  const signupHref = next === "/dashboard" ? "/signup" : `/signup?next=${encodeURIComponent(next)}`;

  return (
    <AuthCard
      title="Sign in"
      description="Welcome back to your recruiting workspace."
      footer={
        <>
          No account?{" "}
          <Link href={signupHref} className="font-medium text-foreground underline-offset-4 hover:underline">
            Create one
          </Link>
        </>
      }
    >
      {error && <FormMessage kind="error">{error}</FormMessage>}
      <form onSubmit={onSubmit} className="flex flex-col gap-4">
        <Field label="Email" id="email" type="email" autoComplete="email" required />
        <Field label="Password" id="password" type="password" autoComplete="current-password" required />
        <div className="-mt-2 text-right text-sm">
          <Link href="/forgot-password" className="text-muted-foreground underline-offset-4 hover:underline">
            Forgot password?
          </Link>
        </div>
        <Button type="submit" disabled={pending}>
          {pending ? "Signing in…" : "Sign in"}
        </Button>
      </form>
      {/* Shown only when Google is enabled in Supabase → Authentication → Providers. */}
      {googleEnabled && (
        <Button type="button" variant="outline" onClick={onGoogle}>
          Continue with Google
        </Button>
      )}
    </AuthCard>
  );
}

export default function LoginPage() {
  // useSearchParams needs a Suspense boundary so the page can still be prerendered.
  return (
    <Suspense>
      <LoginForm />
    </Suspense>
  );
}
