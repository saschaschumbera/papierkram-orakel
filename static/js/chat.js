// Chat: Frage senden, Antwort mit Quellen-Chips, Modell, Suchpfad und Kontextgröße darstellen.
import { api } from "./api.js";
import { currentModel, state } from "./state.js";
import { escapeHtml, fmtK, renderAnswer } from "./util.js";

function addMessage(role, html) {
  const chat = document.getElementById("chat");
  const empty = document.getElementById("empty-state");
  if (empty) empty.remove();
  const div = document.createElement("div");
  div.className = "msg " + role;
  div.innerHTML = html;
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
  return div;
}

function sourcesHtml(sources) {
  if (!sources || !sources.length) return "";
  const chips = sources
    .map(s => {
      const title = s.excerpt ? ` title="${escapeHtml(s.excerpt)}"` : "";
      // Zitat-Belege: Nummer der Aussage, Fundort und ob der Wortlaut im Dokument steht.
      if (s.ref != null && !s.verified) {
        return `<span class="source-chip unverified"${title}>[${s.ref}] nicht belegt</span>`;
      }
      const place = s.location ? `${escapeHtml(s.source)} · ${escapeHtml(s.location)}` : escapeHtml(s.source);
      const label = s.ref != null ? `[${s.ref}] ✓ ${place}` : place;
      return `<span class="source-chip${s.ref != null ? " verified" : ""}"${title}>${label}</span>`;
    })
    .join("");
  return `<div class="sources">${chips}</div>`;
}

function metaHtml(data) {
  const retrievalLabel = data.retrieval === "ganzes-dokument" ? "ganzes Dokument im Kontext" : "Top-Treffer der Hybrid-Suche";
  let tokenLabel = "";
  if (data.context_tokens) {
    tokenLabel = ` · ~${fmtK(data.context_tokens)} Token Dokument-Kontext`;
    if (data.cached_tokens) tokenLabel += " (Prompt-Cache aktiv)";
  }
  const model = escapeHtml(state.availableModels[data.model] || data.model);
  return `<div class="answer-meta">beantwortet von ${model} · ${retrievalLabel}${tokenLabel}</div>`;
}

async function ask(e) {
  e.preventDefault();
  const input = document.getElementById("question");
  const question = input.value.trim();
  if (!question || !state.currentDomain) return;
  input.value = "";

  addMessage("user", `<div class="bubble">${escapeHtml(question)}</div>`);
  const answerDiv = addMessage("assistant", `<div class="wrap"><div class="bubble thinking">Durchsuche Wissensbasis ...</div></div>`);
  document.getElementById("send-btn").disabled = true;
  try {
    const data = await api.chat(state.currentDomain, question, currentModel());
    answerDiv.innerHTML = `<div class="wrap"><div class="bubble">${renderAnswer(data.answer)}</div>${sourcesHtml(data.sources)}${metaHtml(data)}</div>`;
  } catch (err) {
    answerDiv.innerHTML = `<div class="wrap"><div class="bubble">⚠️ ${escapeHtml(err.message)}</div></div>`;
  } finally {
    document.getElementById("send-btn").disabled = false;
    document.getElementById("chat").scrollTop = document.getElementById("chat").scrollHeight;
  }
}

export function initChat() {
  document.getElementById("chat-form").addEventListener("submit", ask);
}
