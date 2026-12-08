"use client"
import { useState } from "react"

interface Member {
  user_id: string
  name: string
  last_post_date: string | null
  status: string
  topic_gaps: string[]
}

export default function CoachingPrompts({ members }: { members: Member[] }) {
  // Snapshot the clock once per mount so render stays pure.
  const [now] = useState(() => Date.now())
  const nudgeMembers = members.filter((m) => m.status === "nudge" || m.status === "gone_quiet")

  if (nudgeMembers.length === 0) return null

  return (
    <div className="space-y-3">
      {nudgeMembers.map((m) => {
        const daysSince = m.last_post_date
          ? Math.floor((now - new Date(m.last_post_date).getTime()) / 86400000)
          : null
        const gapText = m.topic_gaps.length > 0
          ? `, hasn't covered ${m.topic_gaps.slice(0, 2).join(", ")} recently`
          : ""
        return (
          <div key={m.user_id} className="text-sm text-gray-600 border-l-2 border-yellow-400 pl-3">
            Consider checking in with <strong>{m.name}</strong>
            {daysSince !== null ? ` — ${daysSince} days since last post` : ""}
            {gapText}.
          </div>
        )
      })}
    </div>
  )
}
