import Link from "next/link"
import Logo from "@/components/brand/Logo"
import { LEGAL } from "@/lib/legal"

export default function LegalPage({
  title,
  children,
}: {
  title: string
  children: React.ReactNode
}) {
  return (
    <main className="max-w-2xl mx-auto px-6 py-12">
      <Link href="/" className="inline-flex items-center gap-2 text-sm text-gray-500 hover:text-black">
        <Logo className="w-5 h-5" />
        {LEGAL.productName}
      </Link>
      <h1 className="text-3xl font-bold mt-6 mb-2">{title}</h1>
      <p className="text-sm text-gray-500 mb-10">Last updated: {LEGAL.lastUpdated}</p>
      <div className="space-y-6 text-gray-700 leading-relaxed [&_h2]:text-xl [&_h2]:font-semibold [&_h2]:text-black [&_h2]:mt-10 [&_h2]:mb-3 [&_a]:text-green-700 [&_a]:underline">
        {children}
      </div>
    </main>
  )
}
