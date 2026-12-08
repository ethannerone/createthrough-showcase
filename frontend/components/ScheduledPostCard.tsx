"use client"

import { useState } from "react"
import { deleteScheduledPostAction, publishNowAction } from "@/app/composer/actions"
import Link from "next/link"

const STATUS_COLORS: Record<string, string> = {
  draft: "bg-gray-100 text-gray-600",
  scheduled: "bg-blue-100 text-blue-700",
  publishing: "bg-yellow-100 text-yellow-700",
  published: "bg-green-100 text-green-700",
  failed: "bg-red-100 text-red-700",
}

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

export default function ScheduledPostCard({ post }: { post: ScheduledPost }) {
  const [loading, setLoading] = useState(false)

  async function handleDelete() {
    if (!confirm("Delete this scheduled post?")) return
    setLoading(true)
    try { await deleteScheduledPostAction(post.id) } finally { setLoading(false) }
  }

  async function handlePublishNow() {
    setLoading(true)
    try { await publishNowAction(post.id) } finally { setLoading(false) }
  }

  const canEdit = post.status === "draft" || post.status === "scheduled"
  const canDelete = ["draft", "scheduled", "failed"].includes(post.status)
  const scheduledDate = new Date(post.scheduled_for).toLocaleString()

  return (
    <div className="bg-white border border-gray-100 rounded-xl p-5 shadow-sm space-y-3">
      <div className="flex items-start justify-between gap-4">
        <div className="space-y-1 flex-1 min-w-0">
          {post.title && <p className="font-semibold text-sm truncate">{post.title}</p>}
          <p className="text-sm text-gray-600 line-clamp-2">{post.body}</p>
        </div>
        <span className={`text-xs px-2 py-0.5 rounded-full font-medium shrink-0 ${STATUS_COLORS[post.status] ?? "bg-gray-100 text-gray-600"}`}>
          {post.status}
        </span>
      </div>

      <div className="flex items-center gap-2 text-xs text-gray-400">
        <span className="capitalize">{post.platform}</span>
        <span>·</span>
        <span>{scheduledDate}</span>
      </div>

      {post.error_message && (
        <p className="text-xs text-red-500 bg-red-50 rounded px-2 py-1">{post.error_message}</p>
      )}

      <div className="flex gap-2 flex-wrap">
        {canEdit && (
          <Link
            href={`/composer/new?edit=${post.id}`}
            className="text-xs px-3 py-1.5 border border-gray-200 rounded-lg hover:border-gray-400 transition-colors"
          >
            Edit
          </Link>
        )}
        {canEdit && (
          <button
            onClick={handlePublishNow}
            disabled={loading}
            className="text-xs px-3 py-1.5 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50"
          >
            Publish now
          </button>
        )}
        {canDelete && (
          <button
            onClick={handleDelete}
            disabled={loading}
            className="text-xs px-3 py-1.5 border border-red-200 text-red-600 rounded-lg hover:bg-red-50 disabled:opacity-50"
          >
            Delete
          </button>
        )}
      </div>
    </div>
  )
}
