"use client"
import { useState } from "react"

export default function LinkedInImport() {
  const [file, setFile] = useState<File | null>(null)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<{ imported: number } | null>(null)
  const [error, setError] = useState("")

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!file) return
    setLoading(true)
    setError("")
    setResult(null)

    const form = new FormData()
    form.append("file", file)

    try {
      const res = await fetch("/api/linkedin/import", { method: "POST", body: form })
      if (!res.ok) {
        const err = await res.json()
        throw new Error(err.detail || "Import failed")
      }
      setResult(await res.json())
    } catch (err) {
      setError(err instanceof Error && err.message ? err.message : "Import failed. Try again.")
    } finally {
      setLoading(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4 max-w-lg">
      <p className="text-sm text-gray-500">
        Download your LinkedIn data at{" "}
        <a href="https://www.linkedin.com/settings/data-export-page" target="_blank" rel="noopener" className="underline">
          linkedin.com/settings/data-export-page
        </a>
        , then upload the ZIP file here.
      </p>
      <div
        className="border-2 border-dashed rounded-xl p-8 text-center cursor-pointer hover:border-gray-400 transition-colors"
        onClick={() => document.getElementById("linkedin-zip-input")?.click()}
      >
        <input
          id="linkedin-zip-input"
          type="file"
          accept=".zip"
          className="hidden"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
        />
        {file ? (
          <p className="text-sm font-medium">{file.name}</p>
        ) : (
          <p className="text-sm text-gray-400">Click to select LinkedIn export ZIP</p>
        )}
      </div>
      {error && <p className="text-red-500 text-sm">{error}</p>}
      {result && (
        <p className="text-green-600 text-sm">
          {result.imported > 0
            ? `Imported ${result.imported} posts!`
            : "No new posts found (already imported)."}
        </p>
      )}
      <button
        type="submit"
        disabled={!file || loading}
        className="px-6 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50"
      >
        {loading ? "Importing…" : "Import posts"}
      </button>
    </form>
  )
}
