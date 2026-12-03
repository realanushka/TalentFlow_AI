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

// Week 3: AI profile, job criteria, matching, interviews, analytics
export type CandidateProfile = Schemas["CandidateProfile"];
export type ProfileField = Schemas["ProfileField"];
export type ProfileSkill = Schemas["ProfileSkill"];
export type CorrectableField = NonNullable<CandidateUpdate["reset"]>[number];
export type CriteriaSuggestion = Schemas["CriteriaSuggestionRead"];
export type SuggestedSkill = Schemas["SuggestedSkillOut"];
export type MatchStatus = Schemas["MatchStatus"];
export type Match = Schemas["MatchRead"];
export type MatchComponent = Schemas["MatchComponent"];
export type SkillEvidence = Schemas["SkillEvidence"];
export type InterviewKit = Schemas["InterviewKitRead"];
export type InterviewQuestion = Schemas["QuestionRead"];
export type QuestionCreate = Schemas["QuestionCreate"];
export type QuestionUpdate = Schemas["QuestionUpdate"];
export type AnalyticsOverview = Schemas["AnalyticsOverview"];
export type Metric = Schemas["MetricRead"];

// Week 4: audit log, organization settings
export type AuditLog = Schemas["AuditLogRead"];
export type AuditLogPage = Schemas["AuditLogPage"];
export type OrganizationUpdate = Schemas["OrganizationUpdate"];

// Week 5: beta feedback
export type FeedbackCreate = Schemas["FeedbackCreate"];
export type FeedbackCategory = Schemas["FeedbackCategory"];
