export function classifyArchiveEntry(name) {
  const normalized = String(name || "").replace(/\\/g, "/");
  if (!normalized || normalized.startsWith("/") || /^[a-zA-Z]:/.test(normalized) ||
      normalized.split("/").some(part => part === ".." || part === ".")) {
    return { safe: false, kind: "blocked", reason: "unsafe path" };
  }
  const lower = normalized.toLowerCase();
  const sensitive = /(^|\/)(cookies?|login data|web data|history|local storage|session storage|indexeddb|account|accounts)(\/|$)/;
  const cache = /(^|\/)(cache|cache_data|code cache|gpucache|service worker)(\/|$)/;
  if (sensitive.test(lower) || cache.test(lower) || /\.(sqlite|sqlite3|db|ldb|log|journal)$/.test(lower)) {
    return { safe: false, kind: "sensitive", reason: "profile/session data" };
  }
  return { safe: true, kind: /\.swf$/i.test(normalized) ? "swf" : "resource", reason: "" };
}
