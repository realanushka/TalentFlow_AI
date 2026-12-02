import { api } from "@/lib/api-client";
import type { Application, MatchStatus } from "@/services/types";

export const getApplication = (id: string) => api<Application>(`/applications/${id}`);
export const getMatch = (applicationId: string) => api<MatchStatus>(`/applications/${applicationId}/match`);
/** Recompute now from the current profile and job. */
export const refreshMatch = (applicationId: string) =>
  api<MatchStatus>(`/applications/${applicationId}/match`, { method: "POST" });
