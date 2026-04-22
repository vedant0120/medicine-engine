import { test, expect } from "@playwright/test";

test("home page loads with search bar", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Compare Medicine Prices")).toBeVisible();
  await expect(page.getByPlaceholder("Search medicines")).toBeVisible();
});

test("popular drug chips link to search", async ({ page }) => {
  await page.goto("/");
  const chip = page.getByRole("link", { name: "Paracetamol" });
  await expect(chip).toBeVisible();
  await chip.click();
  await expect(page).toHaveURL(/\/search\?q=Paracetamol/);
});

test("search page shows no results message for empty query", async ({ page }) => {
  await page.goto("/search");
  // No query param — should not show results
  await expect(page.getByText("Showing")).not.toBeVisible();
});

test("search page renders with query param", async ({ page }) => {
  // Mock the API to avoid needing a running backend
  await page.route("**/api/v1/search**", (route) =>
    route.fulfill({
      json: {
        results: [
          {
            id: "test-123",
            canonical_name: "Paracetamol 500mg",
            brand_name: "Crocin",
            salt_composition: "Paracetamol",
            dosage_form: "tablet",
            strength: "500mg",
            manufacturer: "GSK",
            is_generic: false,
            dpco_scheduled: true,
            lowest_price: 12.5,
            highlight: null,
          },
        ],
        total: 1,
        page: 1,
        facets: null,
      },
    })
  );

  await page.goto("/search?q=paracetamol");
  await expect(page.getByText("Paracetamol 500mg")).toBeVisible();
  await expect(page.getByText("DPCO")).toBeVisible();
  await expect(page.getByText("₹12.5")).toBeVisible();
});

test("drug card links to drug detail page", async ({ page }) => {
  await page.route("**/api/v1/search**", (route) =>
    route.fulfill({
      json: {
        results: [
          {
            id: "abc-123",
            canonical_name: "Metformin 500mg",
            brand_name: null,
            salt_composition: "Metformin",
            dosage_form: "tablet",
            strength: "500mg",
            manufacturer: null,
            is_generic: true,
            dpco_scheduled: false,
            lowest_price: null,
            highlight: null,
          },
        ],
        total: 1,
        page: 1,
        facets: null,
      },
    })
  );

  await page.goto("/search?q=metformin");
  await page.getByText("Metformin 500mg").click();
  await expect(page).toHaveURL(/\/drug\/abc-123/);
});
