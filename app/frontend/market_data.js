function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>'"]/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;",
  })[character]);
}

function formatPrice(value) {
  const number = Number(value);
  if (!Number.isFinite(number)) return "—";
  const fractionDigits = Math.abs(number) >= 1000 ? 2 : Math.abs(number) >= 1 ? 4 : 6;
  return number.toLocaleString("pl-PL", {
    minimumFractionDigits: 2,
    maximumFractionDigits: fractionDigits,
  });
}

function formatQuoteTime(value) {
  const raw = String(value || "").trim();
  if (!raw) return "—";
  return raw.replace("T", " ").replace(/(?:Z|[+-]\d{2}:\d{2})$/, "");
}

export class MarketDataView {
  constructor(documentRef, { getStatus, getQuotes, refresh }) {
    this.document = documentRef;
    this.getStatus = getStatus;
    this.getQuotes = getQuotes;
    this.refresh = refresh;
    this.running = false;
    this.quotes = [];
    this.search = "";
    this.market = "";
    this.bind();
  }

  bind() {
    this.document.querySelectorAll("[data-market-refresh]").forEach((button) => {
      button.addEventListener("click", () => this.run(button.dataset.marketRefresh));
    });
    this.document.querySelector("#market-data-status-refresh")?.addEventListener("click", () => this.load());

    this.document.querySelector("#market-data-quotes-search")?.addEventListener("input", (event) => {
      this.search = String(event.target?.value || "").trim().toLowerCase();
      this.renderQuotes();
    });

    this.document.querySelector("#market-data-quotes-market")?.addEventListener("change", (event) => {
      this.market = String(event.target?.value || "").trim().toUpperCase();
      this.renderQuotes();
    });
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

  async load() {
    await Promise.all([this.loadStatus(), this.loadQuotes()]);
  }

  async loadStatus() {
    try {
      const status = await this.getStatus();
      this.renderStatus(status);
    } catch (error) {
      this.setMessage(error?.message || "Nie udało się pobrać stanu notowań.", "error");
    }
  }

  async loadQuotes() {
    const body = this.document.querySelector("#market-data-quotes-body");
    if (body) {
      body.innerHTML = '<tr><td colspan="7" class="empty-state">Ładowanie notowań…</td></tr>';
    }

    try {
      const payload = await this.getQuotes();
      this.quotes = Array.isArray(payload?.items) ? payload.items : [];
      this.renderQuotes();
    } catch (error) {
      if (body) {
        body.innerHTML = `<tr><td colspan="7" class="empty-state">${escapeHtml(
          error?.message || "Nie udało się pobrać notowań."
        )}</td></tr>`;
      }
      const count = this.document.querySelector("#market-data-quotes-count");
      if (count) count.textContent = "Błąd";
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

  visibleQuotes() {
    return this.quotes.filter((item) => {
      const market = String(item.market || "").trim().toUpperCase();
      if (this.market && market !== this.market) return false;

      if (!this.search) return true;
      const haystack = [
        item.ticker,
        item.name,
        item.market,
        item.provider_ticker,
        item.currency,
        item.source,
      ].map((value) => String(value || "").toLowerCase()).join(" ");
      return haystack.includes(this.search);
    });
  }

  renderQuotes() {
    const body = this.document.querySelector("#market-data-quotes-body");
    const count = this.document.querySelector("#market-data-quotes-count");
    if (!body) return;

    const items = this.visibleQuotes();
    if (count) count.textContent = `${items.length} / ${this.quotes.length}`;

    if (!items.length) {
      body.innerHTML = '<tr><td colspan="7" class="empty-state">Brak notowań dla wybranych filtrów.</td></tr>';
      return;
    }

    body.innerHTML = items.map((item) => `
      <tr>
        <td><strong>${escapeHtml(item.ticker || "—")}</strong></td>
        <td>${escapeHtml(item.name || "—")}</td>
        <td>${escapeHtml(item.market || "—")}</td>
        <td class="numeric"><strong>${formatPrice(item.price)}</strong></td>
        <td>${escapeHtml(item.currency || "—")}</td>
        <td>${escapeHtml(formatQuoteTime(item.quote_time))}</td>
        <td>${escapeHtml(item.source || "—")}</td>
      </tr>
    `).join("");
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
      await this.load();
      this.document.dispatchEvent(new CustomEvent("inwestor:market-data-updated", { detail: result }));
    } catch (error) {
      this.setMessage(error?.message || "Aktualizacja notowań nie powiodła się.", "error");
    } finally {
      this.setBusy(false);
    }
  }
}
