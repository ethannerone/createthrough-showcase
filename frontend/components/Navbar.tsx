import { auth, signOut } from "@/auth"
import Link from "next/link"
import Logo from "@/components/brand/Logo"
import { apiRequest } from "@/lib/api"

const TIER_BADGE: Record<string, string> = {
  free: "bg-gray-100 text-gray-600",
  premium: "bg-yellow-100 text-yellow-700",
  team: "bg-blue-100 text-blue-700",
}

export default async function Navbar() {
  const session = await auth()
  const tier = session?.tier ?? "free"
  const token = session?.accessToken as string

  let isTeamOwner = false
  if (token) {
    try {
      await apiRequest("/team/analytics", token)
      isTeamOwner = true
    } catch {}
  }

  return (
    <nav className="h-14 border-b border-green-100 bg-white flex items-center px-6 gap-4">
      <Link href="/dashboard" className="flex items-center gap-2 font-bold text-lg text-green-700">
        <Logo className="w-6 h-6" />
        CreateThrough
      </Link>
      <div className="flex-1" />
      {session && (
        <>
          <span className={`text-xs px-2 py-1 rounded-full font-medium ${TIER_BADGE[tier] ?? TIER_BADGE.free}`}>
            {tier}
          </span>
          <Link href="/posts" className="text-sm text-gray-600 hover:text-green-700">Posts</Link>
          <Link href="/connections" className="text-sm text-gray-600 hover:text-green-700">Connections</Link>
          {tier !== "free" && (
            <Link href="/composer" className="text-sm text-gray-600 hover:text-green-700">Composer</Link>
          )}
          {isTeamOwner && (
            <Link href="/dashboard/team" className="text-sm text-gray-600 hover:text-green-700">Team</Link>
          )}
          <Link href="/settings" className="text-sm text-gray-600 hover:text-green-700">Settings</Link>
          <form action={async () => { "use server"; await signOut({ redirectTo: "/" }) }}>
            <button type="submit" className="text-sm text-gray-600 hover:text-green-700">Sign out</button>
          </form>
        </>
      )}
    </nav>
  )
}
