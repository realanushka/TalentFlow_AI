import { api } from "@/lib/api-client";
import type { CriteriaSuggestion, Job, JobCreate, JobListItem, JobStatus, JobUpdate } from "@/services/types";

export type JobFilters = { q?: string; status?: JobStatus | ""; includeArchived?: boolean };

export function listJobs(filters: JobFilters = {}) {
  const params = new URLSearchParams();
  if (filters.q) params.set("q", filters.q);
  if (filters.status) params.set("status", filters.status);
  if (filters.includeArchived) params.set("include_archived", "true");
  const qs = params.toString();
  return api<JobListItem[]>(`/jobs${qs ? `?${qs}` : ""}`);
}

export const getJob = (id: string) => api<Job>(`/jobs/${id}`);
export const createJob = (body: JobCreate) => api<Job>("/jobs", { method: "POST", body });
export const updateJob = (id: string, body: JobUpdate) =>
  api<Job>(`/jobs/${id}`, { method: "PATCH", body });
export const changeJobStatus = (id: string, status: JobStatus) =>
  api<Job>(`/jobs/${id}/status`, { method: "PATCH", body: { status } });
export const archiveJob = (id: string) => api<Job>(`/jobs/${id}/archive`, { method: "POST" });
export const restoreJob = (id: string) => api<Job>(`/jobs/${id}/restore`, { method: "POST" });

/** AI suggestions from pasted text (new-job form). Nothing is saved. */
export const suggestCriteria = (title: string, description: string) =>
  api<CriteriaSuggestion>("/jobs/criteria/extract", { method: "POST", body: { title, description } });
