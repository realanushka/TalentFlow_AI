"use client";

import Link from "next/link";

import { useOrg } from "@/lib/org-context";

export function OrgSwitcher() {
  const { me, activeOrg, switchOrg } = useOrg();
  const memberships = me?.memberships ?? [];
  if (!activeOrg) return null;

  return (
    <div className="flex items-center gap-2">
      <label htmlFor="org-switcher" className="sr-only">
        Active organization
      </label>
      <select
        id="org-switcher"
        value={activeOrg.organization_id}
        onChange={(e) => switchOrg(e.target.value)}
        className="h-8 max-w-56 truncate rounded-md border bg-background px-2 text-sm"
      >
        {memberships.map((m) => (
          <option key={m.organization_id} value={m.organization_id}>
            {m.organization_name}
          </option>
        ))}
      </select>
      <span className="rounded-full bg-muted px-2 py-0.5 text-xs capitalize text-muted-foreground">
        {activeOrg.role}
      </span>
      <Link href="/onboarding" className="text-xs text-muted-foreground underline-offset-4 hover:underline">
        New org
      </Link>
    </div>
  );
}
