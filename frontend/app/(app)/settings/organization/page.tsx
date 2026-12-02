"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import { FormMessage } from "@/components/auth/auth-card";
import { PageHeader } from "@/components/common/page-header";
import { ErrorState } from "@/components/layout/states";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { CardsSkeleton } from "@/components/ui/skeleton";
import { usePermissions } from "@/hooks/use-permissions";
import { errorMessage } from "@/lib/api-client";
import { getCurrentOrganization, updateOrganization } from "@/services/organizations";
import type { Organization, OrganizationUpdate } from "@/services/types";

const RETENTION_OPTIONS = [
  { value: "", label: "Keep until deleted by hand" },
  { value: "90", label: "90 days" },
  { value: "180", label: "6 months" },
  { value: "365", label: "1 year" },
  { value: "730", label: "2 years" },
];

export default function OrganizationSettingsPage() {
  const org = useQuery({ queryKey: ["organization"], queryFn: getCurrentOrganization });
  const { can } = usePermissions();

  return (
    <div className="flex max-w-2xl flex-col gap-6">
      <PageHeader title="Organization" description={can("org:manage") ? undefined : "Only the owner can change these settings."} />
      {org.isLoading && <CardsSkeleton cards={2} label="Loading settings" />}
      {org.error && <ErrorState message={errorMessage(org.error)} onRetry={() => org.refetch()} />}
      {org.data && <SettingsForm org={org.data} canEdit={can("org:manage")} />}
    </div>
  );
}

function SettingsForm({ org, canEdit }: { org: Organization; canEdit: boolean }) {
  const queryClient = useQueryClient();
  const [saved, setSaved] = useState(false);
  const save = useMutation({
    mutationFn: (body: OrganizationUpdate) => updateOrganization(body),
    onSuccess: (data) => {
      queryClient.setQueryData(["organization"], data);
      void queryClient.invalidateQueries({ queryKey: ["me"] });
      setSaved(true);
    },
  });

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaved(false);
    const f = new FormData(event.currentTarget);
    const retention = String(f.get("retention_days") ?? "");
    save.mutate({
      name: String(f.get("name") ?? "").trim(),
      retention_days: retention ? Number(retention) : null,
    });
  }

  const current = org.retention_days === null ? "" : String(org.retention_days);
  const options = RETENTION_OPTIONS.some((o) => o.value === current)
    ? RETENTION_OPTIONS
    : [...RETENTION_OPTIONS, { value: current, label: `${current} days` }];

  return (
    <form onSubmit={onSubmit} className="flex flex-col gap-6">
      {save.error && <FormMessage kind="error">{errorMessage(save.error)}</FormMessage>}
      {saved && <FormMessage kind="success">Settings saved.</FormMessage>}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">General</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-1.5">
          <Label htmlFor="org-name">Organization name</Label>
          <Input id="org-name" name="name" defaultValue={org.name} minLength={2} maxLength={120} required disabled={!canEdit} />
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Data retention</CardTitle>
          <CardDescription>
            Candidates are deleted automatically, with their resume files and all related records, once they are older
            than this <em>and</em> nobody has edited them or moved one of their applications in that time. Anyone still
            active in a pipeline is kept. Checked every few hours.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-1.5">
          <Label htmlFor="retention">Delete inactive candidates after</Label>
          <select
            id="retention"
            name="retention_days"
            defaultValue={current}
            disabled={!canEdit}
            className="h-8 max-w-xs rounded-lg border bg-background px-2 text-sm"
          >
            {options.map((o) => (
              <option key={o.value} value={o.value}>
                {o.label}
              </option>
            ))}
          </select>
        </CardContent>
      </Card>
      {canEdit && (
        <div>
          <Button type="submit" disabled={save.isPending}>
            {save.isPending ? "Saving…" : "Save settings"}
          </Button>
        </div>
      )}
    </form>
  );
}
