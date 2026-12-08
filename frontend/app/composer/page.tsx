import { auth } from "@/auth"
import { redirect } from "next/navigation"
import { apiRequest } from "@/lib/api"
import Link from "next/link"
import ScheduledPostCard from "@/components/ScheduledPostCard"

interface ScheduledPost {
  id: string
  platform: string
  post_type: string
  title: string | null
  body: string
  scheduled_for: string
  status: string
  platform_post_id: string | null
  error_message: string | null
  publish_attempts: number
}

export default async function ComposerPage() {
  const session = await auth()
  if (!session) redirect("/login")

  const tier = session.tier ?? "free"
  if (tier === "free") redirect("/dashboard")

  const token = session.accessToken as string
  let posts: ScheduledPost[] = []
  try {
    posts = await apiRequest<ScheduledPost[]>("/composer/posts", token)
  } catch {}

  const scheduled = posts.filter((p) => ["scheduled", "publishing", "draft"].includes(p.status))
  const history = posts.filter((p) => ["published", "failed"].includes(p.status))

  return (
    <div className="max-w-2xl mx-auto space-y-8 py-8">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Composer</h1>
        <Link
          href="/composer/new"
          className="px-4 py-2 bg-green-600 text-white text-sm rounded-lg hover:bg-green-700"
        >
          + New post
        </Link>
      </div>

      <section className="space-y-4">
        <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide">Scheduled</h2>
        {scheduled.length === 0 ? (
          <p className="text-sm text-gray-400">No scheduled posts. <Link href="/composer/new" className="text-green-700 underline">Create one</Link>.</p>
        ) : (
          <div className="space-y-3">
            {scheduled.map((p) => <ScheduledPostCard key={p.id} post={p} />)}
          </div>
        )}
      </section>

      {history.length > 0 && (
        <section className="space-y-4">
          <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide">History</h2>
          <div className="space-y-3">
            {history.map((p) => <ScheduledPostCard key={p.id} post={p} />)}
          </div>
        </section>
      )}
    </div>
  )
}
