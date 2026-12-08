"use client"
import { useEffect } from "react"

declare global {
  interface Window { adsbygoogle: Record<string, unknown>[] }
}

export default function AdSlot() {
  const enabled = !!process.env.NEXT_PUBLIC_ADSENSE_CLIENT

  useEffect(() => {
    if (!enabled) return
    try {
      (window.adsbygoogle = window.adsbygoogle || []).push({})
    } catch {}
  }, [enabled])

  if (!enabled) return null

  return (
    <div className="w-full">
      <ins className="adsbygoogle" style={{ display: "block" }}
        data-ad-client={process.env.NEXT_PUBLIC_ADSENSE_CLIENT}
        data-ad-slot={process.env.NEXT_PUBLIC_ADSENSE_SLOT}
        data-ad-format="auto"
        data-full-width-responsive="true" />
    </div>
  )
}
