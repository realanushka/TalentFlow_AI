import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("@/lib/supabase", () => ({
  getSupabase: () => ({
    auth: {
      getSession: async () => ({ data: { session: { access_token: "test-token" } } }),
    },
  }),
}));

import { api, ApiError, errorMessage, setActiveOrgHeader } from "@/lib/api-client";

const fetchMock = vi.fn();

beforeEach(() => {
  vi.stubGlobal("fetch", fetchMock);
  setActiveOrgHeader(null);
});
afterEach(() => {
  fetchMock.mockReset();
  vi.unstubAllGlobals();
});

async function apiError(promise: Promise<unknown>): Promise<ApiError> {
  try {
    await promise;
  } catch (e) {
    if (e instanceof ApiError) return e;
    throw e;
  }
  throw new Error("expected the request to fail");
}

function jsonResponse(status: number, body: unknown) {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

describe("api()", () => {
  it("sends the bearer token and the active organization", async () => {
    fetchMock.mockResolvedValue(jsonResponse(200, { ok: true }));
    setActiveOrgHeader("org-123");

    await api("/organizations/current");

    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("http://localhost:8000/api/v1/organizations/current");
    expect(init.headers.Authorization).toBe("Bearer test-token");
    expect(init.headers["X-Org-Id"]).toBe("org-123");
  });

  it("can opt out of the organization header", async () => {
    fetchMock.mockResolvedValue(jsonResponse(200, {}));
    setActiveOrgHeader("org-123");

    await api("/me", { orgId: null });

    expect(fetchMock.mock.calls[0][1].headers["X-Org-Id"]).toBeUndefined();
  });

  it("turns problem+json errors into ApiError with the stable code", async () => {
    fetchMock.mockResolvedValue(
      jsonResponse(403, { title: "Forbidden", status: 403, code: "permission_denied" }),
    );

    const error = await apiError(api("/organizations/current"));

    expect(error).toBeInstanceOf(ApiError);
    expect(error.status).toBe(403);
    expect(error.code).toBe("permission_denied");
  });

  it("names the rejected field instead of 'Request validation failed'", async () => {
    fetchMock.mockResolvedValue(
      new Response(
        JSON.stringify({
          status: 422,
          code: "validation_error",
          title: "Request validation failed",
          errors: [
            { loc: ["body", "required_skills", 2], msg: "String should have at most 100 characters", type: "string_too_long" },
            { loc: ["body"], msg: "Value error, minimum experience can't be more than maximum experience", type: "value_error" },
          ],
        }),
        { status: 422, headers: { "Content-Type": "application/problem+json" } },
      ),
    );
    const err = await apiError(api("/jobs", { method: "POST", body: {} }));
    expect(errorMessage(err)).toBe(
      "Please check: Required skills (item 3): string should have at most 100 characters; " +
        "Minimum experience can't be more than maximum experience.",
    );
  });

  it("reports network failures clearly", async () => {
    fetchMock.mockRejectedValue(new TypeError("Failed to fetch"));

    const error = await apiError(api("/me"));

    expect(error.code).toBe("network_error");
  });

  it("returns undefined for 204 No Content", async () => {
    fetchMock.mockResolvedValue(new Response(null, { status: 204 }));
    await expect(api("/organizations/members/x", { method: "DELETE" })).resolves.toBeUndefined();
  });
});
