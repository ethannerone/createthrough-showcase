import Link from "next/link"

interface Plan {
  name: string
  price: string
  cadence: string
  summary: string
  features: string[]
  cta: string
  href: string
  highlighted?: boolean
}

const PLANS: Plan[] = [
  {
    name: "Free",
    price: "$0",
    cadence: "forever",
    summary: "The full picture of what you've published.",
    features: [
      "Connect LinkedIn, YouTube and Instagram",
      "Import your publishing history",
      "Topic coverage map and gap analysis",
      "Cadence tracking and streaks",
      "AI content suggestions",
      "Public profile page",
    ],
    cta: "Get started",
    href: "/signup",
  },
  {
    name: "Premium",
    price: "$19",
    cadence: "per month",
    summary: "Everything in Free, plus publishing.",
    features: [
      "Schedule and publish to all three platforms",
      "Content pipeline from idea to published",
      "Higher AI suggestion limits",
      "No ads",
    ],
    cta: "Start with Premium",
    href: "/signup",
    highlighted: true,
  },
  {
    name: "Team",
    price: "Custom",
    cadence: "per month",
    summary: "For agencies and teams publishing together.",
    features: [
      "Everything in Premium for every member",
      "Team coverage across all members",
      "Coaching prompts when someone goes quiet",
      "Shared topic pillars",
    ],
    cta: "Get in touch",
    href: "mailto:support@createthrough.com?subject=CreateThrough%20for%20teams",
  },
]

export default function PricingTable() {
  return (
    <div className="grid gap-6 md:grid-cols-3">
      {PLANS.map((plan) => (
        <div
          key={plan.name}
          className={`rounded-2xl border p-6 flex flex-col bg-white ${
            plan.highlighted ? "border-green-500 shadow-md ring-1 ring-green-200" : "border-green-100 shadow-sm"
          }`}
        >
          <h3 className="font-semibold text-lg">{plan.name}</h3>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-3xl font-bold">{plan.price}</span>
            <span className="text-sm text-gray-500">{plan.cadence}</span>
          </div>
          <p className="mt-3 text-sm text-gray-600">{plan.summary}</p>

          <ul className="mt-6 space-y-2 flex-1">
            {plan.features.map((feature) => (
              <li key={feature} className="flex gap-2 text-sm text-gray-700">
                <span aria-hidden className="text-green-600 shrink-0">✓</span>
                <span>{feature}</span>
              </li>
            ))}
          </ul>

          <Link
            href={plan.href}
            className={`mt-6 text-center px-6 py-2 rounded-lg font-medium ${
              plan.highlighted
                ? "bg-green-600 text-white hover:bg-green-700"
                : "border border-green-600 text-green-700 hover:bg-green-50"
            }`}
          >
            {plan.cta}
          </Link>
        </div>
      ))}
    </div>
  )
}
