import { auth } from "@/auth"
import { apiRequest } from "@/lib/api"

interface AnalyticsOverview {
  streak_weeks: number
  posts_this_week: number
  posts_this_month: number
  posts_this_quarter: number
  cadence_goal_per_week: number
  on_track: boolean
  days_since_last_post: number | null
  total_views: number
  total_likes: number
  total_comments: number
}

export default async function StatsBar() {
  const session = await auth()
  const token = session?.accessToken as string

  let data: AnalyticsOverview | null = null
  try {
    data = await apiRequest<AnalyticsOverview>("/analytics/overview", token)
  } catch {}

  if (!data) return null

  return (
    <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
      <StatTile
        label="Streak"
        value={`${data.streak_weeks}w 🔥`}
      />
      <StatTile
        label="Posts this month"
        value={`${data.posts_this_month} / ${data.cadence_goal_per_week * 4}`}
        badge={data.on_track
          ? { text: "On Track", className: "bg-green-100 text-green-700" }
          : { text: "Behind", className: "bg-red-100 text-red-700" }}
      />
      <StatTile
        label="Last post"
        value={data.days_since_last_post !== null ? `${data.days_since_last_post}d ago` : "Never"}
      />
      <StatTile
        label="Total engagement"
        value={`👁 ${data.total_views.toLocaleString()}  ❤ ${data.total_likes.toLocaleString()}  💬 ${data.total_comments.toLocaleString()}`}
      />
    </div>
  )
}

function StatTile({
  label,
  value,
  badge,
}: {
  label: string
  value: string
  badge?: { text: string; className: string }
}) {
  return (
    <div className="bg-white border border-gray-100 rounded-xl p-4 space-y-1 shadow-sm">
      <p className="text-xs text-gray-400 uppercase tracking-wide">{label}</p>
      <p className="text-lg font-semibold">{value}</p>
      {badge && (
        <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${badge.className}`}>
          {badge.text}
        </span>
      )}
    </div>
  )
}
