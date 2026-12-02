import { api } from "@/lib/api-client";
import type {
  Application,
  Board,
  Note,
  NotificationList,
  PipelineStage,
  StageHistoryItem,
} from "@/services/types";

export const createApplication = (jobId: string, candidateId: string) =>
  api<Application>("/applications", { method: "POST", body: { job_id: jobId, candidate_id: candidateId } });

export function listApplications(filters: { jobId?: string; candidateId?: string; stage?: PipelineStage } = {}) {
  const params = new URLSearchParams();
  if (filters.jobId) params.set("job_id", filters.jobId);
  if (filters.candidateId) params.set("candidate_id", filters.candidateId);
  if (filters.stage) params.set("stage", filters.stage);
  const qs = params.toString();
  return api<Application[]>(`/applications${qs ? `?${qs}` : ""}`);
}

export const moveStage = (
  id: string,
  body: { to_stage: PipelineStage; expected_stage: PipelineStage; reason?: string | null },
) => api<Application>(`/applications/${id}/stage`, { method: "PATCH", body });

export const getHistory = (id: string) => api<StageHistoryItem[]>(`/applications/${id}/history`);

export const getBoard = (jobId?: string) =>
  api<Board>(`/pipeline/board${jobId ? `?job_id=${jobId}` : ""}`);

export const listNotes = (applicationId: string) => api<Note[]>(`/applications/${applicationId}/notes`);
export const addNote = (applicationId: string, content: string) =>
  api<Note>(`/applications/${applicationId}/notes`, { method: "POST", body: { content } });
export const updateNote = (id: string, content: string) =>
  api<Note>(`/notes/${id}`, { method: "PATCH", body: { content } });
export const deleteNote = (id: string) => api<void>(`/notes/${id}`, { method: "DELETE" });

export const listNotifications = () => api<NotificationList>("/notifications");
export const markNotificationRead = (id: string) =>
  api<void>(`/notifications/${id}/read`, { method: "POST" });
export const markAllNotificationsRead = () => api<void>("/notifications/read-all", { method: "POST" });
