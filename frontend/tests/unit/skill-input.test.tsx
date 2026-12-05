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

describe("SkillInput limits (same as the API)", () => {
  it("splits a pasted list into separate skills", () => {
    render(<Harness />);
    fireEvent.paste(screen.getByRole("textbox"), { clipboardData: { getData: () => "Python, SQL; Docker" } });
    expect(screen.getByTestId("value").textContent).toBe("Python|SQL|Docker");
  });

  it("rejects a skill longer than 100 characters with a clear message", () => {
    render(<Harness initial={["Python"]} />);
    const input = screen.getByRole("textbox");
    fireEvent.change(input, { target: { value: "Experience building scalable REST APIs ".repeat(3) } });
    fireEvent.keyDown(input, { key: "Enter" });
    expect(screen.getByTestId("value").textContent).toBe("Python");
    expect(screen.getByRole("alert")).toHaveTextContent(/too long/);
  });

  it("stops at 50 skills", () => {
    render(<Harness initial={Array.from({ length: 50 }, (_, i) => `skill${i}`)} />);
    const input = screen.getByRole("textbox");
    fireEvent.change(input, { target: { value: "one more" } });
    fireEvent.keyDown(input, { key: "Enter" });
    expect(screen.getByTestId("value").textContent?.split("|")).toHaveLength(50);
    expect(screen.getByRole("alert")).toHaveTextContent(/At most 50/);
  });
});

describe("ProcessingStatus", () => {
  it("explains a scanned-PDF failure in plain language", () => {
    render(<ProcessingStatus status="failed" errorCode="no_text_layer" />);
    expect(screen.getByText("Failed")).toBeInTheDocument();
    expect(screen.getByText(/scanned PDF/)).toBeInTheDocument();
  });
});
