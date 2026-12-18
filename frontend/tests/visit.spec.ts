import { test, expect } from "@playwright/test";
test("Private-device sync, capture, conflict, review, analytics", async ({
  page,
  context,
}) => {
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  const click = async (name: string) => {
    await button(name).click();
    await expect(page.getByLabel("Working", { exact: true })).toHaveCount(0, {
      timeout: 20000,
    });
  };
  const field = async (name: string) => {
    await page.locator("button.field").filter({ hasText: name }).click();
  };
  async function login(role: string) {
    await page.goto("/");
    await page.getByLabel("Account", { exact: true }).fill(role);
    await page.locator("input[type=password]").fill(process.env.DEMO_PASSWORD!);
    await click("Open workspace");
    await expect(button("Open visit")).toBeVisible();
  }
  const file = async (name: string) => {
    await page
      .locator("input[type=file]")
      .setInputFiles("../data/synthetic_samples/" + name);
    await expect(
      page.getByText("CAPTURE / Synced", { exact: true }),
    ).toBeVisible({ timeout: 30000 });
    await expect(page.getByLabel("Working", { exact: true })).toHaveCount(0);
  };
  await login("worker");
  await page.getByRole("checkbox").click();
  await expect(page.getByRole("checkbox")).toBeChecked();
  await click("Open visit");
  await page.evaluate(async()=>{await navigator.serviceWorker.ready})
  await context.setOffline(true);
  await page.reload();
  await click("Open visit");
  await expect(page.getByText(/Offline •/)).toBeVisible();
  await page.getByPlaceholder("Enter observation").fill("SI-01");
  await click("Save observation");
  await expect(page.getByText(/Pending • site/)).toBeVisible();
  await context.setOffline(false);
  await expect(page.getByText("SI-01", { exact: true }).first()).toBeVisible({
    timeout: 15000,
  });
  await field("Equipment serial");
  await file("english.wav");
  await expect(button("Confirm A102")).toBeVisible();
  await click("Confirm A102");
  await field("Nameplate");
  await file("A120.png");
  await expect(
    page.getByText("Conflict", { exact: true }).first(),
  ).toBeVisible();
  await page.screenshot({ path: "../docs/worker.png" });
  await file("A102.png");
  await click("Confirm A102");
  await field("Work order");
  await file("order.pdf");
  await click("Confirm A102");
  await field("Site overview");
  await file("SITE.png");
  await field("Panel count");
  await page.getByPlaceholder("Enter observation").fill("5 panels");
  await click("Save observation");
  await click("Submit for review");
  await click("Sign out");
  await login("supervisor");
  await click("Open visit");
  await click("Accept documentation");
  await expect(page.getByText(/Accepted .*100%/)).toBeVisible();
  await page.screenshot({ path: "../docs/review.png" });
  await click("Sign out");
  await login("admin");
  await click("Operations");
  await click("Business");
  await expect(page.getByText("₹13,95,000")).toBeVisible();
  await click("Manage");
  await expect(button("Assign")).toBeVisible();
});
