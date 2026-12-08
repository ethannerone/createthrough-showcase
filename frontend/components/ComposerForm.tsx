"use client"

import { useState, useTransition } from "react"
import { useRouter } from "next/navigation"

interface Props {
  defaultPlatform?: string
  defaultIdeaId?: string
  defaultBody?: string
  onSubmit: (data: {
    platform: string
    post_type: string
    title: string
    body: string
    media_url: string
    scheduled_for: string
    content_idea_id?: string
  }) => Promise<void>
  submitLabel?: string
}

const PLATFORMS = ["linkedin", "youtube", "instagram"]

const POST_TYPES: Record<string, string[]> = {
  linkedin: ["text", "article"],
  youtube: ["video"],
  instagram: ["image"],
}

export default function ComposerForm({
  defaultPlatform = "linkedin",
  defaultIdeaId,
  defaultBody = "",
  onSubmit,
  submitLabel = "Schedule post",
}: Props) {
  const router = useRouter()
  const [pending, startTransition] = useTransition()
  const [platform, setPlatform] = useState(defaultPlatform)
  const [postType, setPostType] = useState(POST_TYPES[defaultPlatform]?.[0] ?? "text")
  const [title, setTitle] = useState("")
  const [body, setBody] = useState(defaultBody)
  const [mediaUrl, setMediaUrl] = useState("")
  const [scheduledFor, setScheduledFor] = useState(() => {
    const d = new Date(Date.now() + 60 * 60 * 1000) // +1 hour from now
    d.setSeconds(0, 0)
    // snap to next 15-min boundary
    d.setMinutes(Math.ceil(d.getMinutes() / 15) * 15)
    return d.toISOString().slice(0, 16)
  })
  const [error, setError] = useState("")

  function handlePlatformChange(p: string) {
    setPlatform(p)
    setPostType(POST_TYPES[p]?.[0] ?? "text")
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setError("")
    startTransition(async () => {
      try {
        await onSubmit({
          platform,
          post_type: postType,
          title,
          body,
          media_url: mediaUrl,
          scheduled_for: new Date(scheduledFor).toISOString(),
          content_idea_id: defaultIdeaId,
        })
        router.push("/composer")
      } catch (err: unknown) {
        const raw = (err as Error)?.message ?? "Failed to schedule post"
        try {
          const parsed = JSON.parse(raw)
          setError(parsed.detail ?? raw)
        } catch {
          setError(raw)
        }
      }
    })
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-5">
      <div className="space-y-2">
        <label className="text-sm font-medium text-gray-700">Platform</label>
        <div className="flex gap-2">
          {PLATFORMS.map((p) => (
            <button
              key={p}
              type="button"
              onClick={() => handlePlatformChange(p)}
              className={`px-4 py-1.5 rounded-full text-sm font-medium border transition-colors ${
                platform === p
                  ? "bg-green-600 text-white border-green-600"
                  : "border-gray-200 text-gray-600 hover:border-gray-400"
              }`}
            >
              {p.charAt(0).toUpperCase() + p.slice(1)}
            </button>
          ))}
        </div>
      </div>

      {(platform === "linkedin" || platform === "youtube") && (
        <div className="space-y-1">
          <label className="text-sm font-medium text-gray-700">
            Title <span className="text-gray-400">(optional)</span>
          </label>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder={platform === "youtube" ? "Video title" : "Article headline"}
            className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-green-500"
          />
        </div>
      )}

      <div className="space-y-1">
        <label className="text-sm font-medium text-gray-700">
          {platform === "instagram" ? "Caption" : "Post text"}
        </label>
        <textarea
          required
          value={body}
          onChange={(e) => setBody(e.target.value)}
          rows={6}
          placeholder={platform === "instagram" ? "Write your caption…" : "Write your post…"}
          className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-green-500 resize-none"
        />
        <p className="text-xs text-gray-400 text-right">{body.length} chars</p>
      </div>

      {platform === "instagram" && (
        <div className="space-y-1">
          <label className="text-sm font-medium text-gray-700">Image URL</label>
          <input
            type="url"
            value={mediaUrl}
            onChange={(e) => setMediaUrl(e.target.value)}
            placeholder="https://example.com/image.jpg"
            className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-green-500"
          />
          <p className="text-xs text-gray-400">Publicly accessible image URL. File upload coming in a future update.</p>
        </div>
      )}

      {platform === "youtube" && (
        <div className="space-y-1">
          <label className="text-sm font-medium text-gray-700">
            Video ID <span className="text-gray-400">(to update description)</span>
          </label>
          <input
            type="text"
            value={mediaUrl}
            onChange={(e) => setMediaUrl(e.target.value)}
            placeholder="dQw4w9WgXcQ"
            className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-green-500"
          />
          <p className="text-xs text-gray-400">YouTube v1 updates the description of an existing video. Full upload in a future update.</p>
        </div>
      )}

      <div className="space-y-1">
        <label className="text-sm font-medium text-gray-700">Schedule for</label>
        <input
          type="datetime-local"
          value={scheduledFor}
          onChange={(e) => setScheduledFor(e.target.value)}
          className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-green-500"
        />
      </div>

      {error && <p className="text-sm text-red-500">{error}</p>}

      <div className="flex gap-3">
        <button
          type="submit"
          disabled={pending || !body.trim()}
          className="px-6 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50 text-sm font-medium"
        >
          {pending ? "Scheduling…" : submitLabel}
        </button>
        <button
          type="button"
          onClick={() => router.back()}
          className="px-4 py-2 border border-gray-200 rounded-lg text-sm hover:border-gray-400 text-gray-600"
        >
          Cancel
        </button>
      </div>
    </form>
  )
}
