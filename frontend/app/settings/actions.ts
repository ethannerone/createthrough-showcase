"use server"
import { auth } from "@/auth"
import { ApiError, apiRequest } from "@/lib/api"

export async function updateNameAction(name: string): Promise<void> {
  const session = await auth()
  const token = session?.accessToken as string
  await apiRequest("/users/me", token, {
    method: "PATCH",
    body: JSON.stringify({ name }),
  })
}

export async function updateCadenceGoalAction(cadence_goal_per_week: number): Promise<void> {
  const session = await auth()
  const token = session?.accessToken as string
  await apiRequest("/users/me", token, {
    method: "PATCH",
    body: JSON.stringify({ cadence_goal_per_week }),
  })
}

export type BillingUrlResult = { ok: true; url: string } | { ok: false; message: string }

// Same reasoning as deleteAccountAction below: a thrown error is serialized
// generically across the client boundary, so the real cause never reaches the
// user. A 503 here means Stripe is not configured, which is an operator
// problem and worth saying plainly rather than hiding behind "try again".
function billingError(err: unknown): { ok: false; message: string } {
  if (err instanceof ApiError) {
    if (err.status === 503) {
      return { ok: false, message: "Billing isn't set up yet. This is on us — please get in touch." }
    }
    if (err.status === 401) {
      return { ok: false, message: "Your session expired. Sign in again." }
    }
  }
  return { ok: false, message: "Couldn't reach billing. Try again in a moment." }
}

export async function getCheckoutUrlAction(plan: string): Promise<BillingUrlResult> {
  const session = await auth()
  const token = session?.accessToken as string
  try {
    const res = await apiRequest<{ url: string }>("/billing/checkout", token, {
      method: "POST",
      body: JSON.stringify({ plan }),
    })
    return { ok: true, url: res.url }
  } catch (err) {
    console.error("checkout failed", err)
    return billingError(err)
  }
}

export async function getPortalUrlAction(): Promise<BillingUrlResult> {
  const session = await auth()
  const token = session?.accessToken as string
  try {
    const res = await apiRequest<{ url: string }>("/billing/portal", token, { method: "POST" })
    return { ok: true, url: res.url }
  } catch (err) {
    console.error("portal failed", err)
    return billingError(err)
  }
}

export type DeleteAccountResult = { ok: true } | { ok: false; message: string }

// Returns a result rather than throwing: server-action errors are serialized
// generically across the client boundary, so the caller could not otherwise
// distinguish "email didn't match" from a real failure.
export async function deleteAccountAction(confirmEmail: string): Promise<DeleteAccountResult> {
  const session = await auth()
  const token = session?.accessToken as string
  try {
    await apiRequest("/users/me", token, {
      method: "DELETE",
      body: JSON.stringify({ confirm_email: confirmEmail }),
    })
    return { ok: true }
  } catch (err) {
    if (err instanceof ApiError && err.status === 400) {
      return { ok: false, message: "That doesn't match your account email." }
    }
    return { ok: false, message: "Couldn't delete the account. Try again." }
  }
}
