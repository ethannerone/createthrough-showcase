import { ImageResponse } from "@vercel/og"
import { NextRequest } from "next/server"

export const runtime = "edge"

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

export async function GET(
  _req: NextRequest,
  { params }: { params: Promise<{ slug: string }> }
) {
  const { slug } = await params
  const res = await fetch(`${API_URL}/profiles/${slug}`)
  if (!res.ok) {
    return new ImageResponse(
      <div style={{ display: "flex", width: "100%", height: "100%", background: "#fff", alignItems: "center", justifyContent: "center" }}>
        <span style={{ fontSize: 32 }}>Profile not found</span>
      </div>,
      { width: 1200, height: 630 }
    )
  }
  const profile = await res.json()
  const isDark = profile.theme === "dark"

  return new ImageResponse(
    <div style={{
      display: "flex", flexDirection: "column", width: "100%", height: "100%",
      background: isDark ? "#111827" : "#ffffff",
      color: isDark ? "#ffffff" : "#111827",
      alignItems: "center", justifyContent: "center", gap: 16, padding: 64,
    }}>
      <div style={{ fontSize: 48, fontWeight: 700 }}>{profile.user.name}</div>
      {profile.bio && <div style={{ fontSize: 24, opacity: 0.6, textAlign: "center" }}>{profile.bio}</div>}
      {profile.show_streak && (
        <div style={{
          display: "flex", gap: 8, alignItems: "center",
          background: isDark ? "#1f2937" : "#f3f4f6",
          padding: "12px 24px", borderRadius: 12, fontSize: 20,
        }}>
          <span style={{ fontWeight: 700 }}>— day streak</span>
          <span style={{ opacity: 0.5, fontSize: 16 }}>on CreateThrough</span>
        </div>
      )}
      <div style={{
        display: "flex", marginTop: 16,
        background: isDark ? "#1f2937" : "#f9fafb",
        padding: "12px 28px", borderRadius: 12, fontSize: 16, opacity: 0.6,
      }}>
        createthrough.com/u/{profile.slug}
      </div>
    </div>,
    { width: 1200, height: 630 }
  )
}
