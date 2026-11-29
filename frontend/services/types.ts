// Friendly aliases for the generated backend types (lib/api-types.ts, `npm run gen:api`).
import type { components } from "@/lib/api-types";

type Schemas = components["schemas"];

export type Me = Schemas["MeResponse"];
export type MembershipSummary = Schemas["MembershipSummary"];
export type Organization = Schemas["OrganizationRead"];
export type Member = Schemas["MemberRead"];
export type Role = Schemas["Role"];
export type Invitation = Schemas["InvitationRead"];
export type InvitationCreated = Schemas["InvitationCreated"];
export type InvitationPreview = Schemas["InvitationPreview"];
