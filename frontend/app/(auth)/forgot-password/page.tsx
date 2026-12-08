"use client"
import { useState } from "react"
import Link from "next/link"
import { apiRequest } from "@/lib/api"

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("")
  const [sent, setSent] = useState(false)
  const [loading, setLoading] = useState(false)

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setLoading(true)
    try {
      await apiRequest("/auth/forgot-password", undefined, {
        method: "POST",
        body: JSON.stringify({ email }),
      })
    } catch {
      // Deliberately ignored: the API answers identically for known and unknown
      // addresses, and surfacing an error here would leak that distinction.
    } finally {
      setLoading(false)
      setSent(true)
    }
  }

  if (sent) {
    return (
      <main className="min-h-screen flex flex-col items-center justify-center gap-4 p-8">
        <h1 className="text-2xl font-bold">Check your email</h1>
        <p className="text-gray-500 max-w-sm text-center">
          If an account exists for {email}, a password reset link is on its way. The link
          expires in one hour.
        </p>
        <Link href="/login" className="text-green-700 hover:underline text-sm">Back to login</Link>
      </main>
    )
  }

  return (
    <main className="min-h-screen flex items-center justify-center p-8">
      <form onSubmit={handleSubmit} className="w-full max-w-sm space-y-4">
        <h1 className="text-2xl font-bold text-center text-green-700">Reset your password</h1>
        <p className="text-sm text-gray-500 text-center">
          Enter your email and we&apos;ll send you a link to choose a new password.
        </p>
        <input
          type="email"
          required
          placeholder="Email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          className="w-full px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500"
        />
        <button
          type="submit"
          disabled={loading}
          className="w-full py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50"
        >
          {loading ? "Sending…" : "Send reset link"}
        </button>
        <p className="text-center text-sm text-gray-500">
          <Link href="/login" className="text-green-700 hover:underline">Back to login</Link>
        </p>
      </form>
    </main>
  )
}
