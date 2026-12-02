import type { DocumentStatus, EmploymentType, JobStatus, PipelineStage } from "@/services/types";

export const ACTIVE_STAGES: PipelineStage[] = ["applied", "screening", "shortlisted", "interview", "offer"];
export const BOARD_STAGES: PipelineStage[] = [...ACTIVE_STAGES, "hired", "rejected", "withdrawn"];
export const CLOSED_STAGES: PipelineStage[] = ["rejected", "withdrawn"];

export const STAGE_LABELS: Record<PipelineStage, string> = {
  applied: "Applied",
  screening: "Screening",
  shortlisted: "Shortlisted",
  interview: "Interview",
  offer: "Offer",
  hired: "Hired",
  rejected: "Rejected",
  withdrawn: "Withdrawn",
};

/** Mirrors backend services/pipeline/transitions.py (the backend still enforces it). */
export function allowedNextStages(from: PipelineStage): PipelineStage[] {
  if (from === "hired") return [];
  if (CLOSED_STAGES.includes(from)) return ACTIVE_STAGES;
  return BOARD_STAGES.filter((s) => s !== from);
}

export const JOB_STATUS_LABELS: Record<JobStatus, string> = {
  draft: "Draft",
  open: "Open",
  paused: "Paused",
  closed: "Closed",
};

/** Mirrors backend services/jobs/service.py ALLOWED_STATUS_CHANGES. */
export const JOB_STATUS_NEXT: Record<JobStatus, JobStatus[]> = {
  draft: ["open", "closed"],
  open: ["paused", "closed"],
  paused: ["open", "closed"],
  closed: ["open"],
};

export const EMPLOYMENT_TYPE_LABELS: Record<EmploymentType, string> = {
  full_time: "Full-time",
  part_time: "Part-time",
  contract: "Contract",
  internship: "Internship",
  temporary: "Temporary",
};

export const DOCUMENT_STATUS_LABELS: Record<DocumentStatus, string> = {
  uploaded: "Queued",
  processing: "Processing",
  parsed: "Ready",
  failed: "Failed",
};

export const DOCUMENT_ERROR_MESSAGES: Record<string, string> = {
  no_text_layer: "This looks like a scanned PDF with no text. Scanned resumes aren't supported yet.",
  unreadable_pdf: "The PDF couldn't be read. Try exporting it again.",
};

export const MAX_UPLOAD_MB = 10;
