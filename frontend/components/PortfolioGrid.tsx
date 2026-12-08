const STATUS_BADGES: Record<string, string> = {
  on_track: "bg-green-100 text-green-700",
  nudge: "bg-yellow-100 text-yellow-700",
  gone_quiet: "bg-red-100 text-red-700",
}

interface Member {
  user_id: string
  name: string
  streak_weeks: number
  posts_this_month: number
  last_post_date: string | null
  status: string
  topic_gaps: string[]
}

export default function PortfolioGrid({ members }: { members: Member[] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b text-left text-xs text-gray-400 uppercase tracking-wide">
            <th className="pb-3 pr-4">Member</th>
            <th className="pb-3 pr-4">Streak</th>
            <th className="pb-3 pr-4">Posts / month</th>
            <th className="pb-3 pr-4">Last post</th>
            <th className="pb-3">Status</th>
          </tr>
        </thead>
        <tbody className="divide-y">
          {members.map((m) => (
            <tr key={m.user_id}>
              <td className="py-3 pr-4 font-medium">{m.name}</td>
              <td className="py-3 pr-4 text-gray-600">{m.streak_weeks}w</td>
              <td className="py-3 pr-4 text-gray-600">{m.posts_this_month}</td>
              <td className="py-3 pr-4 text-gray-500">{m.last_post_date ?? "Never"}</td>
              <td className="py-3">
                <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${STATUS_BADGES[m.status] ?? STATUS_BADGES.nudge}`}>
                  {m.status.replace("_", " ")}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
