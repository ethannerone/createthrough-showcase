"use server"
import { auth } from "@/auth"
import { apiRequest, ApiError } from "@/lib/api"

export type ClaimSlugResult = { ok: true } | { ok: false; status: number }

// Returns a result object rather than throwing: server-action errors are
// serialized generically across the client boundary in production, so the
// caller could not otherwise distinguish a 409 (slug taken) from a 500.
export async function claimSlugAction(slug: string, bio: string): Promise<ClaimSlugResult> {
  const session = await auth()
  const token = session?.accessToken as string
  try {
    await apiRequest("/profiles/me", token, {
      method: "PATCH",
      body: JSON.stringify({ slug, bio }),
    })
    return { ok: true }
  } catch (err) {
    return { ok: false, status: err instanceof ApiError ? err.status : 500 }
  }
}
