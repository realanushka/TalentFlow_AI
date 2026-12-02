import { api, apiUpload } from "@/lib/api-client";
import type {
  Candidate,
  CandidateListItem,
  CandidateUpdate,
  DocumentStatusRead,
  DocumentUploadResponse,
  PipelineStage,
} from "@/services/types";

export type CandidateFilters = { q?: string; jobId?: string; stage?: PipelineStage | "" };

export function listCandidates(filters: CandidateFilters = {}) {
  const params = new URLSearchParams();
  if (filters.q) params.set("q", filters.q);
  if (filters.jobId) params.set("job_id", filters.jobId);
  if (filters.stage) params.set("stage", filters.stage);
  const qs = params.toString();
  return api<CandidateListItem[]>(`/candidates${qs ? `?${qs}` : ""}`);
}

export const getCandidate = (id: string) => api<Candidate>(`/candidates/${id}`);
export const createCandidate = (body: { full_name: string; email?: string | null; phone?: string | null }) =>
  api<Candidate>("/candidates", { method: "POST", body });
export const updateCandidate = (id: string, body: CandidateUpdate) =>
  api<Candidate>(`/candidates/${id}`, { method: "PATCH", body });

export function uploadResume(file: File, jobId?: string) {
  const form = new FormData();
  form.append("file", file);
  if (jobId) form.append("job_id", jobId);
  return apiUpload<DocumentUploadResponse>("/documents/upload", form);
}

export const getDocumentStatus = (id: string) => api<DocumentStatusRead>(`/documents/${id}/status`);
export const getDocumentUrl = (id: string) =>
  api<{ url: string; expires_in: number }>(`/documents/${id}/url`);

/** Permanent: removes the candidate, resume files, applications, notes and AI results. */
export const deleteCandidate = (id: string) => api<void>(`/candidates/${id}`, { method: "DELETE" });
