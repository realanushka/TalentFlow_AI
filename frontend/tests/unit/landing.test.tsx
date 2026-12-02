import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import LandingPage from "@/app/(marketing)/page";

describe("LandingPage", () => {
  it("has a clear headline and sign-in / sign-up links", () => {
    render(<LandingPage />);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(/Recruit smarter/);
    expect(screen.getByRole("link", { name: "Sign in" })).toHaveAttribute("href", "/login");
    for (const link of screen.getAllByRole("link", { name: /free account|Join the beta/ })) {
      expect(link).toHaveAttribute("href", "/signup");
    }
  });

  it("has every required section", () => {
    render(<LandingPage />);
    for (const name of ["What it does", "How it works", "Responsible by design", "Privacy and security", "Join the free beta", "Questions"]) {
      expect(screen.getByRole("heading", { level: 2, name })).toBeInTheDocument();
    }
  });

  it("states that AI never decides", () => {
    render(<LandingPage />);
    expect(screen.getByText(/Nothing is rejected automatically/)).toBeInTheDocument();
  });
});
