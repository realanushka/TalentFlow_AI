// Fetch wrapper for the FastAPI backend: attaches the Supabase JWT and the active X-Org-Id.
import { env } from "@/lib/env";
import { getSupabase } from "@/lib/supabase";

/** Error thrown for every non-2xx response. Mirrors the backend's problem+json body. */
export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    public title: string,
    public detail?: string,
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
export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.detail ?? error.title;
  if (error instanceof Error) return error.message;
  return "Something went wrong";
}
