// Redaction helpers for content that may leave the machine.
//
// Deliberately conservative: false positives cost a "[redacted]" marker,
// false negatives leak a credential.

const PATTERNS = [
  // URLs: drop query string and fragment (they carry tokens), then userinfo.
  [/https?:\/\/[^\s"'<>]+/g, (m) => {
    try {
      const u = new URL(m);
      u.username = "";
      u.password = "";
      u.search = "";
      u.hash = "";
      return u.toString();
    } catch {
      return m.split(/[?#]/)[0];
    }
  }],
  // key=value / key: value secrets inside any text
  [/(\b(?:access[_-]?token|refresh[_-]?token|id[_-]?token|token|api[_-]?key|apikey|password|passwd|pwd|secret|client[_-]?secret|session(?:id)?)\b\s*[:=]\s*)(?:"[^"]*"|'[^']*'|[^\s&"'<>]+)/gi, "$1[redacted]"],
  // Authorization-style headers
  [/\b(Bearer|Basic)\s+[A-Za-z0-9._~+/-]{8,}=*/g, "$1 [redacted]"],
  // JWTs
  [/\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b/g, "[redacted-jwt]"],
  // AWS access key ids
  [/\b(?:AKIA|ASIA|AGPA|AIDA|AROA|AIPA|ANPA|ANVA)[0-9A-Z]{16}\b/g, "[redacted-aws-key]"],
  // Private key blocks
  [/-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----/g, "[redacted-private-key]"],
  // Emails
  [/\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b/g, "[redacted-email]"],
  // National ids: SSN / SIN shaped
  [/\b\d{3}-\d{3}-\d{3}\b/g, "[redacted-id]"],
  // Card-like digit runs (13-19 digits, optional separators)
  [/\b(?:\d[ -]?){13,19}\b/g, "[redacted-card]"],
  // Long opaque tokens
  [/\b[A-Za-z0-9_+=-]{32,}={0,2}\b/g, "[redacted-token]"],
];

export function redactText(input) {
  let text = String(input ?? "");
  let removed = 0;
  for (const [re, replacement] of PATTERNS) {
    text = text.replace(re, (...args) => {
      removed += 1;
      if (typeof replacement === "function") return replacement(...args);
      return replacement.replace(/\$(\d)/g, (_, n) => args[Number(n)] ?? "");
    });
  }
  return { text, removed };
}

// URL safe to display or send: no query, no fragment, no credentials.
export function stripUrl(raw) {
  try {
    const u = new URL(String(raw));
    u.username = "";
    u.password = "";
    u.search = "";
    u.hash = "";
    return u.toString();
  } catch {
    return String(raw ?? "").split(/[?#]/)[0];
  }
}

export function hostOf(raw) {
  try {
    return new URL(String(raw)).hostname.toLowerCase();
  } catch {
    return "";
  }
}
