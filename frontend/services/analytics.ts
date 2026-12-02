import { api } from "@/lib/api-client";
import type { AnalyticsOverview } from "@/services/types";

export const getAnalyticsOverview = () => api<AnalyticsOverview>("/analytics/overview");
