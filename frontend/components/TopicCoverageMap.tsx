interface Member {
  user_id: string
  name: string
  topic_gaps: string[]
}

export default function TopicCoverageMap({ members }: { members: Member[] }) {
  const allGapTopics = Array.from(new Set(members.flatMap((m) => m.topic_gaps)))

  if (allGapTopics.length === 0) {
    return <p className="text-sm text-gray-400">No topic gaps detected across the team.</p>
  }

  return (
    <div className="space-y-3">
      {allGapTopics.map((topic) => {
        const affected = members.filter((m) => m.topic_gaps.includes(topic))
        return (
          <div key={topic} className="flex items-center gap-4">
            <span className="text-sm font-medium w-32 shrink-0">{topic}</span>
            <div className="flex-1 h-2 bg-red-100 rounded-full" />
            <span className="text-xs text-red-500 whitespace-nowrap">
              {affected.length} member{affected.length !== 1 ? "s" : ""} behind
            </span>
          </div>
        )
      })}
    </div>
  )
}
