// Gemeinsamer Zustand der Oberfläche: gewähltes Wissensgebiet, Liste der Gebiete, verfügbare Modelle.

export const state = {
  currentDomain: null,
  domainList: [],
  availableModels: { haiku: "Claude Haiku" },
};

export function currentModel() {
  const d = state.domainList.find(x => x.slug === state.currentDomain);
  return (d && d.llm_model) || "haiku";
}

export function setQuestionEnabled(enabled) {
  document.getElementById("question").disabled = !enabled;
  document.getElementById("send-btn").disabled = !enabled;
}
