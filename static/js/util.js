// Kleine Darstellungshilfen ohne Seitenzugriff: Zahlen kürzen, HTML escapen, Antwort-Markdown.

export function fmtK(n) {
  return n >= 1000 ? Math.round(n / 1000) + "k" : String(n);
}

export function escapeHtml(s) {
  return s.replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[c]));
}

// Sehr kleine Markdown-Darstellung für die Antwort: erst escapen, dann nur
// **fett** und `code` in Tags umsetzen. Zeilenumbrüche macht white-space: pre-wrap.
export function renderAnswer(s) {
  return escapeHtml(s)
    .replace(/\*\*([^*\n]+)\*\*/g, "<strong>$1</strong>")
    .replace(/`([^`\n]+)`/g, "<code>$1</code>");
}

export function setStatus(id, text, kind = "") {
  const el = document.getElementById(id);
  el.textContent = text;
  el.className = "status-text" + (kind ? " " + kind : "");
}
