import { auth } from "@/auth"
import { redirect } from "next/navigation"
import { apiRequest } from "@/lib/api"
import type { ApiUser } from "@/lib/types"
import SettingsClient from "./client"

export default async function SettingsPage() {
  const session = await auth()
  if (!session) redirect("/login")
  const accessToken = session.accessToken as string
  const user = await apiRequest<ApiUser>("/users/me", accessToken)
  return <SettingsClient user={user} />
}
