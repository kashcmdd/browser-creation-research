// Bundled blocklist — shipped as a module so the blocking listener can be
// registered synchronously at startup (Firefox event pages drop listeners
// registered after an async gap).
//
// Keep it small and auditable. A full filter engine is Phase 3.

export const BLOCKLIST = [
  "doubleclick.net",
  "google-analytics.com",
  "googletagmanager.com",
  "googleadservices.com",
  "googlesyndication.com",
  "scorecardresearch.com",
  "hotjar.com",
  "mixpanel.com",
  "segment.io",
  "amplitude.com",
  "analytics.twitter.com",
  "ads.linkedin.com",
];
