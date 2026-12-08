import { auth } from "@/auth"
import { redirect } from "next/navigation"
import { apiRequest } from "@/lib/api"
import PlatformCard from "@/components/PlatformCard"

const PLATFORMS = ["youtube", "instagram", "linkedin"]

interface Connection {
  platform: string
  status: string
  platform_username: string | null
  last_synced_at: string | null
  post_count: number
  can_publish: boolean
  token_expires_at: string | null
}

export default async function ConnectionsPage({
  searchParams,
}: {
  searchParams: Promise<{ connected?: string; error?: string }>
}) {
  const session = await auth()
  if (!session) redirect("/login")

  const params = await searchParams
  const VALID_PLATFORMS = ["youtube", "instagram", "linkedin"]
  const rawConnected = params.connected
  const justConnected = rawConnected && VALID_PLATFORMS.includes(rawConnected) ? rawConnected : null
  const denied = params.error === "linkedin_denied"

  const token = session.accessToken as string
  let connections: Connection[] = []
  try {
    connections = await apiRequest<Connection[]>("/connections", token)
  } catch {}

  const connectionMap = Object.fromEntries(connections.map((c) => [c.platform, c]))

  return (
    <div className="max-w-2xl mx-auto space-y-6 py-8">
      <h1 className="text-2xl font-bold">Platform Connections</h1>

      {denied && (
        <div className="bg-amber-50 border border-amber-200 text-amber-800 px-4 py-3 rounded-lg text-sm">
          LinkedIn connection was cancelled. You can try again whenever you like.
        </div>
      )}

      {justConnected && (
        <div className="bg-green-50 border border-green-200 text-green-800 px-4 py-3 rounded-lg text-sm">
          {justConnected.charAt(0).toUpperCase() + justConnected.slice(1)} connected successfully!
        </div>
      )}

      <div className="space-y-4">
        {PLATFORMS.map((platform) => (
          <PlatformCard
            key={platform}
            platform={platform}
            connection={connectionMap[platform] ?? null}
            isLinkedIn={platform === "linkedin"}
          />
        ))}
      </div>
    </div>
  )
}
