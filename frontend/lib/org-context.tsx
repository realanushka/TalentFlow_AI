"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";

import { setActiveOrgHeader } from "@/lib/api-client";
import { getMe } from "@/services/organizations";
import type { Me, MembershipSummary } from "@/services/types";

const STORAGE_KEY = "talentflow.activeOrgId";

type OrgContextValue = {
  me: Me | undefined;
  isLoading: boolean;
  error: unknown;
  activeOrg: MembershipSummary | null;
  switchOrg: (orgId: string) => void;
  refreshMe: () => Promise<unknown>;
};

const OrgContext = createContext<OrgContextValue | null>(null);

export function OrgProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const meQuery = useQuery({ queryKey: ["me"], queryFn: getMe });
  const [chosenId, setChosenId] = useState<string | null>(() =>
    typeof window === "undefined" ? null : localStorage.getItem(STORAGE_KEY),
  );

  // The stored id is only a preference: it must match one of the user's real memberships.
  const memberships = meQuery.data?.memberships;
  const activeOrg = useMemo(() => {
    if (!memberships?.length) return null;
    return memberships.find((m) => m.organization_id === chosenId) ?? memberships[0];
  }, [memberships, chosenId]);

  // Set synchronously during render so child queries already send the right header.
  setActiveOrgHeader(activeOrg?.organization_id ?? null);

  const switchOrg = useCallback(
    (orgId: string) => {
      localStorage.setItem(STORAGE_KEY, orgId);
      setActiveOrgHeader(orgId);
      setChosenId(orgId);
      // Drop every cached org-scoped query, keep /me.
      queryClient.removeQueries({ predicate: (q) => q.queryKey[0] !== "me" });
    },
    [queryClient],
  );

  const value = useMemo<OrgContextValue>(
    () => ({
      me: meQuery.data,
      isLoading: meQuery.isLoading,
      error: meQuery.error,
      activeOrg,
      switchOrg,
      refreshMe: () => meQuery.refetch(),
    }),
    [meQuery, activeOrg, switchOrg],
  );

  return <OrgContext.Provider value={value}>{children}</OrgContext.Provider>;
}

export function useOrg(): OrgContextValue {
  const ctx = useContext(OrgContext);
  if (!ctx) throw new Error("useOrg must be used inside <OrgProvider>");
  return ctx;
}
