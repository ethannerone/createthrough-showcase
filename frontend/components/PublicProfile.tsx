import Image from "next/image"

interface Profile {
  slug: string
  bio?: string
  theme: string
  show_streak: boolean
  show_pillars: boolean
  user: { name: string; avatar_url?: string }
}

const PLATFORM_BADGES = [
  { label: "YouTube", icon: "▶" },
  { label: "Instagram", icon: "◈" },
  { label: "LinkedIn", icon: "in" },
]

export default function PublicProfile({ profile }: { profile: Profile }) {
  const isDark = profile.theme === "dark"
  const muted = isDark ? "text-gray-500" : "text-gray-400"
  const card = isDark ? "bg-gray-800" : "bg-gray-50"

  return (
    <div className={`min-h-screen flex flex-col items-center py-16 px-4 ${isDark ? "bg-gray-900 text-white" : "bg-white text-gray-900"}`}>
      <div className="max-w-md w-full space-y-6">
        {profile.user.avatar_url && (
          <Image src={profile.user.avatar_url} alt="" width={80} height={80} className="rounded-full mx-auto" />
        )}
        <h1 className="text-2xl font-bold text-center">{profile.user.name}</h1>
        {profile.bio && <p className={`text-center ${muted}`}>{profile.bio}</p>}

        {/* Platform badges — populated in sub-project 2 */}
        <div className="flex justify-center gap-2">
          {PLATFORM_BADGES.map((p) => (
            <span
              key={p.label}
              className={`px-3 py-1 rounded-full text-xs font-medium ${card} ${muted}`}
              title={p.label}
            >
              {p.icon} {p.label}
            </span>
          ))}
        </div>

        {profile.show_streak && (
          <div className={`rounded-xl p-4 text-center ${card}`}>
            <p className={`text-sm ${muted}`}>Consistency streak</p>
            <p className="text-3xl font-bold mt-1">— days</p>
            <p className={`text-xs ${muted} mt-1`}>Analytics coming soon</p>
          </div>
        )}

        {profile.show_pillars && (
          <div className={`rounded-xl p-4 ${card}`}>
            <p className={`text-sm font-medium mb-3`}>Content pillars</p>
            <p className={`text-xs ${muted}`}>Pillar analytics coming soon</p>
          </div>
        )}

        <footer className={`text-center text-xs ${muted}`}>
          <a href="https://createthrough.com" className="hover:underline">Built with CreateThrough</a>
        </footer>
      </div>
    </div>
  )
}
