"use client"
import { useEffect, useState, Suspense } from "react"
import { useSearchParams } from "next/navigation"
import Link from "next/link"
import { apiRequest } from "@/lib/api"

function VerifyContent() {
  const params = useSearchParams()
  const token = params.get("token")
  const [status, setStatus] = useState<"loading" | "success" | "error">(token ? "loading" : "error")

  useEffect(() => {
    if (!token) return
    apiRequest(`/auth/verify-email?token=${encodeURIComponent(token)}`, undefined, { method: "POST" })
      .then(() => setStatus("success"))
      .catch(() => setStatus("error"))
  }, [token])

  if (status === "loading") return <div className="min-h-screen flex items-center justify-center">Verifying\u2026</div>
  if (status === "success") return (
    <div className="min-h-screen flex flex-col items-center justify-center gap-4">
      <h1 className="text-2xl font-bold">Email verified!</h1>
      <Link href="/dashboard" className="px-6 py-2 bg-green-600 text-white rounded-lg">Go to dashboard</Link>
    </div>
  )
  return (
    <div className="min-h-screen flex flex-col items-center justify-center gap-4">
      <h1 className="text-2xl font-bold">Verification failed</h1>
      <p className="text-gray-500">Link may have expired. Try signing in again.</p>
      <Link href="/login" className="px-6 py-2 border rounded-lg">Back to login</Link>
    </div>
  )
}

export default function VerifyPage() {
  return (
    <Suspense fallback={<div className="min-h-screen flex items-center justify-center">Loading\u2026</div>}>
      <VerifyContent />
    </Suspense>
  )
}
