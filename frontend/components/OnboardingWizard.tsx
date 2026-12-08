"use client"
import { useState } from "react"
import { useRouter } from "next/navigation"
import { claimSlugAction } from "@/app/onboarding/actions"

const STEPS = ["Welcome", "Connect Platform", "Your Profile", "Done"]

const CONNECT_OPTIONS = [
  { platform: "linkedin", label: "LinkedIn", icon: "💼" },
  { platform: "youtube", label: "YouTube", icon: "🎥" },
  { platform: "instagram", label: "Instagram", icon: "📸" },
]

export default function OnboardingWizard() {
  const router = useRouter()
  const [step, setStep] = useState(0)
  const [slug, setSlug] = useState("")
  const [bio, setBio] = useState("")
  const [slugError, setSlugError] = useState("")
  const [loading, setLoading] = useState(false)

  async function handleClaimSlug() {
    if (!slug.match(/^[a-z0-9-]{3,30}$/)) {
      setSlugError("Use 3\u201330 lowercase letters, numbers, or hyphens.")
      return
    }
    setLoading(true)
    try {
      const result = await claimSlugAction(slug, bio)
      if (result.ok) {
        setStep(3)
      } else {
        setSlugError(result.status === 409 ? "That username is taken." : "Failed to save.")
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex flex-col items-center justify-center p-8 gap-8">
      <div className="flex gap-2">
        {STEPS.map((s, i) => (
          <div key={s} className={`h-2 w-16 rounded-full ${i <= step ? "bg-black" : "bg-gray-200"}`} />
        ))}
      </div>

      {step === 0 && (
        <div className="max-w-sm text-center space-y-4">
          <h1 className="text-2xl font-bold">Welcome to CreateThrough</h1>
          <p className="text-gray-500">Track your content consistency across YouTube, Instagram, and LinkedIn in one place.</p>
          <button onClick={() => setStep(1)} className="w-full py-2 bg-green-600 text-white rounded-lg">Get started</button>
        </div>
      )}

      {step === 1 && (
        <div className="max-w-sm text-center space-y-4">
          <h2 className="text-xl font-bold">Connect your first platform</h2>
          <p className="text-gray-500 text-sm">You can connect more later from the Connections page.</p>
          <div className="space-y-2">
            {/* These route handlers 302 to the platform's OAuth consent screen,
                which needs a full document navigation — next/link would try to
                client-side route and never leave the app. */}
            {CONNECT_OPTIONS.map((option) => (
              <a
                key={option.platform}
                href={`/api/connect/${option.platform}`}
                className="block w-full py-2 border rounded-lg text-left px-4 hover:bg-gray-50"
              >
                {option.icon} Connect {option.label}
              </a>
            ))}
          </div>
          <button onClick={() => setStep(2)} className="w-full py-2 bg-green-600 text-white rounded-lg">Continue</button>
          <button onClick={() => router.push("/dashboard")} className="text-sm text-gray-400 underline">Skip for now</button>
        </div>
      )}

      {step === 2 && (
        <div className="max-w-sm w-full space-y-4">
          <h2 className="text-xl font-bold text-center">Claim your public profile</h2>
          <p className="text-sm text-gray-500 text-center">Your profile: <strong>createthrough.com/u/{slug || "yourname"}</strong></p>
          <input type="text" placeholder="yourname" value={slug}
            onChange={(e) => { setSlug(e.target.value.toLowerCase()); setSlugError("") }}
            className="w-full px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500" />
          {slugError && <p className="text-red-500 text-sm">{slugError}</p>}
          <textarea placeholder="Short bio (optional)" value={bio}
            onChange={(e) => setBio(e.target.value)}
            className="w-full px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500 resize-none" rows={3} />
          <button onClick={handleClaimSlug} disabled={loading} className="w-full py-2 bg-green-600 text-white rounded-lg disabled:opacity-50">
            {loading ? "Saving\u2026" : "Save profile"}
          </button>
          <button onClick={() => router.push("/dashboard")} className="w-full text-sm text-gray-400 underline">Skip</button>
        </div>
      )}

      {step === 3 && (
        <div className="max-w-sm text-center space-y-4">
          <h2 className="text-xl font-bold">You&apos;re all set!</h2>
          <p className="text-gray-500">Your profile is live at <strong>createthrough.com/u/{slug}</strong></p>
          <button onClick={() => router.push("/dashboard")} className="w-full py-2 bg-green-600 text-white rounded-lg">Go to dashboard</button>
        </div>
      )}
    </div>
  )
}
