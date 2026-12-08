import type { Metadata } from "next"
import Link from "next/link"
import MarketingNav from "@/components/marketing/MarketingNav"
import MarketingFooter from "@/components/marketing/MarketingFooter"
import PricingTable from "@/components/marketing/PricingTable"

export const metadata: Metadata = {
  title: "CreateThrough — See what your content adds up to",
  description:
    "Track publishing cadence and topic coverage across LinkedIn, YouTube and Instagram. Find the gaps in what you're known for, and close them.",
}

const STEPS = [
  {
    title: "Connect and import",
    body: "Link LinkedIn, YouTube and Instagram, or upload your LinkedIn data export. Your dashboard starts with your real history, not an empty calendar.",
  },
  {
    title: "Define your pillars",
    body: "Name the three or four topics you want to be known for. Every post you've published gets tagged against them.",
  },
  {
    title: "Close the gaps",
    body: "The coverage map shows which pillars you're under-publishing on. Suggestions are generated from those gaps, not from a blank prompt box.",
  },
]

// Google's OAuth verification review reads this page to confirm the app's
// identity, its functionality, and why each scope is needed. Keep the data
// explanations specific and current.
const PLATFORMS = [
  {
    name: "LinkedIn",
    what: "Connect your account to publish and schedule posts directly. Your publishing history comes from LinkedIn's own data export, which you upload — LinkedIn does not offer an API for reading your past posts.",
  },
  {
    name: "YouTube",
    what: "We request read-only access to your YouTube account so we can import your own videos and their public view, like and comment counts into your dashboard. We never upload, modify or delete anything on your channel.",
  },
  {
    name: "Instagram",
    what: "For Business and Creator accounts, we import your own posts and their metrics, and publish posts you schedule. Personal Instagram accounts aren't supported by Instagram's API.",
  },
]

const FAQ = [
  {
    q: "How is this different from Buffer or Hootsuite?",
    a: "Those are schedulers — they help you publish the next post. CreateThrough looks at everything you've already published and tells you what it adds up to: which topics you're covering, which you've quietly dropped, and how consistent you've actually been. Scheduling is here too, but it's the second thing, not the first.",
  },
  {
    q: "Do I need to connect all three platforms?",
    a: "No. One is enough to get a useful picture, and most people start with LinkedIn. You can add the others whenever you like.",
  },
  {
    q: "What happens to my data?",
    a: "It's used to show you your own analytics, generate your suggestions, and publish the posts you schedule. We don't sell it, share it with advertisers, or use it to build profiles for anyone else. Platform access tokens are encrypted before they're stored. You can delete your account and everything in it at any time, from Settings.",
  },
  {
    q: "Can I get my history in if I've been posting for years?",
    a: "Yes — that's the point. YouTube and Instagram sync automatically, and LinkedIn history comes in through your data export. Day one shows you years of context rather than a blank slate.",
  },
  {
    q: "Is there a free plan?",
    a: "Yes, and it includes the whole analytics side: coverage mapping, cadence tracking, AI suggestions and a public profile. Premium adds scheduling and publishing.",
  },
]

