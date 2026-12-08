import { test, expect, type Page } from "@playwright/test"

// Each test run uses a unique email so tests don't conflict with existing DB rows.
const uid = () => Date.now().toString(36)

async function signUp(page: Page, email: string, password = "testpass123") {
  await page.goto("/signup")
  await page.fill('input[type="text"]', "Test User")
  await page.fill('input[type="email"]', email)
  await page.fill('input[type="password"]', password)
  await page.click('button[type="submit"]')
  await page.waitForURL("/onboarding")
}

test.describe("Onboarding wizard", () => {
  test("happy path — sign up, claim slug, reach dashboard", async ({ page }) => {
    const email = `e2e-${uid()}@createthrough.test`
    const slug = `user-${uid()}`

    await signUp(page, email)

    // Step 0: Welcome
    await expect(page.getByText("Welcome to CreateThrough")).toBeVisible()
    await page.getByRole("button", { name: "Get started" }).click()

    // Step 1: Connect Platform
    await expect(page.getByText("Connect your first platform")).toBeVisible()
    await page.getByRole("button", { name: "Continue" }).click()

    // Step 2: Claim slug
    await expect(page.getByText("Claim your public profile")).toBeVisible()
    await page.fill('input[placeholder="yourname"]', slug)
    await page.getByRole("button", { name: "Save profile" }).click()

    // Step 3: Done
    await expect(page.getByText("You're all set!")).toBeVisible()
    await page.getByRole("button", { name: "Go to dashboard" }).click()
    await page.waitForURL("/dashboard")
  })

  test("skip flow — skip platform + slug, land on dashboard", async ({ page }) => {
    const email = `e2e-${uid()}@createthrough.test`

    await signUp(page, email)

    // Step 0 → Step 1
    await page.getByRole("button", { name: "Get started" }).click()

    // Step 1 → skip directly to dashboard
    await page.getByRole("button", { name: "Skip for now" }).click()
    await page.waitForURL("/dashboard")
  })

  test("slug validation — invalid format shows error", async ({ page }) => {
    const email = `e2e-${uid()}@createthrough.test`

    await signUp(page, email)

    await page.getByRole("button", { name: "Get started" }).click()
    await page.getByRole("button", { name: "Continue" }).click()

    // Enter an invalid slug (spaces not allowed)
    await page.fill('input[placeholder="yourname"]', "invalid slug!")
    await page.getByRole("button", { name: "Save profile" }).click()

    await expect(page.getByText(/3.30 lowercase/)).toBeVisible()
  })

  test("duplicate slug — 409 conflict shows error", async ({ page }) => {
    const email1 = `e2e-${uid()}@createthrough.test`
    const email2 = `e2e-${uid()}@createthrough.test`
    const slug = `shared-${uid()}`

    // First user claims the slug
    await signUp(page, email1)
    await page.getByRole("button", { name: "Get started" }).click()
    await page.getByRole("button", { name: "Continue" }).click()
    await page.fill('input[placeholder="yourname"]', slug)
    await page.getByRole("button", { name: "Save profile" }).click()
    await expect(page.getByText("You're all set!")).toBeVisible()

    // Second user tries same slug
    await signUp(page, email2)
    await page.getByRole("button", { name: "Get started" }).click()
    await page.getByRole("button", { name: "Continue" }).click()
    await page.fill('input[placeholder="yourname"]', slug)
    await page.getByRole("button", { name: "Save profile" }).click()

    await expect(page.getByText("That username is taken.")).toBeVisible()
  })

  test("protected route — unauthenticated redirect to login", async ({ page }) => {
    await page.goto("/dashboard")
    await page.waitForURL(/\/login/)
    await expect(page.getByText("Log in to CreateThrough")).toBeVisible()
  })
})
