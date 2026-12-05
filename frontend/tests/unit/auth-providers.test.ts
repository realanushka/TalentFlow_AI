import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { loadProviders, oauthErrorMessage, resetProvidersCache } from "@/lib/auth-providers";

const fetchMock = vi.fn();

beforeEach(() => {
  resetProvidersCache();
  vi.stubGlobal("fetch", fetchMock);
});
afterEach(() => {
  fetchMock.mockReset();
  vi.unstubAllGlobals();
});

describe("sign-in providers", () => {
  it("reads which providers Supabase has enabled", async () => {
    fetchMock.mockResolvedValue(new Response(JSON.stringify({ external: { email: true, google: false } })));
    expect(await loadProviders()).toEqual({ email: true, google: false });
    expect(String(fetchMock.mock.calls[0][0])).toMatch(/\/auth\/v1\/settings$/);
  });

  it("treats an unreachable Supabase as 'nothing enabled' (hides the Google button)", async () => {
    fetchMock.mockRejectedValue(new TypeError("network"));
    expect(await loadProviders()).toEqual({});
  });

  it("turns Supabase's raw error into plain language", () => {
    expect(oauthErrorMessage("Unsupported provider: provider is not enabled")).toMatch(/Google sign-in isn't set up yet/);
    expect(oauthErrorMessage("Something else")).toBe("Something else");
  });
});