export default function Home() {
  return (
    <div className="min-h-screen flex flex-col">
      <MarketingNav />

      <main className="flex-1">
        <section className="max-w-3xl mx-auto px-6 pt-16 pb-20 text-center">
          <h1 className="text-4xl sm:text-5xl font-bold tracking-tight text-gray-900">
            See what your content adds up to
          </h1>
          <p className="mt-6 text-lg text-gray-600 leading-relaxed">
            CreateThrough tracks what you publish across LinkedIn, YouTube and Instagram,
            maps it against the topics you want to be known for, and shows you what&apos;s
            missing.
          </p>
          <div className="mt-8 flex gap-4 justify-center flex-wrap">
            <Link
              href="/signup"
              className="px-6 py-3 bg-green-600 text-white rounded-lg font-medium hover:bg-green-700"
            >
              Start free
            </Link>
            <Link
              href="/pricing"
              className="px-6 py-3 border border-green-600 text-green-700 rounded-lg font-medium hover:bg-green-50"
            >
              See pricing
            </Link>
          </div>
          <p className="mt-4 text-sm text-gray-500">
            Free plan, no card required.
          </p>
        </section>

        <section className="bg-white border-y border-green-100">
          <div className="max-w-5xl mx-auto px-6 py-16">
            <h2 className="text-2xl font-bold text-center">
              Most tools help you publish the next post
            </h2>
            <p className="mt-4 text-gray-600 text-center max-w-2xl mx-auto leading-relaxed">
              Almost none of them can tell you whether the last fifty added up to anything.
              You end up posting steadily about one topic and forgetting the other three
              entirely — and nothing in your scheduler notices.
            </p>

            <div className="mt-12 grid gap-8 md:grid-cols-3">
              {STEPS.map((step, i) => (
                <div key={step.title}>
                  <div className="w-8 h-8 rounded-full bg-green-100 text-green-700 font-semibold flex items-center justify-center">
                    {i + 1}
                  </div>
                  <h3 className="mt-4 font-semibold">{step.title}</h3>
                  <p className="mt-2 text-sm text-gray-600 leading-relaxed">{step.body}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="max-w-5xl mx-auto px-6 py-16">
          <h2 className="text-2xl font-bold text-center">What we connect to, and why</h2>
          <p className="mt-3 text-gray-600 text-center max-w-2xl mx-auto">
            Each connection is optional, and you can disconnect it at any time.
          </p>

          <div className="mt-10 grid gap-6 md:grid-cols-3">
            {PLATFORMS.map((platform) => (
              <div key={platform.name} className="bg-white border border-green-100 rounded-2xl p-6 shadow-sm">
                <h3 className="font-semibold">{platform.name}</h3>
                <p className="mt-3 text-sm text-gray-600 leading-relaxed">{platform.what}</p>
              </div>
            ))}
          </div>

          <p className="mt-8 text-sm text-gray-500 text-center max-w-2xl mx-auto">
            CreateThrough&apos;s use and transfer of information received from Google APIs
            adheres to the{" "}
            <a
              href="https://developers.google.com/terms/api-services-user-data-policy"
              target="_blank"
              rel="noreferrer"
              className="text-green-700 underline"
            >
              Google API Services User Data Policy
            </a>
            , including the Limited Use requirements. Read the full{" "}
            <Link href="/privacy" className="text-green-700 underline">Privacy Policy</Link>.
          </p>
        </section>

        <section id="pricing" className="bg-white border-y border-green-100">
          <div className="max-w-5xl mx-auto px-6 py-16">
            <h2 className="text-2xl font-bold text-center">Pricing</h2>
            <p className="mt-3 text-gray-600 text-center">
              The analytics are free. You pay when you want to publish from here too.
            </p>
            <div className="mt-10">
              <PricingTable />
            </div>
          </div>
        </section>

        <section className="max-w-3xl mx-auto px-6 py-16">
          <h2 className="text-2xl font-bold text-center">Questions</h2>
          <dl className="mt-10 space-y-8">
            {FAQ.map((item) => (
              <div key={item.q}>
                <dt className="font-semibold">{item.q}</dt>
                <dd className="mt-2 text-gray-600 leading-relaxed">{item.a}</dd>
              </div>
            ))}
          </dl>
        </section>

        <section className="max-w-3xl mx-auto px-6 pb-20 text-center">
          <h2 className="text-2xl font-bold">Find out what you&apos;re actually known for</h2>
          <p className="mt-3 text-gray-600">
            Connect one platform and see your coverage map in a couple of minutes.
          </p>
          <Link
            href="/signup"
            className="mt-6 inline-block px-6 py-3 bg-green-600 text-white rounded-lg font-medium hover:bg-green-700"
          >
            Start free
          </Link>
        </section>
      </main>

      <MarketingFooter />
    </div>
  )
}
