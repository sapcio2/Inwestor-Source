export class XTBImportView {
  constructor(documentRef, { preview, importFile, onImported }) {
    this.document = documentRef;
    this.previewRequest = preview;
    this.importRequest = importFile;
    this.onImported = onImported;
    this.file = null;
    this.preview = null;
    this.busy = false;
    this.bind();
  }

  el(id) { return this.document.querySelector(`#${id}`); }

  bind() {
    const input = this.el("xtb-file-input");
    const drop = this.el("xtb-drop-zone");
    const importButton = this.el("xtb-import-button");
    const clearButton = this.el("xtb-clear-button");
    if (input) input.addEventListener("change", () => this.select(input.files?.[0]));
    if (drop) {
      drop.addEventListener("dragover", (event) => { event.preventDefault(); drop.classList.add("is-dragging"); });
      drop.addEventListener("dragleave", () => drop.classList.remove("is-dragging"));
      drop.addEventListener("drop", (event) => {
        event.preventDefault();
        drop.classList.remove("is-dragging");
        this.select(event.dataTransfer?.files?.[0]);
      });
    }
    if (importButton) importButton.addEventListener("click", () => this.runImport());
    if (clearButton) clearButton.addEventListener("click", () => this.clear());
  }

  async select(file) {
    if (!file || this.busy) return;
    this.file = file;
    this.preview = null;
    this.setMessage("Sprawdzanie raportu…", "pending");
    this.render();
    try {
      this.preview = await this.previewRequest(file);
      this.setMessage(this.preview.ready ? "Raport jest gotowy do importu." : "Raport wymaga uwagi.", this.preview.ready ? "success" : "warning");
    } catch (error) {
      this.preview = null;
      this.setMessage(error.message || "Nie udało się odczytać raportu.", "error");
    }
    this.render();
  }

  async runImport() {
    if (!this.file || !this.preview?.ready || this.busy) return;
    this.busy = true;
    this.setMessage("Importowanie danych XTB…", "pending");
    this.render();
    try {
      const result = await this.importRequest(this.file);
      this.setMessage(`Import zakończony: ${result.trades} transakcji, ${result.cash} operacji gotówkowych.`, "success");
      this.el("xtb-import-result").innerHTML = `<strong>${result.file}</strong><span>Rachunek ${result.account_number} · ${result.account_type}</span><span>${result.source_rows} wierszy źródłowych</span>`;
      await this.onImported?.(result);
    } catch (error) {
      this.setMessage(error.message || "Import XTB nie powiódł się.", "error");
    } finally {
      this.busy = false;
      this.render();
    }
  }

  clear() {
    if (this.busy) return;
    this.file = null;
    this.preview = null;
    const input = this.el("xtb-file-input");
    if (input) input.value = "";
    this.setMessage("Wybierz oryginalny raport XLSX lub CSV z XTB.", "neutral");
    const result = this.el("xtb-import-result");
    if (result) result.innerHTML = "";
    this.render();
  }

  setMessage(text, kind) {
    const message = this.el("xtb-import-message");
    if (!message) return;
    message.textContent = text;
    message.className = `xtb-message xtb-message-${kind}`;
  }

  render() {
    const details = this.el("xtb-preview-details");
    const importButton = this.el("xtb-import-button");
    const clearButton = this.el("xtb-clear-button");
    const selected = this.el("xtb-selected-file");
    if (selected) selected.textContent = this.file ? `${this.file.name} · ${(this.file.size / 1024).toFixed(1)} KB` : "Nie wybrano pliku";
    if (importButton) {
      importButton.disabled = this.busy || !this.preview?.ready;
      importButton.textContent = this.busy ? "Importowanie…" : "Importuj do Inwestora";
    }
    if (clearButton) clearButton.disabled = this.busy || !this.file;
    if (!details) return;
    if (!this.preview) {
      details.innerHTML = '<p class="muted">Podgląd pojawi się po wybraniu pliku.</p>';
      return;
    }
    const warnings = this.preview.warnings.length
      ? `<ul class="xtb-warning-list">${this.preview.warnings.map((item) => `<li>${item}</li>`).join("")}</ul>`
      : '<p class="positive">Nie wykryto ostrzeżeń.</p>';
    details.innerHTML = `
      <dl class="xtb-preview-grid">
        <div><dt>Rachunek</dt><dd>${this.preview.account_number || "—"}</dd></div>
        <div><dt>Typ rachunku</dt><dd>${this.preview.account_type}</dd></div>
        <div><dt>Wiersze raportu</dt><dd>${this.preview.row_count}</dd></div>
        <div><dt>Transakcje</dt><dd>${this.preview.trade_rows}</dd></div>
        <div><dt>Operacje gotówkowe</dt><dd>${this.preview.cash_rows}</dd></div>
      </dl>${warnings}`;
  }
}
