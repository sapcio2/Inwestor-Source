function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>'"]/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;",
  })[character]);
}

export class MarketDataView {
  constructor(documentRef, { getStatus, refresh }) {
    this.document = documentRef;
    this.getStatus = getStatus;
    this.refresh = refresh;
    this.running = false;
    this.bind();
  }

  bind() {
    this.document.querySelectorAll("[data-market-refresh]").forEach((button) => {
      button.addEventListener("click", () => this.run(button.dataset.marketRefresh));
    });
    this.document.querySelector("#market-data-status-refresh")?.addEventListener("click", () => this.loadStatus());
  }

  setMessage(message, kind = "neutral") {
    const element = this.document.querySelector("#market-data-message");
    if (!element) return;
    element.textContent = message;
    element.className = `market-data-message market-data-message-${kind}`;
  }

  setBusy(busy) {
    this.running = busy;
    this.document.querySelectorAll("[data-market-refresh]").forEach((button) => {
      button.disabled = busy;
    });
    const indicator = this.document.querySelector("#market-data-progress");
    if (indicator) indicator.hidden = !busy;
  }

  async loadStatus() {
    try {
      const status = await this.getStatus();
      this.renderStatus(status);
    } catch (error) {
      this.setMessage(error?.message || "Nie udało się pobrać stanu notowań.", "error");
    }
  }

  renderStatus(status) {
    const container = this.document.querySelector("#market-data-status");
    if (!container) return;
    const markets = (status.targets_by_market || [])
      .map((item) => `<span>${escapeHtml(item.market)}: <strong>${Number(item.count || 0)}</strong></span>`)
      .join("");
    container.innerHTML = `
      <div><span>Instrumenty do aktualizacji</span><strong>${Number(status.target_count || 0)}</strong></div>
      <div><span>Zapisane notowania</span><strong>${Number(status.quote_count || 0)}</strong></div>
      <div><span>Ostatnie notowanie</span><strong>${escapeHtml(status.last_quote_time || "Brak")}</strong></div>
      <div><span>Ostatni kurs walut</span><strong>${escapeHtml(status.last_fx_time || "Brak")}</strong></div>
      <p class="market-data-markets">${markets || "Brak instrumentów."}</p>
    `;
  }

  renderResult(result) {
    const container = this.document.querySelector("#market-data-result");
    if (!container) return;
    const failed = (result.failed || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("");
    container.innerHTML = `
      <div class="market-data-result-grid">
        <span>Zakres<strong>${escapeHtml(result.scope)}</strong></span>
        <span>Celów<strong>${Number(result.targets || 0)}</strong></span>
        <span>Zaktualizowano<strong>${Number(result.updated || 0)}</strong></span>
        <span>Błędy<strong>${Number(result.failed_count || 0)}</strong></span>
        <span>Snapshoty<strong>${Number(result.manual_snapshots || 0)}</strong></span>
        <span>Czas<strong>${Number(result.duration_ms || 0)} ms</strong></span>
      </div>
      ${failed ? `<details><summary>Lista błędów</summary><ul>${failed}</ul></details>` : '<p class="positive">Wszystkie dostępne notowania zaktualizowano poprawnie.</p>'}
    `;
  }

  async run(scope) {
    if (this.running) return;
    this.setBusy(true);
    this.setMessage(`Aktualizacja ${scope === "ALL" ? "wszystkich rynków" : scope} w toku…`, "pending");
    try {
      const result = await this.refresh(scope);
      this.renderResult(result);
      this.setMessage(`Zakończono: ${result.updated}/${result.targets} notowań.`, result.failed_count ? "warning" : "success");
      await this.loadStatus();
      this.document.dispatchEvent(new CustomEvent("inwestor:market-data-updated", { detail: result }));
    } catch (error) {
      this.setMessage(error?.message || "Aktualizacja notowań nie powiodła się.", "error");
    } finally {
      this.setBusy(false);
    }
  }
}
