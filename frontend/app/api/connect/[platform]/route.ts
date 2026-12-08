import { auth } from "@/auth"
import { NextRequest } from "next/server"

const API_URL = process.env.API_URL || process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

export async function GET(
  _req: NextRequest,
  { params }: { params: Promise<{ platform: string }> }
) {
  const { platform } = await params
  const session = await auth()
  if (!session) return new Response("Unauthorized", { status: 401 })

  const token = session.accessToken as string
  const res = await fetch(`${API_URL}/connect/${platform}/init`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  if (!res.ok) return new Response("Failed to get auth URL", { status: 500 })

  const { auth_url } = await res.json()
  return Response.redirect(auth_url)
}
