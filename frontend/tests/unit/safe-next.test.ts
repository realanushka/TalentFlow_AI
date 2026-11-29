import { describe, expect, it } from "vitest";

import { safeNext } from "@/lib/supabase";

describe("safeNext (open-redirect guard)", () => {
  it.each([
    ["/dashboard", "/dashboard"],
    ["/invite/abc123", "/invite/abc123"],
    ["https://evil.example.com", "/dashboard"],
    ["//evil.example.com", "/dashboard"],
    ["javascript:alert(1)", "/dashboard"],
    ["", "/dashboard"],
    [null, "/dashboard"],
  ])("%s -> %s", (input, expected) => {
    expect(safeNext(input)).toBe(expected);
  });
});
