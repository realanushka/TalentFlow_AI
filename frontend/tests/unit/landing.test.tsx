import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import LandingPage from "@/app/(marketing)/page";

describe("LandingPage", () => {
  it("shows the product name and a sign-in link", () => {
    render(<LandingPage />);
    expect(screen.getByRole("heading", { name: "TalentFlow AI" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Sign in" })).toHaveAttribute("href", "/login");
  });
});
