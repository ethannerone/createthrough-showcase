"use client"
import { useState } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import { getCheckoutUrlAction } from "@/app/settings/actions"

interface Props {
  onClose: () => void
}

export default function UpgradePrompt({ onClose }: Props) {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState("")
  const router = useRouter()

  async function handleUpgrade() {
    setLoading(true)
    setError("")
    const res = await getCheckoutUrlAction("premium")
    if (res.ok) {
      router.push(res.url)
    } else {
      setError(res.message)
      setLoading(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-2xl p-8 max-w-sm w-full space-y-4">
        <h2 className="text-xl font-bold">You&apos;ve used your 3 free AI suggestions</h2>
        <p className="text-gray-500">Upgrade to Premium for unlimited AI suggestions, no ads, and post scheduling.</p>
        {error && <p className="text-red-500 text-sm text-center">{error}</p>}
        <div className="space-y-2">
          <button onClick={handleUpgrade} disabled={loading}
            className="w-full py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50">
            {loading ? "Redirecting\u2026" : "Upgrade to Premium \u2014 $19/mo"}
          </button>
          <button onClick={onClose} className="w-full py-2 border rounded-lg">Not now</button>
        </div>
        <p className="text-center text-sm text-gray-500">
          <Link href="/pricing" className="underline hover:text-green-700">Compare plans</Link>
        </p>
      </div>
    </div>
  )
}
