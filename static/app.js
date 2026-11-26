const status = document.querySelector("#status");
const result = document.querySelector("#result");
const modes = [...document.querySelectorAll("[data-mode]")];
const mask = document.querySelector("#mask");
const restore = document.querySelector("#restore");
const ollamaEnabled = mask.elements.llm;
const ollamaOptions = document.querySelector("#ollama-options");
let generated = null;

function updateOllamaOptions() {
  ollamaOptions.hidden = !ollamaEnabled.checked;
  mask.elements.llm_instructions.disabled = !ollamaEnabled.checked;
}

ollamaEnabled.addEventListener("change", updateOllamaOptions);
updateOllamaOptions();

for (const button of document.querySelectorAll("[data-check-categories]")) {
  button.addEventListener("click", () => {
    for (const checkbox of mask.querySelectorAll('input[name="categories"]')) {
      checkbox.checked = button.dataset.checkCategories === "all";
    }
  });
}

for (const button of modes) {
  button.addEventListener("click", () => {
    for (const other of modes) other.setAttribute("aria-pressed", String(other === button));
    mask.hidden = button.dataset.mode !== "mask";
    restore.hidden = !mask.hidden;
    status.hidden = true;
    result.hidden = mask.hidden || !generated;
  });
}

function showStatus(text, error = false) {
  status.textContent = text;
  status.hidden = false;
  status.classList.toggle("error", error);
}

function download(blob, filename) {
  const link = document.createElement("a");
  const url = URL.createObjectURL(blob);
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}

function decodeFile(encoded, type) {
  const bytes = Uint8Array.from(atob(encoded), char => char.charCodeAt(0));
  return new Blob([bytes], { type });
}

function showResult(payload) {
  generated = {
    kind: payload.kind,
    document: decodeFile(payload.document, "application/octet-stream"),
    recovery: decodeFile(payload.recovery, "application/json"),
  };
  document.querySelector("#preview").textContent = payload.preview;
  document.querySelector("#count").textContent =
    payload.count === 0 ? "Nessuna sostituzione rilevata. Controlla tutto il testo prima di condividerlo."
      : `${payload.count} sostituzioni. Verifica i dati residui prima di condividere.`;
  const warnings = document.querySelector("#warnings");
  warnings.replaceChildren(...payload.warnings.map(message => {
    const item = document.createElement("li");
    item.textContent = message;
    return item;
  }));
  warnings.hidden = !payload.warnings.length;
  result.hidden = false;
  document.querySelector("#result-title").focus();
}

document.querySelector("#document-download").addEventListener("click", () => {
  if (generated) download(generated.document, `documento-pseudonimizzato.${generated.kind}`);
});
document.querySelector("#recovery-download").addEventListener("click", () => {
  if (generated) download(generated.recovery, "recupero.json");
});

async function submit(event, endpoint) {
  event.preventDefault();
  const form = event.currentTarget;
  const submitButton = form.querySelector('button[type="submit"]');
  if (form === mask) {
    generated = null;
    result.hidden = true;
    document.querySelector("#preview").textContent = "";
  }
  submitButton.disabled = true;
  for (const button of modes) button.disabled = true;
  showStatus(form === mask ? "Elaborazione in corso…" : "Ripristino in corso…");
  try {
    const response = await fetch(endpoint, { method: "POST", body: new FormData(form) });
    if (!response.ok) {
      const error = await response.json().catch(() => null);
      showStatus(error?.error ?? "Operazione non riuscita. Riprova.", true);
      return;
    }
    if (form === mask) {
      showResult(await response.json());
      showStatus("Elaborazione completata.");
    } else {
      const disposition = response.headers.get("Content-Disposition") ?? "";
      const filename = /filename="?([A-Za-z0-9_.-]+)"?/.exec(disposition)?.[1] ?? "originale";
      download(await response.blob(), filename);
      form.elements.password.value = "";
      showStatus("Originale ripristinato.");
    }
  } catch {
    showStatus("Operazione interrotta. Controlla che l’app locale sia in esecuzione.", true);
  } finally {
    submitButton.disabled = false;
    for (const button of modes) button.disabled = false;
  }
}

mask.addEventListener("submit", event => submit(event, "/api/anonymize"));
restore.addEventListener("submit", event => submit(event, "/api/restore"));
