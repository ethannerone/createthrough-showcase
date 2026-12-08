"use client"
import { useState, useTransition } from "react"
import { useRouter } from "next/navigation"
import { createTopicAction } from "@/app/dashboard/actions"

export default function AddTopicForm() {
  const [open, setOpen] = useState(false)
  const [name, setName] = useState("")
  const [color, setColor] = useState("#6366f1")
  const [isPending, startTransition] = useTransition()
  const router = useRouter()

  function submit() {
    if (!name.trim()) return
    startTransition(async () => {
      await createTopicAction(name.trim(), color)
      setName("")
      setOpen(false)
      router.refresh()
    })
  }

  if (!open) {
    return (
      <button
        onClick={() => setOpen(true)}
        className="text-sm text-gray-500 hover:text-black border border-dashed border-gray-300 rounded-lg px-4 py-2 w-full hover:border-gray-400 transition-colors"
      >
        + Add topic
      </button>
    )
  }

  return (
    <div className="border rounded-lg p-4 space-y-3">
      <div className="flex gap-2">
        <input
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Topic name"
          className="flex-1 px-3 py-1.5 border rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-green-500"
          onKeyDown={(e) => e.key === "Enter" && submit()}
        />
        <input
          type="color"
          value={color}
          onChange={(e) => setColor(e.target.value)}
          className="w-10 h-9 rounded border cursor-pointer"
        />
      </div>
      <div className="flex gap-2">
        <button
          onClick={submit}
          disabled={isPending || !name.trim()}
          className="px-4 py-1.5 bg-green-600 text-white text-sm rounded-lg hover:bg-green-700 disabled:opacity-50"
        >
          {isPending ? "Adding…" : "Add"}
        </button>
        <button
          onClick={() => setOpen(false)}
          className="px-4 py-1.5 border text-sm rounded-lg hover:bg-gray-50"
        >
          Cancel
        </button>
      </div>
    </div>
  )
}
