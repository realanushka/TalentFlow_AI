import path from "node:path";

import { expect, test } from "@playwright/test";

/**
 * Golden path (acceptance tests A1, A4, A5, A6, A7, A8, A11):
 * sign in → organization → create job → upload a resume → profile with evidence →
 * match explanation → move the stage → see it on the board.
 * Uses a synthetic resume (fictional person) and a unique job title per run.
 */
const EMAIL = process.env.E2E_EMAIL;
const PASSWORD = process.env.E2E_PASSWORD;
const RESUME = path.resolve(__dirname, "../../../scripts/labeled_data/pdfs/r07.pdf"); // Hannah Fischer

test.skip(!EMAIL || !PASSWORD, "Set E2E_EMAIL and E2E_PASSWORD (a verified test account) to run.");

test("recruiter golden path", async ({ page }) => {
  const jobTitle = `E2E Backend Engineer ${Date.now()}`;

  await test.step("sign in (A1)", async () => {
    await page.goto("/login");
    await page.getByLabel("Email").fill(EMAIL!);
    await page.getByLabel("Password").fill(PASSWORD!);
    await page.getByRole("button", { name: "Sign in" }).click();
    await page.waitForURL(/\/(dashboard|onboarding)/);
    if (page.url().includes("/onboarding")) {
      await page.getByLabel("Organization name").fill("E2E Test Recruiting");
      await page.getByRole("button", { name: "Create organization" }).click();
      await page.waitForURL(/\/dashboard/);
    }
  });

  await test.step("create and open a job (A4)", async () => {
    await page.goto("/jobs/new");
    await page.getByLabel("Job title").fill(jobTitle);
    await page.getByLabel("Description").fill(
      "Build REST APIs in Python with FastAPI and PostgreSQL, shipped with Docker. Nice to have: Redis.",
    );
    const required = page.getByLabel("Required skills");
    for (const skill of ["Python", "PostgreSQL", "Docker"]) {
      await required.fill(skill);
      await required.press("Enter");
    }
    await page.getByRole("button", { name: "Create job" }).click();
    await expect(page.getByRole("heading", { name: jobTitle })).toBeVisible();
    await page.getByRole("button", { name: "Open", exact: true }).click();
  });

  await test.step("upload a resume (A5) and wait for AI parsing (A6)", async () => {
    await page.getByRole("link", { name: "Upload resumes" }).click();
    await page.getByLabel("Choose resume PDFs").setInputFiles(RESUME);
    await page.getByRole("link", { name: "View candidate" }).click({ timeout: 120_000 });
    await expect(page.getByRole("heading", { name: "Hannah Fischer" })).toBeVisible({ timeout: 120_000 });
    await expect(page.getByText("Evidence").first()).toBeVisible();
  });

  await test.step("review the AI match explanation (A7)", async () => {
    await page.getByRole("link", { name: /AI match and interview kit/ }).click();
    await expect(page.getByText(/evidence$/).first()).toBeVisible({ timeout: 60_000 }); // band label
    await expect(page.getByText("Assistance signal.")).toBeVisible();
    await expect(page.getByRole("heading", { name: "How the score is made up" })).toBeVisible();
  });

  await test.step("move the stage (A8) and see it on the board", async () => {
    await page.getByLabel("Stage").selectOption("screening");
    await expect(page.getByLabel("Stage")).toHaveValue("screening");
    await page.goto("/pipeline");
    const column = page.getByRole("region", { name: "Screening column" });
    await expect(column.getByText("Hannah Fischer").first()).toBeVisible();
  });
});

test("errors are visible and recoverable (A11)", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Email").fill(EMAIL!);
  await page.getByLabel("Password").fill(PASSWORD!);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL(/\/(dashboard|onboarding)/);
  await page.goto("/candidates/00000000-0000-0000-0000-000000000000");
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(page.getByRole("button", { name: "Try again" })).toBeVisible();
});
