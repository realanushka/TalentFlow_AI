"use client";

import { usePathname, useRouter } from "next/navigation";
import { Suspense, useEffect, type ReactNode } from "react";

import { Sidebar } from "@/components/layout/sidebar";
import { ErrorState, FullPageMessage } from "@/components/layout/states";
import { Topbar } from "@/components/layout/topbar";
import { useSession } from "@/hooks/use-session";
import { errorMessage } from "@/lib/api-client";
import { OrgProvider, useOrg } from "@/lib/org-context";

/** Guards every page in the (app) group: requires a session, then loads /me. */
export default function AppLayout({ children }: { children: ReactNode }) {
  // usePathname() reads the URL at runtime, so it must sit inside a Suspense boundary.
  return (
    <Suspense fallback={<FullPageMessage>Loading…</FullPageMessage>}>
      <SessionGuard>{children}</SessionGuard>
    </Suspense>
  );
}

function SessionGuard({ children }: { children: ReactNode }) {
  const { session, loading } = useSession();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (!loading && !session) {
      router.replace(`/login?next=${encodeURIComponent(pathname)}`);
    }
  }, [loading, session, router, pathname]);

  if (loading || !session) return <FullPageMessage>Loading…</FullPageMessage>;

  return (
    <OrgProvider>
      <Shell>{children}</Shell>
    </OrgProvider>
  );
}

function Shell({ children }: { children: ReactNode }) {
  const { me, isLoading, error, refreshMe } = useOrg();
  const router = useRouter();
  const pathname = usePathname();
  const needsOnboarding = !!me && me.memberships.length === 0 && pathname !== "/onboarding";

  useEffect(() => {
    if (needsOnboarding) router.replace("/onboarding");
  }, [needsOnboarding, router]);

  if (isLoading) return <FullPageMessage>Loading your workspace…</FullPageMessage>;
  if (error) return <ErrorState message={errorMessage(error)} onRetry={() => refreshMe()} />;
  if (needsOnboarding) return <FullPageMessage>Loading…</FullPageMessage>;

  // Onboarding is a focused page without the sidebar.
  if (pathname === "/onboarding") {
    return <main className="flex flex-1 items-center justify-center bg-muted/40 p-4">{children}</main>;
  }

  return (
    <div className="flex min-h-svh flex-1">
      <Sidebar />
      <div className="flex min-w-0 flex-1 flex-col">
        <Topbar />
        <main className="flex-1 p-4 md:p-8">{children}</main>
      </div>
    </div>
  );
}
