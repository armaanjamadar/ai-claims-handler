import { expect, test } from "@playwright/test";

test("the queue lists every claim with its state", async ({ page }) => {
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Claims queue" }),
  ).toBeVisible();
  await expect(page.getByText("25 claims")).toBeVisible();
  await expect(
    page.getByRole("columnheader", { name: "Decision" }),
  ).toBeVisible();
  await expect(
    page.getByRole("columnheader", { name: "Payout" }),
  ).toBeVisible();
  const rows = page.locator(".queue-table tbody tr");
  await expect(rows).toHaveCount(25);
  await expect(rows.first()).toContainText("CLM-1001");
  await expect(rows.first()).toContainText("Maya Patel");
  await expect(rows.first()).toContainText("24/06/2026");
  await expect(rows.first()).toContainText("$420.00");
  await expect(rows.first().locator(".badge")).toHaveText("Waiting");
  await expect(rows.first().locator("td").nth(6)).toHaveText("—");
  await expect(rows.first().locator("td").nth(7)).toHaveText("—");
});

test("a claim shows its story, items, documents, policy and history", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "CLM-1001" }).click();
  await expect(
    page.getByRole("heading", { name: "CLM-1001", exact: true }),
  ).toBeVisible();
  await expect(page.getByText("Customer's story")).toBeVisible();
  await expect(
    page.getByText("My flight home from Rome on June 18 was canceled"),
  ).toBeVisible();
  await expect(page.getByText("Items claimed")).toBeVisible();
  await expect(page.getByText("Airport hotel, one night")).toBeVisible();
  await expect(page.getByText("Documents")).toBeVisible();
  await expect(
    page.getByText("Meridian Air cancellation notice"),
  ).toBeVisible();
  await expect(page.getByText("Policy and plan")).toBeVisible();
  await expect(page.getByText("UnderCover Premium")).toBeVisible();
  await expect(page.getByText("Customer and claim history")).toBeVisible();
  await expect(page.getByText("CLM-0412")).toBeVisible();
});

test("the agent instructions are shown read only", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Agent instructions" }).click();
  await expect(
    page.getByRole("heading", { name: "Agent instructions" }),
  ).toBeVisible();
  await expect(page.locator(".instructions")).toContainText(
    "# UnderCover Agent instructions",
  );
  await expect(page.locator(".instructions")).toContainText(
    "Read the claim in full",
  );
  await expect(
    page.locator("input, textarea, select, [contenteditable]"),
  ).toHaveCount(0);
  await expect(page.getByRole("button", { name: /save|edit/i })).toHaveCount(0);
});

test("a handler signs off and pays an over-limit approval", async ({
  page,
  request,
}) => {
  const decision = await request.post("/api/claims/CLM-1003/decision", {
    data: {
      decision: "approve",
      payout: 1250,
      calculation: "Approved at 1250.",
      reason: "The loss is covered under the policy wording.",
      policy_section: "Section 5. Baggage and Personal Effects",
    },
  });
  expect(decision.status()).toBe(200);

  await page.goto("/");
  const row = page
    .locator(".queue-table tbody tr")
    .filter({ hasText: "CLM-1003" });
  await expect(row).toContainText("Approve");
  await expect(row.locator(".decision")).toHaveText("Approve");
  await expect(row.locator(".decision")).toHaveClass(/decision-approve/);
  await expect(row).toContainText("$1,250.00");
  await page.getByRole("button", { name: "CLM-1003" }).click();
  await expect(page.locator(".claim-heading .badge")).toHaveText(
    "Waiting for sign-off",
  );
  await expect(
    page.getByText("Payment pending: waiting for a handler's sign-off"),
  ).toBeVisible();
  await expect(page.getByRole("button", { name: "Sign off" })).toBeVisible();

  const refused = await request.post("/api/claims/CLM-1003/pay", {
    data: { amount: 1250 },
  });
  expect(refused.status()).toBe(409);
  const before = (await (await request.get("/api/claims/CLM-1003")).json()) as {
    payment: unknown;
  };
  expect(before.payment).toBeNull();

  await page.getByRole("button", { name: "Sign off" }).click();
  await expect(page.getByText(/Paid \$1,250\.00 on/)).toBeVisible();
  await expect(page.locator(".claim-heading .badge")).toHaveText("Decided");
  await expect(page.getByRole("button", { name: "Sign off" })).toHaveCount(0);

  const after = (await (await request.get("/api/claims/CLM-1003")).json()) as {
    status: string;
    payment: { amount: number } | null;
  };
  expect(after.status).toBe("decided");
  expect(after.payment?.amount).toBe(1250);
});
