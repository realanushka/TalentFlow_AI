import { api } from "@/lib/api-client";
import type { FeedbackCreate } from "@/services/types";

export const sendFeedback = (body: FeedbackCreate) =>
  api<{ id: string; created_at: string }>("/feedback", { method: "POST", body });
