import { describe, expect, it } from "vitest";

import { JOB_STATUS_NEXT, allowedNextStages } from "@/lib/constants";

// These mirror backend services/pipeline/transitions.py and services/jobs/service.py.
describe("allowedNextStages", () => {
  it("hired is final", () => {
    expect(allowedNextStages("hired")).toEqual([]);
  });

  it("closed applications can only be re-opened to an active stage", () => {
    expect(allowedNextStages("rejected")).toEqual(["applied", "screening", "shortlisted", "interview", "offer"]);
  });

  it("active stages can go anywhere except where they already are", () => {
    const next = allowedNextStages("screening");
    expect(next).not.toContain("screening");
    expect(next).toEqual(expect.arrayContaining(["applied", "offer", "hired", "rejected", "withdrawn"]));
  });
});

describe("JOB_STATUS_NEXT", () => {
  it("draft can't be paused, closed can be re-opened", () => {
    expect(JOB_STATUS_NEXT.draft).not.toContain("paused");
    expect(JOB_STATUS_NEXT.closed).toEqual(["open"]);
  });
});
