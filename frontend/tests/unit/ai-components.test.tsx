import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ExtractedField } from "@/components/candidates/extracted-field";
import { ComponentBars } from "@/components/matching/component-bars";
import { ScoreBand } from "@/components/matching/score-band";

describe("ScoreBand", () => {
  it("shows the band label with the score", () => {
    render(<ScoreBand score={82} band="strong" />);
    expect(screen.getByText("82")).toBeInTheDocument();
    expect(screen.getByText("Strong evidence")).toBeInTheDocument();
  });

  it("hides the number when there is not enough information", () => {
    render(<ScoreBand score={90} band="insufficient" />);
    expect(screen.queryByText("90")).not.toBeInTheDocument();
    expect(screen.getByText("Not enough information")).toBeInTheDocument();
  });

  it("renders nothing before a match exists", () => {
    const { container } = render(<ScoreBand score={null} band={null} size="sm" />);
    expect(container).toBeEmptyDOMElement();
  });
});

describe("ComponentBars", () => {
  it("says 'not measured' instead of showing zero", () => {
    render(
      <ComponentBars
        components={[
          { key: "required_skills", label: "Required skills", score: 0.5, weight: 0.4, detail: { matched: 1, total: 2 } },
          { key: "semantic", label: "Semantic similarity", score: null, weight: 0.2, detail: {} },
        ]}
      />,
    );
    expect(screen.getByRole("meter", { name: "Required skills" })).toHaveAttribute("aria-valuenow", "50");
    expect(screen.getByRole("meter", { name: "Semantic similarity" })).toHaveAttribute("aria-valuetext", "not measured");
    expect(screen.getByText("1 of 2 found")).toBeInTheDocument();
  });
});

describe("ExtractedField", () => {
  it("shows AI confidence and the verbatim evidence", () => {
    render(
      <dl>
        <ExtractedField label="Email" value="jo@example.com" origin={{ source: "extracted", confidence: "high", evidence: "jo@example.com", flagged: false }} />
      </dl>,
    );
    expect(screen.getByText(/AI · high/)).toBeInTheDocument();
    expect(screen.getByText("“jo@example.com”")).toBeInTheDocument();
  });

  it("warns when the evidence was not found in the resume", () => {
    render(
      <dl>
        <ExtractedField label="Phone" value="+1 555" origin={{ source: "extracted", confidence: "low", evidence: "x", flagged: true }} />
      </dl>,
    );
    expect(screen.getByText("Unverified")).toBeInTheDocument();
    expect(screen.getByText(/not found in the resume/)).toBeInTheDocument();
  });

  it("marks recruiter corrections as verified", () => {
    render(
      <dl>
        <ExtractedField label="Title" value="Staff Engineer" origin={{ source: "recruiter" }} />
      </dl>,
    );
    expect(screen.getByText("Verified")).toBeInTheDocument();
    expect(screen.queryByText("Evidence")).not.toBeInTheDocument();
  });
});
