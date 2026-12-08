import { auth } from "@/auth"
import { redirect } from "next/navigation"
import { Suspense } from "react"
import StatsBar from "@/components/StatsBar"
import TopicCoverage from "@/components/TopicCoverage"
import AISuggestions from "@/components/AISuggestions"
import ContentPipeline from "@/components/ContentPipeline"

export default async function DashboardPage() {
  const session = await auth()
  if (!session) redirect("/login")

  return (
    <div className="max-w-5xl mx-auto space-y-10">
      <h1 className="text-2xl font-bold">Dashboard</h1>

      <section>
        <Suspense fallback={<div className="h-24 bg-gray-50 rounded-xl animate-pulse" />}>
          <StatsBar />
        </Suspense>
      </section>

      <section>
        <h2 className="text-lg font-semibold mb-4">AI Suggestions</h2>
        <AISuggestions />
      </section>

      <section>
        <h2 className="text-lg font-semibold mb-4">Content Pipeline</h2>
        <ContentPipeline />
      </section>

      <section>
        <h2 className="text-lg font-semibold mb-4">Topic Coverage</h2>
        <Suspense fallback={<div className="h-32 bg-gray-50 rounded-xl animate-pulse" />}>
          <TopicCoverage />
        </Suspense>
      </section>
    </div>
  )
}
