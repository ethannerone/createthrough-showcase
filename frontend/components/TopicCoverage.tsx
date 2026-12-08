import { auth } from "@/auth"
import { apiRequest } from "@/lib/api"
import Link from "next/link"
import AddTopicForm from "@/components/AddTopicForm"

interface TopicAnalytics {
  topic_id: string
  name: string
  color: string | null
  post_count: number
  idea_count: number
}

export default async function TopicCoverage() {
  const session = await auth()
  const token = session?.accessToken as string

  let topics: TopicAnalytics[] = []
  try {
    topics = await apiRequest<TopicAnalytics[]>("/analytics/topics", token)
  } catch {}

  const totalPosts = topics.reduce((sum, t) => sum + t.post_count, 0)

  return (
    <div className="space-y-4">
      {topics.length === 0 && (
        <p className="text-sm text-gray-400">No topics yet. Add one below.</p>
      )}

      <div className="space-y-3">
        {topics.map((topic) => {
          const pct = totalPosts > 0 ? Math.round((topic.post_count / totalPosts) * 100) : 0
          return (
            <Link
              key={topic.topic_id}
              href={`/posts?topic_id=${topic.topic_id}`}
              className="block hover:opacity-80 transition-opacity"
            >
              <div className="flex items-center justify-between mb-1">
                <div className="flex items-center gap-2">
                  {topic.color && (
                    <span
                      className="w-3 h-3 rounded-full flex-shrink-0"
                      style={{ backgroundColor: topic.color }}
                    />
                  )}
                  <span className={`text-sm font-medium ${topic.post_count === 0 ? "text-gray-400" : ""}`}>
                    {topic.name}
                  </span>
                </div>
                <span className="text-xs text-gray-400">
                  {topic.post_count} posts · {topic.idea_count} ideas
                </span>
              </div>
              <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                <div
                  className="h-full rounded-full"
                  style={{
                    width: `${pct}%`,
                    backgroundColor: topic.color || "#6366f1",
                  }}
                />
              </div>
            </Link>
          )
        })}
      </div>

      <AddTopicForm />
    </div>
  )
}
