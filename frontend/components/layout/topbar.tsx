"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";

import { FeedbackButton } from "@/components/layout/feedback-button";
import { NotificationBell } from "@/components/layout/notification-bell";
import { OrgSwitcher } from "@/components/layout/org-switcher";
import { Button } from "@/components/ui/button";
import { useOrg } from "@/lib/org-context";
import { getSupabase } from "@/lib/supabase";

export function Topbar() {
  const { me } = useOrg();
  const router = useRouter();
  const queryClient = useQueryClient();

  async function signOut() {
    await getSupabase().auth.signOut();
    queryClient.clear();
    localStorage.removeItem("talentflow.activeOrgId");
    router.replace("/login");
  }

  return (
    <header className="flex h-14 items-center justify-between gap-4 border-b px-4 md:px-6">
      <OrgSwitcher />
      <div className="flex items-center gap-3">
        <FeedbackButton />
        <NotificationBell />
        <span className="hidden text-sm text-muted-foreground sm:inline">{me?.email}</span>
        <Button variant="outline" size="sm" onClick={signOut}>
          Sign out
        </Button>
      </div>
    </header>
  );
}
