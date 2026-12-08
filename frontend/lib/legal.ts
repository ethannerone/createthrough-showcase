// Identifying details used across /terms, /privacy and /data-deletion.
//
// You do NOT need an incorporated entity to launch. A sole proprietor is a
// legally capable party: you can publish terms, accept payments and register
// platform developer apps under your own name. Set `entityName` to your legal
// name until an LLC exists, then swap it here — it is the only place these
// details appear.
//
// `mailingAddress` is the one that needs real thought. It appears in the
// privacy policy and is required by CAN-SPAM in any marketing email you send.
// Use a virtual mailbox or registered-agent address rather than your home
// address — once published it is public permanently.
export const LEGAL = {
  productName: "CreateThrough",

  // TODO: your legal name while operating as a sole proprietor, or the
  // registered entity name once formed (e.g. "CreateThrough LLC").
  // The party users contract with, named on /terms and /privacy because those
  // pages must identify the counterparty and the GDPR data controller. The
  // footer shows productName instead — a copyright notice is optional and does
  // not need a personal name. Swap both to the LLC once it is formed.
  entityName: "Ethan Nerone",

  // The jurisdiction whose law governs the agreement. Pennsylvania is formally
  // a Commonwealth, which is the correct form to use in a governing-law clause.
  jurisdiction: "the Commonwealth of Pennsylvania, United States",

  // TODO: required before sending any marketing email, and referenced by the
  // privacy policy. A virtual mailbox is fine; your home address is not a
  // good idea.
  mailingAddress: "",

  contactEmail: "support@createthrough.com",
  privacyEmail: "privacy@createthrough.com",
  lastUpdated: "September 16, 2026",
} as const
