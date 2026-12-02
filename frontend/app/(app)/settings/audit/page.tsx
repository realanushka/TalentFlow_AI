"use client";

import { useInfiniteQuery } from "@tanstack/react-query";
import { useState } from "react";

import { EmptyState } from "@/components/common/empty-state";
import { PageHeader } from "@/components/common/page-header";
import { ErrorState } from "@/components/layout/states";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { ListSkeleton } from "@/components/ui/skeleton";
import { usePermissions } from "@/hooks/use-permissions";
import { errorMessage } from "@/lib/api-client";
import { listAuditLogs } from "@/services/audit";
import type { AuditLog } from "@/services/types";

const FILTERS = [
  { value: "", label: "All events" },
  { value: "candidate.", label: "Candidates" },
  { value: "document.", label: "Resume files" },
  { value: "application.", label: "Pipeline" },
  { value: "member.", label: "Team members" },
  { value: "invitation.", label: "Invitations" },
  { value: "job.", label: "Jobs" },
  { value: "interview.", label: "Interview kits" },
  { value: "organization.", label: "Organization settings" },
  { value: "retention.", label: "Automatic deletion" },
];

function describe(log: AuditLog): string {
  const m = log.metadata as Record<string, unknown>;
  const parts: string[] = [];
  if (m.from_stage && m.to_stage) parts.push(`${m.from_stage} → ${m.to_stage}`);
  if (m.from && m.to) parts.push(`${m.from} → ${m.to}`);
  if (m.role) parts.push(`role: ${m.role}`);
  if (m.fields) parts.push(`fields: ${m.fields}`);
  if (m.reason) parts.push(`reason: ${m.reason}`);
  if (typeof m.deleted === "number") parts.push(`${m.deleted} deleted`);
  if (m.to_days !== undefined) parts.push(`retention: ${m.to_days ?? "off"}${m.to_days ? " days" : ""}`);
  return parts.join(" · ");
}

export default function AuditLogPage() {
  const { can } = usePermissions();
  const [action, setAction] = useState("");
  const logs = useInfiniteQuery({
    queryKey: ["audit", action],
    queryFn: ({ pageParam }) => listAuditLogs({ action, cursor: pageParam }),
    initialPageParam: null as string | null,
    getNextPageParam: (last) => last.next_cursor,
    enabled: can("audit:read"),
  });

  if (!can("audit:read")) {
    return <EmptyState title="Admins only" description="Ask an admin or the owner if you need to see the audit log." />;
  }
  const items = logs.data?.pages.flatMap((p) => p.items) ?? [];

  return (
    <div className="flex max-w-5xl flex-col gap-6">
      <PageHeader
        title="Audit log"
        description="Sensitive actions in this organization. Records hold ids and field names, never personal details."
        actions={
          <>
            <label htmlFor="audit-filter" className="sr-only">Filter events</label>
            <select id="audit-filter" value={action} onChange={(e) => setAction(e.target.value)} className="h-8 rounded-lg border bg-background px-2 text-sm">
              {FILTERS.map((f) => (
                <option key={f.value} value={f.value}>{f.label}</option>
              ))}
            </select>
          </>
        }
      />
      {logs.isLoading && <ListSkeleton rows={6} label="Loading audit log" />}
      {logs.error && <ErrorState message={errorMessage(logs.error)} onRetry={() => logs.refetch()} />}
      {logs.data && items.length === 0 && <EmptyState title="No events yet" description="Actions like stage moves, deletions and role changes appear here." />}
      {items.length > 0 && (
        <Card>
          <CardContent className="overflow-x-auto p-0">
            <table className="w-full text-sm">
              <caption className="sr-only">Audit events, newest first</caption>
              <thead>
                <tr className="border-b text-left text-xs text-muted-foreground">
                  <th scope="col" className="px-4 py-2 font-normal">When</th>
                  <th scope="col" className="px-4 py-2 font-normal">Who</th>
                  <th scope="col" className="px-4 py-2 font-normal">Action</th>
                  <th scope="col" className="px-4 py-2 font-normal">Details</th>
                </tr>
              </thead>
              <tbody>
                {items.map((log) => (
                  <tr key={log.id} className="border-b last:border-0">
                    <td className="whitespace-nowrap px-4 py-2 tabular-nums text-muted-foreground">
                      {new Date(log.created_at).toLocaleString()}
                    </td>
                    <td className="px-4 py-2">{log.actor_email ?? <span className="text-muted-foreground">System</span>}</td>
                    <td className="px-4 py-2 font-mono text-xs">{log.action}</td>
                    <td className="px-4 py-2 text-muted-foreground">{describe(log)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </CardContent>
        </Card>
      )}
      {logs.hasNextPage && (
        <div>
          <Button variant="outline" size="sm" onClick={() => logs.fetchNextPage()} disabled={logs.isFetchingNextPage}>
            {logs.isFetchingNextPage ? "Loading…" : "Load older events"}
          </Button>
        </div>
      )}
    </div>
  );
}
