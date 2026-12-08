"use server"

import { auth } from "@/auth"
import { revalidatePath } from "next/cache"
import { apiRequest } from "@/lib/api"

export async function deleteScheduledPostAction(postId: string) {
  const session = await auth()
  const token = session?.accessToken as string
  await apiRequest(`/composer/posts/${postId}`, token, { method: "DELETE" })
  revalidatePath("/composer")
}

export async function publishNowAction(postId: string) {
  const session = await auth()
  const token = session?.accessToken as string
  await apiRequest(`/composer/posts/${postId}/publish-now`, token, { method: "POST" })
  revalidatePath("/composer")
}
