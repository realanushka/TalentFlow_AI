import { fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it } from "vitest";

import { SkillInput } from "@/components/jobs/skill-input";
import { ProcessingStatus } from "@/components/candidates/processing-status";

function Harness({ initial = [] as string[] }) {
  const [skills, setSkills] = useState(initial);
  return (
    <>
      <SkillInput id="skills" value={skills} onChange={setSkills} />
      <output data-testid="value">{skills.join("|")}</output>
    </>
  );
}

describe("SkillInput", () => {
  it("adds on Enter, trims, and ignores case-insensitive duplicates", () => {
    render(<Harness />);
    const input = screen.getByRole("textbox");
    fireEvent.change(input, { target: { value: "  React   Native " } });
    fireEvent.keyDown(input, { key: "Enter" });
    fireEvent.change(input, { target: { value: "react native" } });
    fireEvent.keyDown(input, { key: "Enter" });
    expect(screen.getByTestId("value").textContent).toBe("React Native");
  });

  it("removes with the × button and with Backspace on an empty input", () => {
    render(<Harness initial={["Python", "SQL", "Docker"]} />);
    fireEvent.click(screen.getByRole("button", { name: "Remove SQL" }));
    expect(screen.getByTestId("value").textContent).toBe("Python|Docker");
    fireEvent.keyDown(screen.getByRole("textbox"), { key: "Backspace" });
    expect(screen.getByTestId("value").textContent).toBe("Python");
  });
});

describe("ProcessingStatus", () => {
  it("explains a scanned-PDF failure in plain language", () => {
    render(<ProcessingStatus status="failed" errorCode="no_text_layer" />);
    expect(screen.getByText("Failed")).toBeInTheDocument();
    expect(screen.getByText(/scanned PDF/)).toBeInTheDocument();
  });
});
