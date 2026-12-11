// Wissensgebiete: Auswahl-Leiste, neues Gebiet anlegen, Antwort-Modell umstellen, Gebiet löschen.
import { api } from "./api.js";
import { currentModel, setQuestionEnabled, state } from "./state.js";
import { escapeHtml, setStatus } from "./util.js";

let onSelect = async () => {};

export function togglePanel(id, show) {
  document.getElementById(id).classList.toggle("hidden", !show);
}

export async function loadDomains(selectSlug) {
  const domains = await api.domains();
  state.domainList = domains;
  const container = document.getElementById("domains");
  container.innerHTML = "";

  domains.forEach((d) => {
    const btn = document.createElement("button");
    btn.className = "domain-pill";
    btn.innerHTML = `<span>${d.emoji}</span><span>${escapeHtml(d.display_name)}</span><span class="chunk-badge">${d.chunks} Chunks</span>`;
    btn.title = d.description;
    btn.onclick = () => selectDomain(d.slug, btn);
    container.appendChild(btn);
  });

  const plusBtn = document.createElement("button");
  plusBtn.className = "domain-pill ghost";
  plusBtn.textContent = "+ Neue Domain";
  plusBtn.onclick = () => togglePanel("new-domain-panel", true);
  container.appendChild(plusBtn);

  const target = selectSlug || (domains.length > 0 ? domains[0].slug : null);
  if (target) {
    const idx = domains.findIndex(d => d.slug === target);
    if (idx >= 0) selectDomain(target, container.children[idx]);
  }
}

async function selectDomain(slug, btn) {
  state.currentDomain = slug;
  document.querySelectorAll(".domain-pill").forEach(b => b.classList.remove("active"));
  if (btn) btn.classList.add("active");
  setQuestionEnabled(true);
  togglePanel("new-domain-panel", false);
  togglePanel("files-panel", true);
  renderModelSelect();
  await onSelect();
}

function renderModelSelect() {
  const active = currentModel();
  document.getElementById("model-select").innerHTML = Object.entries(state.availableModels)
    .map(([id, label]) => `<option value="${id}"${id === active ? " selected" : ""}>${escapeHtml(label)}</option>`)
    .join("");
}

async function changeModel(e) {
  if (!state.currentDomain) return;
  const model = e.target.value;
  try {
    const data = await api.setModel(state.currentDomain, model);
    const d = state.domainList.find(x => x.slug === state.currentDomain);
    if (d) d.llm_model = data.llm_model;
    setStatus("files-status", `Antwort-Modell: ${state.availableModels[model] || model}`, "ok");
  } catch (err) {
    setStatus("files-status", err.message, "error");
  }
}

// Löschen braucht einen zweiten Klick innerhalb von 4 Sekunden.
async function deleteDomain(e) {
  if (!state.currentDomain) return;
  const btn = e.target;
  if (btn.dataset.armed !== "1") {
    btn.dataset.armed = "1";
    btn.textContent = "Wirklich löschen?";
    setTimeout(() => { btn.dataset.armed = "0"; btn.textContent = "Domain löschen"; }, 4000);
    return;
  }
  btn.dataset.armed = "0";
  btn.textContent = "Domain löschen";
  try {
    await api.deleteDomain(state.currentDomain);
  } catch (err) {
    setStatus("files-status", err.message, "error");
    return;
  }
  state.currentDomain = null;
  await loadDomains();
  if (state.domainList.length === 0) {
    togglePanel("files-panel", false);
    setQuestionEnabled(false);
  }
}

async function createDomain() {
  const display_name = document.getElementById("nd-name").value.trim();
  const emoji = document.getElementById("nd-emoji").value.trim() || "📁";
  const description = document.getElementById("nd-description").value.trim();
  const persona = document.getElementById("nd-persona").value.trim();
  if (!display_name) {
    setStatus("nd-status", "Bitte einen Namen angeben.", "error");
    return;
  }
  setStatus("nd-status", "Lege an ...");
  try {
    const data = await api.createDomain({ display_name, emoji, description, persona: persona || null });
    for (const id of ["nd-name", "nd-description", "nd-persona"]) document.getElementById(id).value = "";
    setStatus("nd-status", "");
    await loadDomains(data.slug);
  } catch (err) {
    setStatus("nd-status", err.message, "error");
  }
}

export function initDomains({ onDomainSelected }) {
  onSelect = onDomainSelected;
  document.getElementById("model-select").addEventListener("change", changeModel);
  document.getElementById("delete-domain-btn").addEventListener("click", deleteDomain);
  document.getElementById("nd-create-btn").addEventListener("click", createDomain);
  document.getElementById("nd-cancel-btn").addEventListener("click", () => togglePanel("new-domain-panel", false));
}
