"use client"
import { useState } from "react"
import { useRouter } from "next/navigation"
import { signOut } from "next-auth/react"
import { updateNameAction, updateCadenceGoalAction, getPortalUrlAction, getCheckoutUrlAction, deleteAccountAction } from "./actions"

interface User {
  id: string
  email: string
  name: string
  tier: string
  avatar_url?: string
  cadence_goal_per_week: number
}

export default function SettingsClient({ user }: { user: User }) {
  const [name, setName] = useState(user.name)
  const [cadence, setCadence] = useState(user.cadence_goal_per_week)
  const [saved, setSaved] = useState(false)
  const [cadenceSaved, setCadenceSaved] = useState(false)
  const [loading, setLoading] = useState(false)
  const [nameError, setNameError] = useState("")
  const [cadenceError, setCadenceError] = useState("")
  const [billingError, setBillingError] = useState("")
  const [confirmEmail, setConfirmEmail] = useState("")
  const [deleting, setDeleting] = useState(false)
  const [deleteError, setDeleteError] = useState("")
  const [showDelete, setShowDelete] = useState(false)
  const router = useRouter()

  async function saveName() {
    setLoading(true)
    setNameError("")
    try {
      await updateNameAction(name)
      setSaved(true)
      setTimeout(() => setSaved(false), 2000)
    } catch {
      setNameError("Failed to save. Try again.")
    } finally {
      setLoading(false)
    }
  }

  async function saveCadence() {
    setCadenceError("")
    const val = Number(cadence)
    if (!val || val < 1) { setCadenceError("Must be at least 1."); return }
    try {
      await updateCadenceGoalAction(val)
      setCadenceSaved(true)
      setTimeout(() => setCadenceSaved(false), 2000)
    } catch {
      setCadenceError("Failed to save. Try again.")
    }
  }

  async function openBillingPortal() {
    setBillingError("")
    const res = await getPortalUrlAction()
    if (res.ok) router.push(res.url)
    else setBillingError(res.message)
  }

  async function upgradeToPremium() {
    setBillingError("")
    const res = await getCheckoutUrlAction("premium")
    if (res.ok) router.push(res.url)
    else setBillingError(res.message)
  }

  async function handleDelete() {
    setDeleteError("")
    setDeleting(true)
    const result = await deleteAccountAction(confirmEmail)
    if (result.ok) {
      // The account is gone; the session token now points at nothing.
      await signOut({ callbackUrl: "/" })
      return
    }
    setDeleteError(result.message)
    setDeleting(false)
  }

  return (
    <div className="max-w-lg mx-auto space-y-8 py-8">
      <h1 className="text-2xl font-bold">Settings</h1>

      <section className="space-y-4">
        <h2 className="text-lg font-semibold">Profile</h2>
        <div className="space-y-2">
          <label className="text-sm text-gray-600">Display name</label>
          <input value={name} onChange={(e) => setName(e.target.value)}
            className="w-full px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500" />
        </div>
        <button onClick={saveName} disabled={loading}
          className="px-6 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50">
          {saved ? "Saved!" : loading ? "Saving…" : "Save changes"}
        </button>
        {nameError && <p className="text-red-500 text-sm">{nameError}</p>}
      </section>

      <section className="space-y-4">
        <h2 className="text-lg font-semibold">Cadence goal</h2>
        <p className="text-sm text-gray-500">Target posts per week for your streak and dashboard.</p>
        <div className="flex items-center gap-3">
          <input
            type="number"
            min={1}
            value={cadence}
            onChange={(e) => setCadence(Number(e.target.value))}
            className="w-24 px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500"
          />
          <span className="text-sm text-gray-500">posts / week</span>
        </div>
        <button onClick={saveCadence}
          className="px-6 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700">
          {cadenceSaved ? "Saved!" : "Save cadence"}
        </button>
        {cadenceError && <p className="text-red-500 text-sm">{cadenceError}</p>}
      </section>

      <section className="space-y-4">
        <h2 className="text-lg font-semibold">Billing</h2>
        {billingError && <p className="text-red-500 text-sm">{billingError}</p>}
        <p className="text-sm text-gray-500">Current plan: <strong>{user.tier}</strong></p>
        {user.tier === "free" ? (
          <button onClick={upgradeToPremium}
            className="px-6 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700">
            Upgrade to Premium — $19/mo
          </button>
        ) : (
          <button onClick={openBillingPortal}
            className="px-6 py-2 border rounded-lg hover:bg-gray-50">
            Manage subscription
          </button>
        )}
      </section>

      <section className="space-y-4 border-t pt-8">
        <h2 className="text-lg font-semibold text-red-700">Delete account</h2>
        <p className="text-sm text-gray-500">
          Permanently deletes your profile, posts, topics, ideas, scheduled posts and every
          platform connection. Any active subscription is cancelled. This cannot be undone.
        </p>

        {!showDelete ? (
          <button
            onClick={() => setShowDelete(true)}
            className="px-6 py-2 border border-red-200 text-red-600 rounded-lg hover:bg-red-50"
          >
            Delete my account
          </button>
        ) : (
          <div className="space-y-3 bg-red-50 border border-red-200 rounded-lg p-4">
            <label className="block text-sm text-red-900">
              Type <strong>{user.email}</strong> to confirm.
            </label>
            <input
              value={confirmEmail}
              onChange={(e) => setConfirmEmail(e.target.value)}
              placeholder={user.email}
              className="w-full px-4 py-2 border border-red-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-red-400"
            />
            {deleteError && <p className="text-red-600 text-sm">{deleteError}</p>}
            <div className="flex gap-2">
              <button
                onClick={handleDelete}
                disabled={deleting || confirmEmail.trim().toLowerCase() !== user.email.toLowerCase()}
                className="px-6 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 disabled:opacity-40"
              >
                {deleting ? "Deleting…" : "Permanently delete"}
              </button>
              <button
                onClick={() => { setShowDelete(false); setConfirmEmail(""); setDeleteError("") }}
                className="px-6 py-2 border rounded-lg hover:bg-white"
              >
                Cancel
              </button>
            </div>
          </div>
        )}
      </section>
    </div>
  )
}
