# Platform setup

Everything to register outside the codebase, in the order that unblocks the most
work. LinkedIn, Stripe and Resend are same-day. Google and Meta take one to three
weeks in review, so start those first even though they're the most tedious.

All callback URLs below assume the API is at `api.createthrough.com`. Nothing
resolves until `terraform apply` has run, but **the developer apps can be
registered before then** — none of these providers check that the URL is live at
registration time. Only Google's verification review does, and that comes later.

---

## 1. LinkedIn — same day, no review

https://www.linkedin.com/developers/apps

LinkedIn requires the app to be attached to a LinkedIn **Company Page**. If you
don't have one, create it first at https://www.linkedin.com/company/setup/new/ —
a bare page with a name and logo is enough.

1. Create app, associate it with the page, verify ownership (LinkedIn emails you
   a link to click as the page admin).
2. **Products** tab → request both. Each is granted instantly:
   - *Sign In with LinkedIn using OpenID Connect* — gives `openid`, `profile`
   - *Share on LinkedIn* — gives `w_member_social`
3. **Auth** tab → Authorized redirect URLs:
   ```
   https://api.createthrough.com/connect/linkedin/callback
   http://localhost:8000/connect/linkedin/callback
   ```
4. Copy Client ID and Primary Client Secret into the app secret as
   `LINKEDIN_CLIENT_ID` / `LINKEDIN_CLIENT_SECRET`.

**Limits worth knowing:** 150 posts per member per day. Access tokens last 60
days and self-serve apps get **no refresh token** — the publisher already treats
expiry as a non-retryable "reconnect" rather than retrying forever.

---

## 2. Google / YouTube — start now, 1–2 weeks

Console: https://console.cloud.google.com

1. **Create a project.**
2. **Enable the API:** https://console.cloud.google.com/apis/library/youtube.googleapis.com
3. **OAuth consent screen:** https://console.cloud.google.com/auth/overview
   - User type: External
   - App name, support email, logo
   - Authorized domain: `createthrough.com`
   - Application home page: `https://createthrough.com`
   - Privacy policy: `https://createthrough.com/privacy`
   - Terms of service: `https://createthrough.com/terms`
4. **Credentials → Create OAuth client ID → Web application.**
   Authorized redirect URIs — **both**, they serve different purposes:
   ```
   https://api.createthrough.com/connect/youtube/callback      ← YouTube data
   https://createthrough.com/api/auth/callback/google          ← NextAuth sign-in
   ```
   Copy into `YOUTUBE_CLIENT_ID`/`YOUTUBE_CLIENT_SECRET` and
   `GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET` (the same pair can fill both).
5. **Verify domain ownership** in Search Console: https://search.google.com/search-console
   The privacy policy must be on the same domain as the home page — ours is.
6. **Submit for verification.** `youtube.readonly` is a *sensitive* scope, which
   requires review: a YouTube demo video (unlisted) showing the consent screen,
   your app name, the client ID visible in the URL bar, and what the data is used
   for. Google quotes 3–5 business days; budget two weeks with back-and-forth.

**While unverified:** keep the app in *Testing* and add yourself and beta users
as test users, up to 100. Everything works, with one catch — **refresh tokens
expire after 7 days in testing mode**, so beta users will need to reconnect
YouTube weekly until verification lands. Worth telling them up front.

---

## 3. Meta / Instagram — start now, 1–3 weeks

https://developers.facebook.com/apps

1. **Create app** → type **Business**.
2. Add the **Instagram** product → **Instagram API with Instagram Login**.
   (Instagram Basic Display is deprecated and gone.)
3. **Permissions** — request:
   - `instagram_business_basic`
   - `instagram_business_content_publish`

   The older `instagram_basic` / `pages_show_list` values were retired on
   2025-01-27; the code now sends the current ones.
4. **OAuth redirect URI:**
   ```
   https://api.createthrough.com/connect/instagram/callback
   ```
5. **Callbacks** — both are required to pass review, and both are implemented:
   ```
   Deauthorize:    https://api.createthrough.com/webhooks/meta/deauthorize
   Data deletion:  https://api.createthrough.com/webhooks/meta/data-deletion
   ```
6. Copy App ID / App Secret into `INSTAGRAM_CLIENT_ID` / `INSTAGRAM_CLIENT_SECRET`.
   The App Secret is what verifies the `signed_request` HMAC on those callbacks —
   if it's wrong, deletion requests fail closed rather than deleting anything.
7. **Submit for App Review** with a screencast of the full flow: connect, view
   synced posts, schedule a post, disconnect. Meta may also require **Business
   Verification** (business documents or a domain), which can add a week.

**Account requirement:** only Instagram **Business or Creator** accounts work.
Personal accounts cannot use this API at all. Say so in onboarding copy, or beta
users will hit a confusing failure.

**Before submitting,** check the Graph API version. `instagram_api_version` in
`backend/config.py` is `v21.0`; Meta retires versions on a rolling schedule, so
confirm against https://developers.facebook.com/docs/graph-api/changelog and bump
it if needed — it's one setting, not scattered literals.

---

## 4. Stripe — same day

https://dashboard.stripe.com

Do all of this in **test mode** first (the toggle top-right). Test and live mode
have entirely separate keys, products and webhooks.

1. **Create the account.** Business type: *Individual / Sole proprietor*. Uses
   your SSN; payouts go to a personal bank account. You can change the structure
   later when the LLC exists.
2. **Products:** https://dashboard.stripe.com/products
   - *Premium* — recurring, $19/month
   - *Team* — recurring, whatever you decide
   Copy each **price ID** (`price_...`, not the product ID) into the Terraform
   variables `stripe_premium_price_id` / `stripe_team_price_id`.
3. **Webhook:** https://dashboard.stripe.com/webhooks → Add endpoint
   ```
   https://api.createthrough.com/webhooks/stripe
   ```
   Send exactly these four — they're the ones `routers/webhooks.py` handles:
   - `customer.subscription.created`
   - `customer.subscription.updated`
   - `customer.subscription.deleted`
   - `invoice.payment_failed`

   Copy the signing secret (`whsec_...`) into `STRIPE_WEBHOOK_SECRET`. The API
   refuses to start in production without it.
4. **API keys:** https://dashboard.stripe.com/apikeys → secret key into
   `STRIPE_SECRET_KEY`.
5. **Activate the Customer Portal:** https://dashboard.stripe.com/settings/billing/portal

   This one bites people. `POST /billing/portal` calls
   `stripe.billing_portal.Session.create`, which fails until the portal has been
   configured and saved once in the dashboard. Turn on subscription cancellation
   and payment method updates while you're there.

**Local testing:** `stripe listen --forward-to localhost:8000/webhooks/stripe`
gives you a test signing secret and replays real events without deploying.

---

## 5. Resend — same day, needed for any email

https://resend.com/domains

1. Add `createthrough.com`, paste the DKIM/SPF records into Route 53.
2. Create an API key → `RESEND_API_KEY`.
3. Set `EMAIL_FROM` to something on the verified domain, e.g.
   `CreateThrough <noreply@createthrough.com>`.

Until this is done, signup verification and password reset emails are skipped
silently — by design, so local development doesn't need an email provider — but
that also means **nobody can verify their address in production.** Don't let a
beta start before this is live.

---

## Order of operations

1. Google and Meta submissions — the long pole, start today.
2. LinkedIn, Stripe test mode, Resend — an afternoon, unblocks everything else.
3. `terraform apply`, populate the app secret with all of the above.
4. Deploy, test the flows end to end with your own accounts.
5. Stripe live mode: new keys, new price IDs, new webhook, same steps.
