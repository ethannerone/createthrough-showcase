import Link from "next/link"
import { LEGAL } from "@/lib/legal"

export default function MarketingFooter() {
  return (
    <footer className="border-t border-green-100 bg-white">
      <div className="max-w-5xl mx-auto px-6 py-8 flex flex-col sm:flex-row gap-4 justify-between items-center text-sm text-gray-500">
        <p>© {new Date().getFullYear()} {LEGAL.productName}</p>
        <nav className="flex gap-6">
          <Link href="/pricing" className="hover:text-green-700">Pricing</Link>
          <Link href="/terms" className="hover:text-green-700">Terms</Link>
          <Link href="/privacy" className="hover:text-green-700">Privacy</Link>
          <Link href="/data-deletion" className="hover:text-green-700">Data deletion</Link>
        </nav>
      </div>
    </footer>
  )
}
