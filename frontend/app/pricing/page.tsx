import type { Metadata } from "next"
import Link from "next/link"
import MarketingNav from "@/components/marketing/MarketingNav"
import MarketingFooter from "@/components/marketing/MarketingFooter"
import PricingTable from "@/components/marketing/PricingTable"

export const metadata: Metadata = {
  title: "Pricing — CreateThrough",
  description:
    "Free analytics for your whole publishing history. Premium adds scheduling and publishing across LinkedIn, YouTube and Instagram.",
}

const FAQ = [
  {
    q: "Can I change plans later?",
    a: "Yes, from Settings. Upgrades take effect immediately; cancellations run to the end of the period you've already paid for.",
  },
  {
    q: "What happens if I cancel?",
    a: "You keep your account and all of your analytics on the free plan. Only scheduling and publishing switch off.",
  },
  {
    q: "Do you offer refunds?",
    a: "Email us within 30 days of a charge and we'll sort it out.",
  },
]

export default function PricingPage() {
  return (
    <div className="min-h-screen flex flex-col">
      <MarketingNav />

      <main className="flex-1 max-w-5xl mx-auto px-6 w-full">
        <div className="pt-16 pb-10 text-center">
          <h1 className="text-4xl font-bold tracking-tight">Pricing</h1>
          <p className="mt-4 text-gray-600 max-w-xl mx-auto">
            The analytics are free — coverage mapping, cadence, suggestions and your public
            profile. You pay when you want to publish from here too.
          </p>
        </div>

        <PricingTable />

        <div className="py-16 max-w-2xl mx-auto">
          <dl className="space-y-8">
            {FAQ.map((item) => (
              <div key={item.q}>
                <dt className="font-semibold">{item.q}</dt>
                <dd className="mt-2 text-gray-600 leading-relaxed">{item.a}</dd>
              </div>
            ))}
          </dl>
          <p className="mt-10 text-center text-sm text-gray-500">
            Still deciding?{" "}
            <Link href="/signup" className="text-green-700 underline">Start on the free plan</Link>{" "}
            and upgrade whenever it&apos;s useful.
          </p>
        </div>
      </main>

      <MarketingFooter />
    </div>
  )
}
