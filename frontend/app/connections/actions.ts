"use server"
import { auth } from "@/auth"
import { apiRequest } from "@/lib/api"
import { revalidatePath } from "next/cache"

export async function disconnectPlatform(platform: string): Promise<void> {
  const session = await auth()
  const token = session?.accessToken as string
  await apiRequest(`/connect/${platform}`, token, { method: "DELETE" })
  revalidatePath("/connections")
}

export async function syncNow(platform: string): Promise<void> {
  const session = await auth()
  const token = session?.accessToken as string
  await apiRequest(`/sync/${platform}`, token, { method: "POST" })
  revalidatePath("/connections")
}
