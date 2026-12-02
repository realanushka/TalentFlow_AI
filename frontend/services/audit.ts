import { api } from "@/lib/api-client";
import type { AuditLogPage } from "@/services/types";

export function listAuditLogs(filters: { action?: string; cursor?: string | null } = {}) {
  const params = new URLSearchParams({ limit: "50" });
  if (filters.action) params.set("action", filters.action);
  if (filters.cursor) params.set("cursor", filters.cursor);
  return api<AuditLogPage>(`/audit-logs?${params.toString()}`);
}
