import type { Metadata } from "next"
import LegalPage from "@/components/LegalPage"
import { LEGAL } from "@/lib/legal"

export const metadata: Metadata = {
  title: `Terms of Service — ${LEGAL.productName}`,
  description: `The agreement between you and ${LEGAL.productName}.`,
}

export default function TermsOfService() {
  return (
    <LegalPage title="Terms of Service">
      <p>
        These terms are the agreement between you and {LEGAL.entityName} for your use of{" "}
        {LEGAL.productName}. By creating an account you accept them. If you are agreeing on
        behalf of a company, you confirm you are authorised to bind it.
      </p>

      <h2>The service</h2>
      <p>
        {LEGAL.productName} connects to your social accounts to show you analytics about your
        own publishing, suggest content ideas, and publish posts you schedule. Features change
        over time; we may add, alter or retire them.
      </p>

      <h2>Your account</h2>
      <p>
        You are responsible for keeping your credentials secure and for everything done through
        your account. You must be at least 18 years old, and old enough to form a binding
        contract where you live. Provide accurate information and keep your email address
        current — it is how we reach you about security and billing.
      </p>

      <h2>Your content</h2>
      <p>
        Everything you create or connect remains yours. You grant us only the permission needed
        to run the service: to store your content, display it back to you, transmit it to
        platforms you choose to publish to, and process it to generate suggestions. We claim no
        ownership and will not publish anything you have not scheduled or requested.
      </p>
      <p>
        You are responsible for what you publish through {LEGAL.productName}, including that it
        complies with the rules of the platform receiving it.
      </p>

      <h2>Our intellectual property</h2>
      <p>
        {LEGAL.productName}, including the software, interface, designs, text and the{" "}
        {LEGAL.productName} name and logo, belongs to {LEGAL.entityName} and is protected by
        copyright and trademark law. Your subscription grants you a limited, non-exclusive,
        non-transferable right to use the service. It does not transfer ownership of anything.
      </p>
      <p>
        You may not copy, modify, reverse engineer, resell or create derivative works from the
        service, scrape it by automated means, or use our name or logo without written
        permission. Feedback you send us is something we may use freely and without obligation.
      </p>

      <h2>Connected platforms</h2>
      <p>
        LinkedIn, YouTube and Instagram are independent services governed by their own terms.
        Your use of them through {LEGAL.productName} remains subject to those terms, and we are
        not responsible for their availability, their API changes, or actions they take against
        your account. If a platform revokes our access or changes its API, some features may
        stop working, sometimes without notice to us.
      </p>

      <h2>Acceptable use</h2>
      <p>
        Do not use {LEGAL.productName} to publish unlawful, harassing or infringing content; to
        send spam or operate bulk automated posting across accounts you do not own; to
        circumvent a platform&apos;s rate limits or terms; to reverse engineer or disrupt the
        service; or to access another user&apos;s data. We may suspend or terminate accounts
        that do these things.
      </p>

      <h2>Plans and billing</h2>
      <p>
        Paid plans are billed in advance on a recurring basis through Stripe until cancelled.
        Cancelling stops future charges and takes effect at the end of the paid period; we do
        not prorate partial periods. We may change prices with at least 30 days&apos; notice to
        existing subscribers. Fees are exclusive of taxes where applicable.
      </p>
      <p>
        If a payment fails we will email you and may downgrade the account to the free plan
        after a short grace period.
      </p>

      <h2>Cancellation and deletion</h2>
      <p>
        You may cancel or delete your account at any time from Settings. Deletion is immediate
        and irreversible, as described in the{" "}
        <a href="/privacy">Privacy Policy</a>. We may suspend or terminate accounts that breach
        these terms, and will give notice where it is reasonable to do so.
      </p>

      <h2>Availability and disclaimers</h2>
      <p>
        {LEGAL.productName} is provided &ldquo;as is&rdquo;. We do not warrant that it will be
        uninterrupted or error-free, that scheduled posts will always publish successfully, or
        that analytics will be complete — much of that depends on third-party APIs outside our
        control. To the fullest extent permitted by law we disclaim implied warranties of
        merchantability, fitness for a particular purpose and non-infringement.
      </p>

      <h2>Limitation of liability</h2>
      <p>
        To the fullest extent permitted by law, neither party is liable for indirect,
        incidental, special, consequential or punitive damages, or for lost profits, revenue or
        data. Our total liability for any claim relating to the service is limited to the
        amount you paid us in the twelve months before the claim arose, or one hundred US
        dollars if you paid nothing.
      </p>

      <h2>Changes to these terms</h2>
      <p>
        We may update these terms. If a change is material we will notify account holders by
        email before it takes effect. Continuing to use the service afterwards means you accept
        the updated terms.
      </p>

      <h2>Governing law</h2>
      <p>
        These terms are governed by the laws of {LEGAL.jurisdiction}, without regard to its
        conflict of laws rules. Disputes will be brought in the courts located there.
      </p>

      <h2>Contact</h2>
      <p>
        Questions about these terms: <a href={`mailto:${LEGAL.contactEmail}`}>{LEGAL.contactEmail}</a>.
      </p>
    </LegalPage>
  )
}
