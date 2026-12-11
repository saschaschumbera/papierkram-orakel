// Start: Backend-Status anzeigen, Module verdrahten, Wissensgebiete laden.
import { api } from "./api.js";
import { initChat } from "./chat.js";
import { initDomains, loadDomains } from "./domains.js";
import { initFiles, refreshFiles } from "./files.js";
import { state } from "./state.js";
import { escapeHtml } from "./util.js";

async function loadStatus() {
  const el = document.getElementById("backend-status");
  try {
    const s = await api.status();
    state.availableModels = s.models;
    const claude = s.answer.available
      ? `<b>Claude</b> via claude-CLI · ${escapeHtml(s.answer.location)}`
      : `<span class="warn"><b>claude-CLI nicht gefunden</b> – Antworten schlagen fehl</span>`;
    el.innerHTML =
      `<span>🔍 Suche &amp; Ranking: <b>${escapeHtml(s.retrieval.location)}</b> `
      + `(${escapeHtml(s.retrieval.embedding_model.split("/").pop())})</span>`
      + `<span>💬 Antwort: ${claude}</span>`;
  } catch {
    el.textContent = "";
  }
}

// Die Module kennen sich nicht gegenseitig: Was nach einer Auswahl oder Indexierung passiert, legt main fest.
initDomains({ onDomainSelected: refreshFiles });
initFiles({ onDomainIndexed: () => loadDomains(state.currentDomain) });
initChat();
loadStatus().then(() => loadDomains());
