"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { Suspense, useEffect } from "react";

import { AuthCard, FormMessage } from "@/components/auth/auth-card";
import { FullPageMessage } from "@/components/layout/states";
import { Button, buttonVariants } from "@/components/ui/button";
import { useSession } from "@/hooks/use-session";
import { ApiError, errorMessage } from "@/lib/api-client";
import { getSupabase } from "@/lib/supabase";
import { acceptInvitation, previewInvitation } from "@/services/organizations";

const STORAGE_KEY = "talentflow.activeOrgId";

function Invite() {
  const { token } = useParams<{ token: string }>();
  const router = useRouter();
  const queryClient = useQueryClient();
  const { session, loading } = useSession();
  const here = `/invite/${token}`;

  useEffect(() => {
    if (!loading && !session) router.replace(`/login?next=${encodeURIComponent(here)}`);
  }, [loading, session, router, here]);

  const preview = useQuery({
    queryKey: ["invitation", token],
    queryFn: () => previewInvitation(token),
    enabled: !!session,
    retry: false,
  });

  const accept = useMutation({
    mutationFn: () => acceptInvitation(token),
    onSuccess: async (org) => {
      localStorage.setItem(STORAGE_KEY, org.id);
      await queryClient.invalidateQueries({ queryKey: ["me"] });
      router.replace("/dashboard");
    },
  });

  if (loading || !session || preview.isLoading) {
    return (
      <div className="flex flex-1 flex-col bg-muted/40">
        <FullPageMessage>Loading invitation…</FullPageMessage>
      </div>
    );
  }

  const email = session.user.email;
  let body;
  if (preview.error) {
    const err = preview.error;
    const wrongAccount = err instanceof ApiError && err.code === "invitation_not_found";
    body = (
      <AuthCard
        title="Invitation unavailable"
        description={
          wrongAccount
            ? `This invitation wasn't found for ${email}. It may be for another email address, or it was revoked.`
            : errorMessage(err)
        }
      >
        {wrongAccount && (
          <Button
            variant="outline"
            onClick={async () => {
              await getSupabase().auth.signOut();
              router.replace(`/login?next=${encodeURIComponent(here)}`);
            }}
          >
            Sign in with a different account
          </Button>
        )}
        <Link href="/dashboard" className={buttonVariants({ variant: "ghost" })}>
          Go to dashboard
        </Link>
      </AuthCard>
    );
  } else if (preview.data) {
    body = (
      <AuthCard
        title={`Join ${preview.data.organization_name}`}
        description={`You've been invited as ${preview.data.role}. Signed in as ${email}.`}
      >
        {accept.error && <FormMessage kind="error">{errorMessage(accept.error)}</FormMessage>}
        <Button onClick={() => accept.mutate()} disabled={accept.isPending}>
          {accept.isPending ? "Joining…" : "Accept invitation"}
        </Button>
        <p className="text-center text-xs text-muted-foreground">
          Expires {new Date(preview.data.expires_at).toLocaleString()}
        </p>
      </AuthCard>
    );
  }

  return <div className="flex flex-1 items-center justify-center bg-muted/40 px-4 py-12">{body}</div>;
}

export default function InvitePage() {
  // useParams reads the URL at runtime, so it must sit inside a Suspense boundary.
  return (
    <Suspense fallback={<FullPageMessage>Loading invitation…</FullPageMessage>}>
      <Invite />
    </Suspense>
  );
}
