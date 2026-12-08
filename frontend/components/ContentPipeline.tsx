"use client"
import { useState, useEffect, useTransition } from "react"
import { getIdeasAction, createIdeaAction, patchIdeaAction, deleteIdeaAction, getTopicsAction } from "@/app/dashboard/actions"

const STATUSES = ["idea", "draft", "scheduled", "published"] as const
type Status = typeof STATUSES[number]

const STATUS_LABELS: Record<Status, string> = {
  idea: "Idea",
  draft: "Draft",
  scheduled: "Scheduled",
  published: "Published",
}

const PLATFORMS = ["linkedin", "youtube", "instagram", "blog", "general"] as const

const PLATFORM_COLORS: Record<string, string> = {
  linkedin: "bg-blue-100 text-blue-700",
  youtube: "bg-red-100 text-red-700",
  instagram: "bg-pink-100 text-pink-700",
  blog: "bg-green-100 text-green-700",
  general: "bg-gray-100 text-gray-600",
}

interface Idea {
  id: string
  title: string
  body: string | null
  target_platform: string
  status: string
  topic_ids: string[]
}

interface Topic {
  id: string
  name: string
  color: string | null
}

interface EditState {
  id: string | null
  title: string
  body: string
  target_platform: string
  status: string
  topic_ids: string[]
}

const BLANK_EDIT: EditState = {
  id: null,
  title: "",
  body: "",
  target_platform: "general",
  status: "idea",
  topic_ids: [],
}

