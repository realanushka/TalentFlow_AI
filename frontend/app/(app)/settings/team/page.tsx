"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import { FormMessage } from "@/components/auth/auth-card";
import { ErrorState } from "@/components/layout/states";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ListSkeleton } from "@/components/ui/skeleton";
import { errorMessage } from "@/lib/api-client";
import { useOrg } from "@/lib/org-context";
import {
  changeMemberRole,
  createInvitation,
  listInvitations,
  listMembers,
  removeMember,
  revokeInvitation,
} from "@/services/organizations";
import type { Role } from "@/services/types";

const ROLES: Role[] = ["owner", "admin", "recruiter", "viewer"];
const ROLE_HELP: Record<Role, string> = {
  owner: "Everything, including organization settings",
  admin: "Manage team, delete candidates, view audit log",
  recruiter: "Jobs, resumes and pipeline",
  viewer: "Read-only",
};

export default function TeamPage() {
  const { me, activeOrg } = useOrg();
  const queryClient = useQueryClient();
  const canManage = activeOrg?.role === "owner" || activeOrg?.role === "admin";
  const isOwner = activeOrg?.role === "owner";
  const [actionError, setActionError] = useState<string | null>(null);
  const [inviteLink, setInviteLink] = useState<string | null>(null);

  const members = useQuery({ queryKey: ["members"], queryFn: listMembers });
  const invitations = useQuery({
    queryKey: ["invitations"],
    queryFn: listInvitations,
    enabled: canManage,
  });

  const refresh = () => {
    setActionError(null);
    return Promise.all([
      queryClient.invalidateQueries({ queryKey: ["members"] }),
      queryClient.invalidateQueries({ queryKey: ["invitations"] }),
    ]);
  };
  const onError = (e: unknown) => setActionError(errorMessage(e));

  const invite = useMutation({
    mutationFn: ({ email, role }: { email: string; role: Role }) => createInvitation(email, role),
    onSuccess: (inv) => {
      setInviteLink(inv.accept_url);
      return refresh();
    },
    onError,
  });
  const updateRole = useMutation({
    mutationFn: ({ userId, role }: { userId: string; role: Role }) => changeMemberRole(userId, role),
    onSuccess: refresh,
    onError,
  });
  const remove = useMutation({ mutationFn: removeMember, onSuccess: refresh, onError });
  const revoke = useMutation({ mutationFn: revokeInvitation, onSuccess: refresh, onError });

  function onInvite(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setInviteLink(null);
    invite.mutate({ email: String(form.get("email")), role: String(form.get("role")) as Role });
    event.currentTarget.reset();
  }

  const assignable = ROLES.filter((r) => isOwner || r !== "owner");

  return (
    <div className="flex max-w-4xl flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Team</h1>
        <p className="text-sm text-muted-foreground">Who can access {activeOrg?.organization_name}.</p>
      </div>

      {actionError && <FormMessage kind="error">{actionError}</FormMessage>}

      {canManage && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Invite a teammate</CardTitle>
            <CardDescription>
              Email sending isn&apos;t set up yet, so copy the link and send it yourself. It works once
              and expires in 7 days.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            <form onSubmit={onInvite} className="flex flex-col gap-3 sm:flex-row sm:items-end">
              <div className="flex flex-1 flex-col gap-1.5">
                <Label htmlFor="invite-email">Email</Label>
                <Input id="invite-email" name="email" type="email" required />
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="invite-role">Role</Label>
                <select
                  id="invite-role"
                  name="role"
                  defaultValue="recruiter"
                  className="h-8 rounded-md border bg-background px-2 text-sm"
                >
                  {assignable.map((r) => (
                    <option key={r} value={r}>
                      {r}
                    </option>
                  ))}
                </select>
              </div>
              <Button type="submit" disabled={invite.isPending}>
                {invite.isPending ? "Inviting…" : "Create invite link"}
              </Button>
            </form>
            {inviteLink && (
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="invite-link">Invite link (shown once)</Label>
                <div className="flex gap-2">
                  <Input id="invite-link" readOnly value={inviteLink} onFocus={(e) => e.target.select()} />
                  <Button variant="outline" onClick={() => navigator.clipboard.writeText(inviteLink)}>
                    Copy
                  </Button>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Members</CardTitle>
        </CardHeader>
        <CardContent>
          {members.error ? (
            <ErrorState message={errorMessage(members.error)} onRetry={() => members.refetch()} />
          ) : members.isLoading ? (
            <ListSkeleton rows={3} label="Loading team" />
          ) : (
            <ul className="divide-y">
              {members.data?.map((m) => {
                const isSelf = m.user_id === me?.id;
                const editable = canManage && !isSelf && (isOwner || m.role !== "owner");
                return (
                  <li key={m.user_id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium">
                        {m.full_name ?? m.email} {isSelf && <span className="text-muted-foreground">(you)</span>}
                      </p>
                      <p className="truncate text-xs text-muted-foreground">{m.email}</p>
                    </div>
                    <div className="flex items-center gap-2">
                      {editable ? (
                        <>
                          <label htmlFor={`role-${m.user_id}`} className="sr-only">
                            Role for {m.email}
                          </label>
                          <select
                            id={`role-${m.user_id}`}
                            value={m.role}
                            onChange={(e) => updateRole.mutate({ userId: m.user_id, role: e.target.value as Role })}
                            className="h-8 rounded-md border bg-background px-2 text-sm"
                            title={ROLE_HELP[m.role]}
                          >
                            {assignable.map((r) => (
                              <option key={r} value={r}>
                                {r}
                              </option>
                            ))}
                          </select>
                          <Button variant="destructive" size="sm" onClick={() => remove.mutate(m.user_id)}>
                            Remove
                          </Button>
                        </>
                      ) : (
                        <span className="rounded-full bg-muted px-2 py-0.5 text-xs capitalize" title={ROLE_HELP[m.role]}>
                          {m.role}
                        </span>
                      )}
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </CardContent>
      </Card>

      {canManage && (invitations.data?.length ?? 0) > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Pending invitations</CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="divide-y">
              {invitations.data?.map((inv) => (
                <li key={inv.id} className="flex items-center justify-between gap-3 py-3">
                  <div className="min-w-0">
                    <p className="truncate text-sm">{inv.email}</p>
                    <p className="text-xs text-muted-foreground">
                      <span className="capitalize">{inv.role}</span> · expires{" "}
                      {new Date(inv.expires_at).toLocaleDateString()}
                    </p>
                  </div>
                  <Button variant="outline" size="sm" onClick={() => revoke.mutate(inv.id)}>
                    Revoke
                  </Button>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
