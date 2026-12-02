import { api } from "@/lib/api-client";
import type {
  OrganizationUpdate,
  Invitation,
  InvitationCreated,
  InvitationPreview,
  Me,
  Member,
  Organization,
  Role,
} from "@/services/types";

export const getMe = () => api<Me>("/me", { orgId: null });

export const createOrganization = (name: string) =>
  api<Organization>("/organizations", { method: "POST", body: { name }, orgId: null });

export const getCurrentOrganization = () => api<Organization>("/organizations/current");

export const listMembers = () => api<Member[]>("/organizations/members");

export const changeMemberRole = (userId: string, role: Role) =>
  api<Member>(`/organizations/members/${userId}`, { method: "PATCH", body: { role } });

export const removeMember = (userId: string) =>
  api<void>(`/organizations/members/${userId}`, { method: "DELETE" });

export const listInvitations = () => api<Invitation[]>("/organizations/invitations");

export const createInvitation = (email: string, role: Role) =>
  api<InvitationCreated>("/organizations/invitations", { method: "POST", body: { email, role } });

export const revokeInvitation = (id: string) =>
  api<void>(`/organizations/invitations/${id}`, { method: "DELETE" });

export const previewInvitation = (token: string) =>
  api<InvitationPreview>(`/invitations/${encodeURIComponent(token)}`, { orgId: null });

export const acceptInvitation = (token: string) =>
  api<Organization>(`/invitations/${encodeURIComponent(token)}/accept`, {
    method: "POST",
    orgId: null,
  });

/** Rename and/or set the retention period (owners only). `retention_days: null` = keep. */
export const updateOrganization = (body: OrganizationUpdate) =>
  api<Organization>("/organizations/current", { method: "PATCH", body });