export default function ContentPipeline() {
  const [ideas, setIdeas] = useState<Idea[]>([])
  const [topics, setTopics] = useState<Topic[]>([])
  const [edit, setEdit] = useState<EditState | null>(null)
  const [loading, setLoading] = useState(true)
  const [isPending, startTransition] = useTransition()

  useEffect(() => {
    Promise.all([getIdeasAction(), getTopicsAction()])
      .then(([i, t]) => { setIdeas(i); setTopics(t) })
      .finally(() => setLoading(false))
  }, [])

  function reload() {
    getIdeasAction().then(setIdeas)
  }

  function openCreate() {
    setEdit({ ...BLANK_EDIT })
  }

  function openEdit(idea: Idea) {
    setEdit({
      id: idea.id,
      title: idea.title,
      body: idea.body ?? "",
      target_platform: idea.target_platform,
      status: idea.status,
      topic_ids: idea.topic_ids,
    })
  }

  function save() {
    if (!edit || !edit.title.trim()) return
    startTransition(async () => {
      const payload = {
        title: edit.title,
        body: edit.body || undefined,
        target_platform: edit.target_platform,
        status: edit.status,
        topic_ids: edit.topic_ids,
      }
      if (edit.id) {
        await patchIdeaAction(edit.id, payload)
      } else {
        await createIdeaAction(payload)
      }
      setEdit(null)
      reload()
    })
  }

  function remove(id: string) {
    startTransition(async () => {
      await deleteIdeaAction(id)
      reload()
    })
  }

  function toggleTopic(tid: string) {
    if (!edit) return
    setEdit((prev) =>
      prev
        ? {
            ...prev,
            topic_ids: prev.topic_ids.includes(tid)
              ? prev.topic_ids.filter((x) => x !== tid)
              : [...prev.topic_ids, tid],
          }
        : prev
    )
  }

  if (loading) {
    return <div className="h-32 bg-gray-50 rounded-xl animate-pulse" />
  }

  return (
    <div className="relative">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {STATUSES.map((status) => {
          const col = ideas.filter((i) => i.status === status)
          return (
            <div key={status} className="space-y-2">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-gray-600 uppercase tracking-wide">
                  {STATUS_LABELS[status]}
                </h3>
                <span className="text-xs text-gray-400">{col.length}</span>
              </div>
              <div className="space-y-2 min-h-16">
                {col.map((idea) => (
                  <div
                    key={idea.id}
                    className="bg-white border border-gray-100 rounded-lg p-3 hover:border-gray-300 shadow-sm transition-colors space-y-1"
                  >
                    <button
                      onClick={() => openEdit(idea)}
                      className="w-full text-left space-y-1"
                    >
                      <p className="text-sm font-medium line-clamp-2">{idea.title}</p>
                      <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${PLATFORM_COLORS[idea.target_platform] ?? PLATFORM_COLORS.general}`}>
                        {idea.target_platform}
                      </span>
                    </button>
                    {(idea.status === "idea" || idea.status === "draft") && (
                      <a
                        href={`/composer/new?idea_id=${idea.id}&platform=${idea.target_platform}`}
                        onClick={(e) => e.stopPropagation()}
                        className="text-xs text-green-700 hover:underline block"
                      >
                        Schedule →
                      </a>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )
        })}
      </div>

      <button
        onClick={openCreate}
        className="mt-4 text-sm border border-dashed border-gray-300 rounded-lg px-4 py-2 hover:border-green-500 transition-colors text-gray-500 hover:text-green-700"
      >
        + New idea
      </button>

      {edit && (
        <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-center bg-black/40">
          <div className="bg-white rounded-t-2xl sm:rounded-2xl p-6 w-full max-w-lg space-y-4">
            <h3 className="font-semibold">{edit.id ? "Edit idea" : "New idea"}</h3>

            <input
              value={edit.title}
              onChange={(e) => setEdit((p) => p ? { ...p, title: e.target.value } : p)}
              placeholder="Title"
              className="w-full px-3 py-2 border rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-green-500"
            />

            <textarea
              value={edit.body}
              onChange={(e) => setEdit((p) => p ? { ...p, body: e.target.value } : p)}
              placeholder="Notes (optional)"
              rows={3}
              className="w-full px-3 py-2 border rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-green-500 resize-none"
            />

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-xs text-gray-500 mb-1 block">Platform</label>
                <select
                  value={edit.target_platform}
                  onChange={(e) => setEdit((p) => p ? { ...p, target_platform: e.target.value } : p)}
                  className="w-full px-3 py-2 border rounded-lg text-sm focus:outline-none"
                >
                  {PLATFORMS.map((p) => <option key={p} value={p}>{p}</option>)}
                </select>
              </div>
              <div>
                <label className="text-xs text-gray-500 mb-1 block">Status</label>
                <select
                  value={edit.status}
                  onChange={(e) => setEdit((p) => p ? { ...p, status: e.target.value } : p)}
                  className="w-full px-3 py-2 border rounded-lg text-sm focus:outline-none"
                >
                  {STATUSES.map((s) => <option key={s} value={s}>{STATUS_LABELS[s]}</option>)}
                </select>
              </div>
            </div>

            {topics.length > 0 && (
              <div>
                <label className="text-xs text-gray-500 mb-2 block">Topics</label>
                <div className="flex flex-wrap gap-2">
                  {topics.map((t) => (
                    <button
                      key={t.id}
                      type="button"
                      onClick={() => toggleTopic(t.id)}
                      className={`text-xs px-3 py-1 rounded-full border font-medium transition-colors ${
                        edit.topic_ids.includes(t.id)
                          ? "bg-green-600 text-white border-green-600"
                          : "border-gray-300 text-gray-600 hover:border-green-500"
                      }`}
                    >
                      {t.name}
                    </button>
                  ))}
                </div>
              </div>
            )}

            <div className="flex gap-2 pt-2">
              <button
                onClick={save}
                disabled={isPending || !edit.title.trim()}
                className="flex-1 py-2 bg-green-600 text-white rounded-lg text-sm disabled:opacity-50"
              >
                {isPending ? "Saving…" : "Save"}
              </button>
              {edit.id && (
                <button
                  onClick={() => { remove(edit.id!); setEdit(null) }}
                  disabled={isPending}
                  className="px-4 py-2 border border-red-200 text-red-500 rounded-lg text-sm hover:bg-red-50 disabled:opacity-50"
                >
                  Delete
                </button>
              )}
              <button
                onClick={() => setEdit(null)}
                className="px-4 py-2 border rounded-lg text-sm hover:bg-gray-50"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
