import { api } from "@/lib/api-client";
import type { InterviewKit, InterviewQuestion, QuestionCreate, QuestionUpdate } from "@/services/types";

const base = (applicationId: string) => `/applications/${applicationId}/interview-questions`;

export const getKit = (applicationId: string) => api<InterviewKit>(base(applicationId));
/** AI drafts. Replaces earlier untouched drafts; approved and edited questions are kept. */
export const generateKit = (applicationId: string) => api<InterviewKit>(base(applicationId), { method: "POST" });
export const addQuestion = (applicationId: string, body: QuestionCreate) =>
  api<InterviewQuestion>(`${base(applicationId)}/custom`, { method: "POST", body });
export const updateQuestion = (id: string, body: QuestionUpdate) =>
  api<InterviewQuestion>(`/interview-questions/${id}`, { method: "PATCH", body });
export const approveQuestion = (id: string, approved: boolean) =>
  api<InterviewQuestion>(`/interview-questions/${id}/approve`, { method: "POST", body: { approved } });
export const deleteQuestion = (id: string) => api<void>(`/interview-questions/${id}`, { method: "DELETE" });
