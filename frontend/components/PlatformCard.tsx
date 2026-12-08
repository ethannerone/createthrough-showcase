"use client"
import { useState } from "react"
import { disconnectPlatform, syncNow } from "@/app/connections/actions"

interface Connection {
  platform: string
  status: string
  platform_username: string | null
  last_synced_at: string | null
  post_count: number
  can_publish: boolean
  token_expires_at: string | null
}

const PLATFORM_LABELS: Record<string, string> = {
  youtube: "YouTube",
  instagram: "Instagram",
  linkedin: "LinkedIn",
}

const PLATFORM_ICONS: Record<string, string> = {
  youtube: "▶",
  instagram: "◈",
  linkedin: "in",
}

interface Props {
  platform: string
  connection: Connection | null
  isLinkedIn?: boolean
}

export default function PlatformCard({ platform, connection, isLinkedIn }: Props) {
  const [syncing, setSyncing] = useState(false)
  const [disconnecting, setDisconnecting] = useState(false)
  // Clock snapshot at mount keeps render pure (react-hooks/purity).
  const [now] = useState(() => Date.now())
  const label = PLATFORM_LABELS[platform] || platform
  const icon = PLATFORM_ICONS[platform] || "●"
  const isError = connection?.status === "error"
  const isConnected = !!connection && !isError

  async function handleSync() {
    setSyncing(true)
    try { await syncNow(platform) } finally { setSyncing(false) }
  }

  async function handleDisconnect() {
    setDisconnecting(true)
    try { await disconnectPlatform(platform) } finally { setDisconnecting(false) }
  }

  const canPublish = !!connection?.can_publish
  const expiresSoon =
    canPublish && !!connection?.token_expires_at &&
    new Date(connection.token_expires_at).getTime() - now < 7 * 86400000

  return (
    <div className="bg-white border border-gray-100 rounded-xl p-6 space-y-4 shadow-sm">
      <div className="flex items-center gap-3">
        <span className="text-2xl">{icon}</span>
        <div>
          <h3 className="font-semibold">{label}</h3>
          {isConnected && (
            <p className="text-sm text-gray-500">
              {connection.platform_username ? `${connection.platform_username} · ` : ""}
              {connection.post_count} posts
              {isLinkedIn && !canPublish ? " · publishing not connected" : ""}
            </p>
          )}
          {isError && <p className="text-sm text-red-500">Reconnect required</p>}
          {!isError && expiresSoon && (
            <p className="text-sm text-amber-600">Access expires soon — reconnect to keep publishing</p>
          )}
          {!connection && <p className="text-sm text-gray-400">Not connected</p>}
        </div>
      </div>

      {isConnected && connection.last_synced_at && (
        <p className="text-xs text-gray-400">
          Last synced: {new Date(connection.last_synced_at).toLocaleString()}
        </p>
      )}

      <div className="flex gap-2 flex-wrap">
        {/* Primary connect action: OAuth for every platform. For LinkedIn this
            enables publishing; history still comes from manual/CSV import. */}
        {!isError && !canPublish && (
          <a
            href={`/api/connect/${platform}`}
            className="px-4 py-2 bg-green-600 text-white text-sm rounded-lg hover:bg-green-700"
          >
            {isLinkedIn && connection ? "Connect for publishing" : `Connect ${label}`}
          </a>
        )}
        {(isError || expiresSoon) && (
          <a
            href={`/api/connect/${platform}`}
            className="px-4 py-2 bg-red-600 text-white text-sm rounded-lg hover:bg-red-700"
          >
            Reconnect
          </a>
        )}
        {isLinkedIn && (
          <a href="/connections/linkedin" className="px-4 py-2 border text-sm rounded-lg hover:bg-gray-50">
            {connection ? "Add more posts" : "Import history"}
          </a>
        )}
        {isConnected && !isLinkedIn && (
          <button
            onClick={handleSync}
            disabled={syncing}
            className="px-4 py-2 border text-sm rounded-lg hover:bg-gray-50 disabled:opacity-50"
          >
            {syncing ? "Syncing…" : "Sync now"}
          </button>
        )}
        {connection && (canPublish || !isLinkedIn) && (
          <button
            onClick={handleDisconnect}
            disabled={disconnecting}
            className="px-4 py-2 border border-red-200 text-red-600 text-sm rounded-lg hover:bg-red-50 disabled:opacity-50"
          >
            {disconnecting ? "Disconnecting…" : "Disconnect"}
          </button>
        )}
      </div>
    </div>
  )
}
