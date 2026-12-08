import { auth } from "@/auth"
import { redirect } from "next/navigation"
import { apiRequest } from "@/lib/api"
import TeamStatsBar from "@/components/TeamStatsBar"
import PortfolioGrid from "@/components/PortfolioGrid"
import TopicCoverageMap from "@/components/TopicCoverageMap"
import CoachingPrompts from "@/components/CoachingPrompts"

interface TeamAnalytics {
  team_id: string
  team_name: string
  active_this_month: number
  on_cadence: number
  gone_quiet: number
  total_posts_this_quarter: number
  members: {
    user_id: string
    name: string
    streak_weeks: number
    posts_this_month: number
    last_post_date: string | null
    status: string
    topic_gaps: string[]
  }[]
}

export default async function TeamDashboardPage() {
  const session = await auth()
  if (!session) redirect("/login")

  const token = session.accessToken as string
  let data: TeamAnalytics | null = null
  try {
    data = await apiRequest<TeamAnalytics>("/team/analytics", token)
  } catch {
    redirect("/dashboard")
  }

  if (!data) redirect("/dashboard")

  return (
    <div className="max-w-5xl mx-auto space-y-10">
      <h1 className="text-2xl font-bold">{data.team_name} — Team Dashboard</h1>

      <section>
        <TeamStatsBar
          activeThisMonth={data.active_this_month}
          onCadence={data.on_cadence}
          goneQuiet={data.gone_quiet}
          totalPostsThisQuarter={data.total_posts_this_quarter}
        />
      </section>

      <section>
        <h2 className="text-lg font-semibold mb-4">Member Activity</h2>
        <PortfolioGrid members={data.members} />
      </section>

      {data.members.some((m) => m.topic_gaps.length > 0) && (
        <section>
          <h2 className="text-lg font-semibold mb-4">Topic Coverage Gaps</h2>
          <TopicCoverageMap members={data.members} />
        </section>
      )}

      <section>
        <h2 className="text-lg font-semibold mb-4">Coaching Prompts</h2>
        <CoachingPrompts members={data.members} />
      </section>
    </div>
  )
}
