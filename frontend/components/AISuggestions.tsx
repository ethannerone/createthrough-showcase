"use client"
import { useState, useEffect, useTransition } from "react"
import { getSuggestionsAction, refreshSuggestionsAction } from "@/app/dashboard/actions"

interface Suggestion {
  title: string
  rationale: string
  suggested_platform: string
  suggested_topic: string
}

const PLATFORM_COLORS: Record<string, string> = {
  linkedin: "bg-blue-100 text-blue-700",
  youtube: "bg-red-100 text-red-700",
  instagram: "bg-pink-100 text-pink-700",
  blog: "bg-green-100 text-green-700",
  general: "bg-gray-100 text-gray-600",
}

export default function AISuggestions() {
  const [suggestions, setSuggestions] = useState<Suggestion[] | null>(null)
  const [error, setError] = useState("")
  const [loading, setLoading] = useState(true)
  const [isPending, startTransition] = useTransition()

  useEffect(() => {
    getSuggestionsAction()
      .then(setSuggestions)
      .catch(() => setError("Could not load suggestions."))
      .finally(() => setLoading(false))
  }, [])

  function refresh() {
    startTransition(async () => {
      setError("")
      try {
        const fresh = await refreshSuggestionsAction()
        setSuggestions(fresh)
      } catch {
        setError("Refresh failed. Try again.")
      }
    })
  }

  if (loading || isPending) {
    return (
      <div className="space-y-3">
        {[1, 2, 3].map((i) => (
          <div key={i} className="h-20 bg-gray-100 rounded-xl animate-pulse" />
        ))}
      </div>
    )
  }

  if (error) {
    return <p className="text-sm text-red-500">{error}</p>
  }

  if (!suggestions || suggestions.length === 0) {
    return (
      <p className="text-sm text-gray-400">
        Add your topics and connect a platform to get started.
      </p>
    )
  }

  return (
    <div className="space-y-4">
      <div className="space-y-3">
        {suggestions.map((s, i) => (
          <div key={i} className="bg-white border border-gray-100 rounded-xl p-4 space-y-2 shadow-sm">
            <div className="flex items-start gap-3 flex-wrap">
              <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${PLATFORM_COLORS[s.suggested_platform] ?? PLATFORM_COLORS.general}`}>
                {s.suggested_platform}
              </span>
              {s.suggested_topic && (
                <span className="text-xs px-2 py-0.5 rounded-full bg-purple-100 text-purple-700 font-medium">
                  {s.suggested_topic}
                </span>
              )}
            </div>
            <p className="font-medium text-sm">{s.title}</p>
            <p className="text-xs text-gray-500">{s.rationale}</p>
          </div>
        ))}
      </div>

      <button
        onClick={refresh}
        disabled={isPending}
        className="text-sm text-gray-500 hover:text-black underline disabled:opacity-50"
      >
        Refresh suggestions
      </button>
    </div>
  )
}
