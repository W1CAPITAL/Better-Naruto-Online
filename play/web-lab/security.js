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

export function isArchiveContainer(name) {
  return /\.(?:zip|apk)$/i.test(String(name || ""));
}

export function isAirBootstrapSwf(name) {
  const normalized = String(name || "").replace(/\\/g, "/");
  return /(^|\/)NarutoAir\.swf$/i.test(normalized);
}

export function parseAirApplicationDescriptor(xml) {
  const source = String(xml || "");
  const read = (tag) => {
    const match = source.match(new RegExp("<" + tag + "(?:\\s[^>]*)?>([\\s\\S]*?)</" + tag + ">", "i"));
    if (!match) return "";
    return match[1].replace(/<!\[CDATA\[/g, "").replace(/\]\]>/g, "").trim();
  };
  return {
    id: read("id"),
    version: read("versionNumber"),
    name: read("name")
  };
}
