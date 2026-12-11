// Dateien eines Wissensgebiets: Liste, entfernen, hochladen (Drag & Drop) und indexieren.
import { api } from "./api.js";
import { state } from "./state.js";
import { escapeHtml, setStatus } from "./util.js";

let onIndexed = async () => {};

export async function refreshFiles() {
  if (!state.currentDomain) return;
  const data = await api.files(state.currentDomain);
  document.getElementById("files-chunk-badge").textContent = `${data.chunks} Chunks indexiert`;
  const list = document.getElementById("files-list");
  if (!data.files.length) {
    list.innerHTML = `<span class="status-text">Noch keine Dateien hochgeladen.</span>`;
    return;
  }
  list.innerHTML = "";
  data.files.forEach(f => {
    const chip = document.createElement("span");
    chip.className = "file-chip";
    chip.innerHTML = `${escapeHtml(f)} <button title="Datei entfernen">&times;</button>`;
    chip.querySelector("button").onclick = () => deleteFile(f);
    list.appendChild(chip);
  });
}

async function deleteFile(name) {
  if (!state.currentDomain) return;
  try {
    await api.deleteFile(state.currentDomain, name);
  } catch (err) {
    setStatus("files-status", err.message, "error");
    return;
  }
  setStatus("files-status", `"${name}" entfernt – zum Übernehmen neu indexieren.`);
  await refreshFiles();
}

async function uploadFiles(fileList) {
  if (!state.currentDomain || !fileList.length) return;
  setStatus("files-status", `Lade ${fileList.length} Datei(en) hoch ...`);
  const form = new FormData();
  form.append("domain", state.currentDomain);
  Array.from(fileList).forEach(f => form.append("files", f));
  try {
    const data = await api.upload(form);
    let msg = `${data.saved.length} Datei(en) hochgeladen.`;
    if (data.skipped.length) msg += ` Übersprungen (Format nicht unterstützt): ${data.skipped.join(", ")}`;
    setStatus("files-status", msg, "ok");
    await refreshFiles();
  } catch (err) {
    setStatus("files-status", err.message, "error");
  }
  document.getElementById("file-input").value = "";
}

async function ingest() {
  if (!state.currentDomain) return;
  const btn = document.getElementById("ingest-btn");
  btn.disabled = true;
  setStatus("files-status", "Indexiere ... (beim ersten Mal werden Embedding-Modelle heruntergeladen, das kann etwas dauern)");
  try {
    const data = await api.ingest(state.currentDomain);
    setStatus("files-status", `Fertig: ${data.chunks} Chunks gespeichert.`, "ok");
    await refreshFiles();
    await onIndexed();
  } catch (err) {
    setStatus("files-status", err.message, "error");
  } finally {
    btn.disabled = false;
  }
}

export function initFiles({ onDomainIndexed }) {
  onIndexed = onDomainIndexed;
  const dropzone = document.getElementById("dropzone");
  const fileInput = document.getElementById("file-input");
  dropzone.addEventListener("click", () => fileInput.click());
  dropzone.addEventListener("dragover", (e) => { e.preventDefault(); dropzone.classList.add("dragover"); });
  dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
    uploadFiles(e.dataTransfer.files);
  });
  fileInput.addEventListener("change", () => uploadFiles(fileInput.files));
  document.getElementById("ingest-btn").addEventListener("click", ingest);
}
