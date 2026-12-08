import { auth } from "@/auth"
import { redirect } from "next/navigation"
import { apiRequest } from "@/lib/api"
import ComposerForm from "@/components/ComposerForm"

async function createScheduledPostAction(data: {
  platform: string
  post_type: string
  title: string
  body: string
  media_url: string
  scheduled_for: string
  content_idea_id?: string
}) {
  "use server"
  const session = await auth()
  if (!session) throw new Error("Not authenticated")
  const token = session.accessToken as string
  await apiRequest("/composer/posts", token, {
    method: "POST",
    body: JSON.stringify(data),
    headers: { "Content-Type": "application/json" },
  })
}

export default async function NewPostPage({
  searchParams,
}: {
  searchParams: Promise<{ idea_id?: string; platform?: string }>
}) {
  const session = await auth()
  if (!session) redirect("/login")

  const tier = session.tier ?? "free"
  if (tier === "free") redirect("/dashboard")

  const params = await searchParams
  const ideaId = params.idea_id
  const defaultPlatform = params.platform ?? "linkedin"

  let defaultBody = ""
  if (ideaId) {
    try {
      const token = session.accessToken as string
      const idea = await apiRequest<{ title: string; body?: string }>(`/ideas/${ideaId}`, token)
      defaultBody = [idea.title, idea.body].filter(Boolean).join("\n\n")
    } catch {}
  }

  return (
    <div className="max-w-xl mx-auto py-8 space-y-6">
      <h1 className="text-2xl font-bold">New scheduled post</h1>
      <ComposerForm
        defaultPlatform={defaultPlatform}
        defaultIdeaId={ideaId}
        defaultBody={defaultBody}
        onSubmit={createScheduledPostAction}
      />
    </div>
  )
}
