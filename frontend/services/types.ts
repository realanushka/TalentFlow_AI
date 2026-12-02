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

export type Job = Schemas["JobRead"];
export type JobListItem = Schemas["JobListItem"];
export type JobCreate = Schemas["JobCreate"];
export type JobUpdate = Schemas["JobUpdate"];
export type JobStatus = Schemas["JobStatus"];
export type EmploymentType = Schemas["EmploymentType"];

export type Candidate = Schemas["CandidateRead"];
export type CandidateListItem = Schemas["CandidateListItem"];
export type CandidateUpdate = Schemas["CandidateUpdate"];
export type DocumentSummary = Schemas["DocumentSummary"];
export type DocumentStatus = Schemas["DocumentStatus"];
export type DocumentStatusRead = Schemas["DocumentStatusRead"];
export type DocumentUploadResponse = Schemas["DocumentUploadResponse"];

export type Application = Schemas["ApplicationRead"];
export type PipelineStage = Schemas["PipelineStage"];
export type StageHistoryItem = Schemas["StageHistoryItem"];
export type Board = Schemas["Board"];
export type BoardCard = Schemas["BoardCard"];
export type Note = Schemas["NoteRead"];
export type NotificationList = Schemas["NotificationList"];
export type Notification = Schemas["NotificationRead"];
