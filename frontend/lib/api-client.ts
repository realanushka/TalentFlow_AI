// Fetch wrapper for the FastAPI backend: attaches the Supabase JWT and the active X-Org-Id.
import { env } from "@/lib/env";
import { getSupabase } from "@/lib/supabase";

/** Error thrown for every non-2xx response. Mirrors the backend's problem+json body. */
/** One field the server rejected (422): where it is and why. Never the submitted value. */
export type FieldError = { loc: (string | number)[]; msg: string };

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    public title: string,
    public detail?: string,
    public fieldErrors: FieldError[] = [],
  ) {
    super(detail ?? title);
    this.name = "ApiError";
  }
}

let activeOrgId: string | null = null;

/** Set by OrgProvider. Every request after this carries X-Org-Id. */
export function setActiveOrgHeader(orgId: string | null): void {
  activeOrgId = orgId;
}

type RequestOptions = {
  method?: "GET" | "POST" | "PATCH" | "PUT" | "DELETE";
  body?: unknown;
  /** Override (or disable with null) the active organization for this call. */
  orgId?: string | null;
  signal?: AbortSignal;
};

async function send<T>(
  path: string,
  init: { method: string; body?: BodyInit; contentType?: string; orgId?: string | null; signal?: AbortSignal },
): Promise<T> {
  const orgId = init.orgId === undefined ? activeOrgId : init.orgId;
  const { data } = await getSupabase().auth.getSession();
  const headers: Record<string, string> = { Accept: "application/json" };
  if (data.session) headers.Authorization = `Bearer ${data.session.access_token}`;
  if (orgId) headers["X-Org-Id"] = orgId;
  if (init.contentType) headers["Content-Type"] = init.contentType;

  let response: Response;
  try {
    response = await fetch(`${env.apiUrl}/api/v1${path}`, {
      method: init.method,
      headers,
      body: init.body,
      signal: init.signal,
    });
  } catch {
    throw new ApiError(0, "network_error", "Cannot reach the server", "Check your connection and try again.");
  }

  if (response.status === 204) return undefined as T;

  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(
      response.status,
      payload?.code ?? "unknown_error",
      payload?.title ?? response.statusText,
      payload?.detail,
      Array.isArray(payload?.errors) ? payload.errors : [],
    );
  }
  return payload as T;
}

/** JSON request. */
export function api<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, orgId, signal } = options;
  return send<T>(path, {
    method,
    orgId,
    signal,
    body: body === undefined ? undefined : JSON.stringify(body),
    contentType: body === undefined ? undefined : "application/json",
  });
}

/** Multipart upload. No Content-Type: the browser sets the multipart boundary itself. */
export function apiUpload<T>(path: string, form: FormData): Promise<T> {
  return send<T>(path, { method: "POST", body: form });
}

/** A readable message for any error thrown by `api()` or Supabase. */
// Friendly names for request fields, used in "Please check: …" messages.
const FIELD_LABELS: Record<string, string> = {
  title: "Job title",
  department: "Department",
  location: "Location",
  employment_type: "Type",
  experience_min: "Minimum experience",
  experience_max: "Maximum experience",
  description: "Description",
  required_skills: "Required skills",
  preferred_skills: "Preferred skills",
  full_name: "Full name",
  email: "Email",
  phone: "Phone",
  headline: "Current title",
  total_experience_years: "Experience (years)",
  skills: "Skills",
  name: "Name",
  role: "Role",
  retention_days: "Retention period",
  content: "Note",
  reason: "Reason",
  competency: "Competency",
  question: "Question",
  follow_ups: "Follow-ups",
  message: "Message",
  rating: "Rating",
  category: "Category",
  file: "File",
};

function describeFieldError(error: FieldError): string {
  const path = error.loc.filter((part) => part !== "body" && part !== "query" && part !== "path");
  const field = path.find((part): part is string => typeof part === "string");
  const index = path.find((part): part is number => typeof part === "number");
  const label = field ? (FIELD_LABELS[field] ?? field.replace(/_/g, " ")) : "";
  const where = label && index !== undefined ? `${label} (item ${index + 1})` : label;
  let msg = error.msg.replace(/^Value error, /, "");
  msg = msg.charAt(0).toUpperCase() + msg.slice(1);
  return where ? `${where}: ${msg.charAt(0).toLowerCase()}${msg.slice(1)}` : msg;
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.fieldErrors.length) {
      return `Please check: ${error.fieldErrors.slice(0, 4).map(describeFieldError).join("; ")}.`;
    }
    return error.detail ?? error.title;
  }
  if (error instanceof Error) return error.message;
  return "Something went wrong";
}
