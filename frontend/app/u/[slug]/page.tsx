import { notFound } from "next/navigation"
import PublicProfile from "@/components/PublicProfile"
import type { Metadata } from "next"

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

async function getProfile(slug: string) {
  const res = await fetch(`${API_URL}/profiles/${slug}`, { next: { revalidate: 60 } })
  if (!res.ok) return null
  return res.json()
}

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const { slug } = await params
  const profile = await getProfile(slug)
  if (!profile) return { title: "Profile not found" }
  return {
    title: `${profile.user.name} on CreateThrough`,
    description: profile.bio || `${profile.user.name}'s personal brand profile`,
    openGraph: { images: [`/u/${slug}/og`] },
  }
}

export default async function ProfilePage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params
  const profile = await getProfile(slug)
  if (!profile) notFound()
  return <PublicProfile profile={profile} />
}
