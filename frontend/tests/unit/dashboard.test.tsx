import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import DashboardPage from "@/app/(app)/dashboard/page";

const state = vi.hoisted(() => ({
  role: "owner",
  jobs: [] as unknown[],
  candidates: [] as unknown[],
  members: [{}] as unknown[],
}));

vi.mock("@/lib/org-context", () => ({
  useOrg: () => ({ activeOrg: { organization_id: "o1", organization_name: "Acme Recruiting", role: state.role } }),
}));
vi.mock("@/hooks/use-permissions", () => ({
  usePermissions: () => ({ can: (p: string) => state.role !== "viewer" || !p.endsWith(":write") }),
}));
vi.mock("@/services/analytics", () => ({
  getAnalyticsOverview: async () => ({
    metrics: [
      { key: "open_jobs", label: "Open jobs", unit: "count", definition: "d", value: state.jobs.length, sample_size: null, insufficient_data: false },
      { key: "applicants", label: "Applicants in pipeline", unit: "count", definition: "d", value: 3, sample_size: null, insufficient_data: false },
      { key: "active_applicants", label: "Active applicants", unit: "count", definition: "d", value: 2, sample_size: null, insufficient_data: false },
      { key: "hires", label: "Hires", unit: "count", definition: "d", value: 1, sample_size: null, insufficient_data: false },
      { key: "interview_to_offer", label: "Interview → offer", unit: "percent", definition: "d", value: null, sample_size: 2, insufficient_data: true },
    ],
    by_stage: [
      { stage: "applied", count: 2 },
      { stage: "hired", count: 1 },
      { stage: "rejected", count: 0 },
    ],
    per_job: [],
    time_in_stage: [],
    time_in_stage_definition: "",
    min_sample_size: 5,
  }),
}));
vi.mock("@/services/jobs", () => ({ listJobs: async () => state.jobs }));
vi.mock("@/services/candidates", () => ({ listCandidates: async () => state.candidates }));
vi.mock("@/services/organizations", () => ({ listMembers: async () => state.members }));

function renderPage(ui: ReactNode) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

beforeEach(() => {
  state.role = "owner";
  state.jobs = [];
  state.candidates = [];
  state.members = [{}];
});

describe("Dashboard", () => {
  it("guides a new organization with a getting-started checklist", async () => {
    renderPage(<DashboardPage />);
    expect(screen.getByRole("heading", { level: 1, name: "Acme Recruiting" })).toBeInTheDocument();
    expect(await screen.findByText("Getting started")).toBeInTheDocument();
    expect(screen.getByText("0 of 4 done")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Create your first job/ })).toHaveAttribute("href", "/jobs/new");
    expect(screen.queryByText(/arrive over the next weeks/)).not.toBeInTheDocument(); // old placeholder gone
  });

  it("shows real numbers, the pipeline, open jobs and recent candidates", async () => {
    state.jobs = [{ id: "j1", title: "Backend Engineer", status: "open", applicant_count: 3 }];
    state.candidates = [
      { id: "c1", display_name: "Priya Raman", created_at: new Date().toISOString(), latest_document: { status: "parsed", error_code: null } },
    ];
    state.members = [{}, {}];
    renderPage(<DashboardPage />);
    expect(await screen.findByText("Hires")).toBeInTheDocument();
    expect(screen.getByText("Not enough data yet")).toBeInTheDocument(); // small samples are not shown as numbers
    expect(await screen.findByRole("link", { name: /Backend Engineer.*3 applicants/ })).toHaveAttribute("href", "/jobs/j1");
    expect(screen.getByRole("link", { name: /Priya Raman/ })).toHaveAttribute("href", "/candidates/c1");
    expect(screen.getByRole("rowheader", { name: "Applied" })).toBeInTheDocument();
    expect(screen.queryByRole("rowheader", { name: "Rejected" })).not.toBeInTheDocument(); // empty stages hidden
    expect(screen.queryByText("Getting started")).not.toBeInTheDocument(); // everything done
  });

  it("hides create actions and the checklist from viewers", async () => {
    state.role = "viewer";
    renderPage(<DashboardPage />);
    await screen.findByText("Hires");
    expect(screen.queryByRole("link", { name: /New job/ })).not.toBeInTheDocument();
    expect(screen.queryByText("Getting started")).not.toBeInTheDocument();
  });
});
