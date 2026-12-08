"use server"
import { auth } from "@/auth"
import { apiRequest } from "@/lib/api"
import type { Suggestion, Idea, Topic } from "@/lib/types"

export async function getSuggestionsAction() {
  const session = await auth()
  const token = session?.accessToken as string
  return apiRequest<Suggestion[]>("/ai/suggestions", token)
}

export async function refreshSuggestionsAction() {
  const session = await auth()
  const token = session?.accessToken as string
  return apiRequest<Suggestion[]>("/ai/suggestions/refresh", token, { method: "POST" })
}

export async function getIdeasAction(status?: string, platform?: string) {
  const session = await auth()
  const token = session?.accessToken as string
  const qs = new URLSearchParams()
  if (status) qs.set("status", status)
  if (platform) qs.set("platform", platform)
  const path = qs.toString() ? `/ideas?${qs}` : "/ideas"
  return apiRequest<Idea[]>(path, token)
}

export async function createIdeaAction(data: {
  title: string
  body?: string
  target_platform: string
  status?: string
  topic_ids?: string[]
}) {
  const session = await auth()
  const token = session?.accessToken as string
  return apiRequest<Idea>("/ideas", token, {
    method: "POST",
    body: JSON.stringify(data),
  })
}

export async function patchIdeaAction(id: string, data: Record<string, unknown>) {
  const session = await auth()
  const token = session?.accessToken as string
  return apiRequest<Idea>(`/ideas/${id}`, token, {
    method: "PATCH",
    body: JSON.stringify(data),
  })
}

export async function deleteIdeaAction(id: string) {
  const session = await auth()
  const token = session?.accessToken as string
  await apiRequest(`/ideas/${id}`, token, { method: "DELETE" })
}

export async function getTopicsAction() {
  const session = await auth()
  const token = session?.accessToken as string
  return apiRequest<Topic[]>("/topics", token)
}

export async function createTopicAction(name: string, color?: string) {
  const session = await auth()
  const token = session?.accessToken as string
  return apiRequest<Topic>("/topics", token, {
    method: "POST",
    body: JSON.stringify({ name, color }),
  })
}

export async function deleteTopicAction(id: string) {
  const session = await auth()
  const token = session?.accessToken as string
  await apiRequest(`/topics/${id}`, token, { method: "DELETE" })
}
