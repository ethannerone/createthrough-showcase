import Link from "next/link"
import Logo from "@/components/brand/Logo"

export default function MarketingNav() {
  return (
    <header className="h-16 flex items-center px-6 max-w-5xl mx-auto w-full gap-6">
      <Link href="/" className="flex items-center gap-2 font-bold text-lg text-green-700">
        <Logo className="w-7 h-7" />
        CreateThrough
      </Link>
      <div className="flex-1" />
      <Link href="/pricing" className="text-sm text-gray-600 hover:text-green-700">Pricing</Link>
      <Link href="/login" className="text-sm text-gray-600 hover:text-green-700">Log in</Link>
      <Link
        href="/signup"
        className="text-sm px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700"
      >
        Sign up
      </Link>
    </header>
  )
}
