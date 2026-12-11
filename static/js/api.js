// Alle Aufrufe der Server-Schnittstelle an einer Stelle. Fehler kommen als Error mit der Server-Meldung.

async function call(url, options = {}, fallback = "Unbekannter Fehler") {
  const res = await fetch(url, options);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || fallback);
  return data;
}

const json = (method, body) => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const api = {
  status: () => call("/api/status"),
  domains: () => call("/api/domains"),
  createDomain: (domain) => call("/api/domains", json("POST", domain), "Fehler beim Anlegen"),
  deleteDomain: (slug) => call(`/api/domains/${slug}`, { method: "DELETE" }, "Löschen fehlgeschlagen"),
  setModel: (slug, model) => call(`/api/domains/${slug}/model`, json("PATCH", { model }), "Konnte Modell nicht setzen"),
  files: (slug) => call(`/api/domains/${slug}/files`),
  deleteFile: (slug, name) =>
    call(`/api/domains/${slug}/files?name=${encodeURIComponent(name)}`, { method: "DELETE" }, "Löschen fehlgeschlagen"),
  upload: (form) => call("/api/upload", { method: "POST", body: form }, "Upload fehlgeschlagen"),
  ingest: (slug) => call("/api/ingest", json("POST", { domain: slug }), "Indexierung fehlgeschlagen"),
  chat: (slug, question, model) => call("/api/chat", json("POST", { domain: slug, question, model })),
};
