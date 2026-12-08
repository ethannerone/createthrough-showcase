"use client"
import { useState } from "react"
import { useRouter } from "next/navigation"
import { signIn } from "next-auth/react"
import Link from "next/link"
import { apiRequest, ApiError } from "@/lib/api"

// The API is the authority on what a valid password is, and it rejects with a
// 422 whose body says exactly why. Showing "Signup failed — try again." for
// every non-409 hid that, so a password the form accepted but the API refused
// looked like an outage.
function signupErrorMessage(err: unknown): string {
  if (!(err instanceof ApiError)) return "Signup failed — check your connection and try again."
  if (err.status === 409) return "Email already registered"
  if (err.status === 429) return "Too many attempts. Wait a few minutes and try again."
  if (err.status === 422) {
    try {
      const detail = JSON.parse(err.message)?.detail
      const first = Array.isArray(detail) ? detail[0]?.msg : detail
      if (typeof first === "string") return first.replace(/^Value error, /, "")
    } catch {
      // fall through to the generic message below
    }
    return "That email or password wasn't accepted."
  }
  return "Signup failed — try again."
}

export default function SignupPage() {
  const router = useRouter()
  const [name, setName] = useState("")
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [error, setError] = useState("")
  const [loading, setLoading] = useState(false)

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setLoading(true)
    setError("")
    try {
      await apiRequest("/auth/signup", undefined, {
        method: "POST",
        body: JSON.stringify({ name, email, password }),
      })
      const res = await signIn("credentials", { email, password, redirect: false })
      if (res?.error) {
        setError("Signup succeeded but login failed — try logging in manually.")
      } else {
        router.push("/onboarding")
      }
    } catch (err) {
      setError(signupErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-8">
      <div className="w-full max-w-sm space-y-6 bg-white rounded-2xl shadow-sm border border-green-100 p-8">
        <h1 className="text-2xl font-bold text-center text-green-700">Create your CreateThrough account</h1>
        <form onSubmit={handleSubmit} className="space-y-4">
          <input type="text" placeholder="Your name" value={name}
            onChange={(e) => setName(e.target.value)}
            className="w-full px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500" required />
          <input type="email" placeholder="Email" value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500" required />
          <input type="password" placeholder="Password (min 12 characters)" value={password}
            onChange={(e) => setPassword(e.target.value)}
            minLength={12}
            className="w-full px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500" required />
          {error && <p className="text-red-500 text-sm">{error}</p>}
          <p className="text-xs text-gray-500 text-center">
            By creating an account you agree to our 
            <Link href="/terms" className="underline">Terms of Service</Link> and 
            <Link href="/privacy" className="underline">Privacy Policy</Link>.
          </p>
          <button type="submit" disabled={loading}
            className="w-full py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50">
            {loading ? "Creating account\u2026" : "Create account"}
          </button>
        </form>
        <button onClick={() => signIn("google", { callbackUrl: "/onboarding" })}
          className="w-full py-2 border rounded-lg hover:bg-gray-50">
          Continue with Google
        </button>
        <p className="text-center text-sm text-gray-500">
          Have an account? <Link href="/login" className="underline">Log in</Link>
        </p>
      </div>
    </div>
  )
}
