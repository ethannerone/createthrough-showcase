import { auth } from "@/auth"
import { NextRequest } from "next/server"

const API_URL = process.env.API_URL || process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

export async function POST(req: NextRequest) {
  const session = await auth()
  if (!session) return new Response("Unauthorized", { status: 401 })

  const token = session.accessToken as string
  const form = await req.formData()

  const backendForm = new FormData()
  backendForm.append("file", form.get("file") as File)

  const res = await fetch(`${API_URL}/connect/linkedin/import`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
    body: backendForm,
  })

  const data = await res.json()
  return new Response(JSON.stringify(data), {
    status: res.status,
    headers: { "Content-Type": "application/json" },
  })
}
