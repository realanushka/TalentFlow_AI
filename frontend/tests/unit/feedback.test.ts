import { describe, expect, it } from "vitest";

import { routeTemplate } from "@/lib/legal";

describe("routeTemplate", () => {
  it("replaces record ids so feedback never carries identifiers", () => {
    expect(routeTemplate("/candidates/3f1c2a9e-1b2c-4d5e-8f90-123456789abc")).toBe("/candidates/[id]");
    expect(routeTemplate("/jobs/3F1C2A9E-1B2C-4D5E-8F90-123456789ABC/upload")).toBe("/jobs/[id]/upload");
  });

  it("keeps ordinary paths", () => {
    expect(routeTemplate("/pipeline")).toBe("/pipeline");
  });
});
