// Which sign-in methods are switched on in the Supabase project (Authentication → Providers).
// Used to show "Continue with Google" only when Google is actually enabled.
import { useEffect, useState } from "react";

import { env } from "@/lib/env";

let cached: Promise<Record<string, boolean>> | null = null;

/** Public Supabase endpoint; needs only the publishable/anon key. Cached for the page's life. */
export function loadProviders(): Promise<Record<string, boolean>> {
  if (!cached) {
    cached = fetch(`${env.supabaseUrl}/auth/v1/settings`, { headers: { apikey: env.supabaseAnonKey } })
      .then((r) => (r.ok ? r.json() : { external: {} }))
      .then((body: { external?: Record<string, boolean> }) => body.external ?? {})
      .catch(() => ({}));
  }
  return cached;
}

/** For tests. */
export function resetProvidersCache(): void {
  cached = null;
}

/** true / false once known; null while loading (render nothing yet, so the button doesn't flash). */
export function useProviderEnabled(provider: string): boolean | null {
  const [enabled, setEnabled] = useState<boolean | null>(null);
  useEffect(() => {
    let alive = true;
    void loadProviders().then((p) => {
      if (alive) setEnabled(Boolean(p[provider]));
    });
    return () => {
      alive = false;
    };
  }, [provider]);
  return enabled;
}

/** Supabase's raw "provider is not enabled" error, in plain language. */
export function oauthErrorMessage(message: string): string {
  return /provider is not enabled|unsupported provider/i.test(message)
    ? "Google sign-in isn't set up yet. Please sign in with your email and password."
    : message;
}
