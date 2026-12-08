import type { Metadata } from "next"
import { Suspense } from "react"
import LegalPage from "@/components/LegalPage"
import { LEGAL } from "@/lib/legal"

export const metadata: Metadata = {
  title: `Data Deletion — ${LEGAL.productName}`,
  description: `How to delete your data from ${LEGAL.productName}.`,
}

// Meta requires a reachable status URL for data deletion requests; it links here
// with ?code=<confirmation_code> after our callback acknowledges the request.
function DeletionStatus({ code }: { code?: string }) {
  if (!code) return null
  return (
    <div className="bg-green-50 border border-green-200 rounded-lg p-4">
      <p className="text-green-900">
        Your deletion request has been processed. Confirmation code:{" "}
        <code className="font-mono text-sm">{code}</code>
      </p>
    </div>
  )
}

export default async function DataDeletionPage({
  searchParams,
}: {
  searchParams: Promise<{ code?: string }>
}) {
  const { code } = await searchParams

  return (
    <LegalPage title="Deleting your data">
      <Suspense>
        <DeletionStatus code={code} />
      </Suspense>

      <h2>Deleting everything</h2>
      <p>
        Open <a href="/settings">Settings</a> and use Delete account. This removes your profile,
        posts, topics, ideas, scheduled posts, suggestions and every platform connection
        immediately and irreversibly. Encrypted backups roll off within 7 days.
      </p>

      <h2>Deleting one platform&apos;s data</h2>
      <p>
        If you only want to remove data from a single platform, open{" "}
        <a href="/connections">Connections</a> and disconnect it. For YouTube and Instagram this
        deletes the access tokens and every post we synced from that platform. For LinkedIn it
        revokes publishing access while keeping the history you imported yourself, which came
        from your own export rather than from LinkedIn&apos;s API.
      </p>

      <h2>Requesting deletion through Instagram</h2>
      <p>
        You can also request deletion from Instagram directly, in Settings → Apps and Websites.
        Meta notifies us, and we delete the connection and all associated Instagram data
        automatically.
      </p>

      <h2>Requesting deletion by email</h2>
      <p>
        If you cannot access your account, email{" "}
        <a href={`mailto:${LEGAL.privacyEmail}`}>{LEGAL.privacyEmail}</a> from the address on
        the account. We will verify ownership and complete the deletion within 30 days.
      </p>
    </LegalPage>
  )
}
