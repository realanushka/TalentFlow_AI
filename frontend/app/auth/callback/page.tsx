"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";

import { AuthCard } from "@/components/auth/auth-card";
import { buttonVariants } from "@/components/ui/button";
import { getSupabase, safeNext } from "@/lib/supabase";

// Supabase redirects here after email verification, password-reset links and Google sign-in.
function Callback() {
  const router = useRouter();
  const params = useSearchParams();
  const [error, setError] = useState<string | null>(params.get("error_description"));

  useEffect(() => {
    if (params.get("error_description")) return;
    const next = safeNext(params.get("next"));
    const code = params.get("code");
    const supabase = getSupabase();

    (async () => {
      if (code) {
        // PKCE flow: swap the one-time code for a session.
        const { error } = await supabase.auth.exchangeCodeForSession(code);
        if (error) {
          // The client may already have used the code (detectSessionInUrl).
          const { data } = await supabase.auth.getSession();
          if (!data.session) {
            setError(error.message);
            return;
          }
        }
      }
      const { data } = await supabase.auth.getSession();
      if (!data.session) {
        setError("This link is invalid or has expired.");
        return;
      }
      router.replace(next);
    })();
  }, [params, router]);

  if (error) {
    return (
      <AuthCard title="Couldn't sign you in" description={error}>
        <Link href="/login" className={buttonVariants()}>
          Back to sign in
        </Link>
      </AuthCard>
    );
  }
  return <p className="text-sm text-muted-foreground">Signing you in…</p>;
}

export default function AuthCallbackPage() {
  return (
    <div className="flex flex-1 items-center justify-center px-4">
      <Suspense>
        <Callback />
      </Suspense>
    </div>
  );
}
