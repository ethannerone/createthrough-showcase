// Inline so the mark inherits page styling and costs no extra request.
// Geometry matches public/brand/logo.svg — regenerate both together.
// For dark backgrounds use public/brand/logo-white.svg; the two greens are too
// close in value to separate against one.
export default function Logo({ className = "w-7 h-7" }: { className?: string }) {
  return (
    <svg viewBox="0 0 300 300" className={className} role="img" aria-label="CreateThrough">
      <path d="M 237.4 254.2 A 136 136 0 1 1 121.7 17.0 L 135.0 79.6 A 72 72 0 1 0 196.3 205.2 Z" fill="#16a34a" />
      <path d="M 121.7 17.0 A 136 136 0 0 1 237.4 45.8 L 196.3 94.8 A 72 72 0 0 0 135.0 79.6 Z" fill="#bbf7d0" />
    </svg>
  )
}
