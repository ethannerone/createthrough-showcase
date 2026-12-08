import { auth } from "@/auth"
import { redirect } from "next/navigation"
import LinkedInPostForm from "@/components/LinkedInPostForm"
import LinkedInImport from "@/components/LinkedInImport"

export default async function LinkedInPage() {
  const session = await auth()
  if (!session) redirect("/login")

  return (
    <div className="max-w-2xl mx-auto space-y-8 py-8">
      <div>
        <a href="/connections" className="text-sm text-gray-500 hover:text-black">← Back to connections</a>
      </div>
      <h1 className="text-2xl font-bold">LinkedIn Posts</h1>

      <section className="space-y-6">
        <div>
          <h2 className="text-lg font-semibold mb-4">Add post manually</h2>
          <LinkedInPostForm />
        </div>

        <hr />

        <div>
          <h2 className="text-lg font-semibold mb-4">Import from LinkedIn</h2>
          <LinkedInImport />
        </div>
      </section>
    </div>
  )
}
