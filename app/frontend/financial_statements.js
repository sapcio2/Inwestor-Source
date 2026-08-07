function fmt(value, currency = "") {
  if (value === null || value === undefined || value === "") return "—";
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  return new Intl.NumberFormat("pl-PL", { maximumFractionDigits: 2 }).format(n) + (currency ? ` ${currency}` : "");
}

export class FinancialStatementsView {
  constructor(documentRef, api) {
    this.document = documentRef;
    this.api = api;
    this.loading = false;
    this.search = "";
    this.periodType = "";
    this.bind();
  }

  el(id) { return this.document.getElementById(id); }

  bind() {
    this.el("financial-statements-refresh")?.addEventListener("click", () => this.load());
    this.el("financial-statements-import-universe")?.addEventListener("click", () => this.importUniverse());
    this.el("financial-statements-items-body")?.addEventListener("click", (event) => {
      const button = event.target.closest("[data-fs-import-one]");
      if (!button) return;
      this.importOne(button.dataset.market, button.dataset.ticker, button);
    });
    this.el("financial-statements-search")?.addEventListener("input", (event) => {
      this.search = String(event.target.value || "").trim().toUpperCase();
      this.renderItems(this.items || []);
    });
    this.el("financial-statements-period-filter")?.addEventListener("change", (event) => {
      this.periodType = String(event.target.value || "");
      this.load();
    });
  }

  async load() {
    if (this.loading) return;
    this.loading = true;
    this.setMessage("Ładowanie sprawozdań…");
    try {
      const [status, data, importStatus] = await Promise.all([
        this.api.getStatus(),
        this.api.getStatements(this.periodType ? { period_type: this.periodType } : {}),
        this.api.getImportStatus(),
      ]);
      this.items = data.items || [];
      this.renderStatus(status);
      this.renderImportStatus(importStatus);
      this.renderItems(this.items);
      this.setMessage(this.items.length ? "" : "Brak zapisanych sprawozdań. Użyj importu Yahoo Finance, aby pobrać dostępne raporty.");
    } catch (error) {
      this.setMessage(error?.message || "Nie udało się pobrać sprawozdań.", true);
    } finally {
      this.loading = false;
    }
  }

  renderStatus(status) {
    const map = {
      "financial-statements-total": status.total,
      "financial-statements-instruments": status.instruments,
      "financial-statements-annual": status.annual_count,
      "financial-statements-quarterly": status.quarterly_count,
    };
    Object.entries(map).forEach(([id, value]) => {
      const node = this.el(id);
      if (node) node.textContent = value ?? 0;
    });
    const latest = this.el("financial-statements-latest");
    if (latest) latest.textContent = status.latest_report || "—";
  }


renderImportStatus(status) {
  const last = status?.last_sync;
  const node = this.el("financial-statements-import-status");
  if (!node) return;
  if (!last) {
    node.textContent = "Brak synchronizacji.";
    return;
  }
  node.textContent = `${last.status} · ${last.market}:${last.ticker} · zapisano ${last.saved_count} · ${last.finished_at || ""}`;
}


async importOne(market, ticker, button) {
  if (!market || !ticker) return;
  if (button) button.disabled = true;
  this.setMessage(`Importowanie ${market}:${ticker} z Yahoo Finance…`);
  try {
    const result = await this.api.importOne(market, ticker);
    if (result.status === "ERROR") {
      this.setMessage(`Import ${market}:${ticker}: ${result.error || "błąd providera"}`, true);
    } else {
      this.setMessage(`Import ${market}:${ticker}: zapisano ${result.saved_count}, pominięto ${result.skipped_count}.`);
      await this.load();
    }
  } catch (error) {
    this.setMessage(error?.message || `Import ${market}:${ticker} nie powiódł się.`, true);
  } finally {
    if (button) button.disabled = false;
  }
}

async importUniverse() {
  const button = this.el("financial-statements-import-universe");
  if (button) button.disabled = true;
  this.setMessage("Importowanie sprawozdań aktywnego universum…");
  try {
    const result = await this.api.importUniverse();
    this.setMessage(`Import zakończony: ${result.successful}/${result.targets} spółek, zapisano ${result.saved_count} raportów.`);
    await this.load();
  } catch (error) {
    this.setMessage(error?.message || "Import universum nie powiódł się.", true);
  } finally {
    if (button) button.disabled = false;
  }
}

  renderItems(items) {
    const body = this.el("financial-statements-items-body");
    if (!body) return;
    const visible = items.filter((item) => {
      if (!this.search) return true;
      return `${item.market} ${item.ticker}`.toUpperCase().includes(this.search);
    });
    if (!visible.length) {
      body.innerHTML = '<tr><td colspan="13" class="empty-state">Brak sprawozdań spełniających kryteria.</td></tr>';
      return;
    }
    body.innerHTML = visible.map((item) => `
      <tr>
        <td><strong>${item.ticker}</strong><small>${item.market}</small></td>
        <td>${item.period_end}</td>
        <td>${item.period_type === "ANNUAL" ? "Roczny" : "Kwartalny"}</td>
        <td class="numeric">${fmt(item.revenue, item.currency)}</td>
        <td class="numeric">${fmt(item.ebitda, item.currency)}</td>
        <td class="numeric">${fmt(item.ebit, item.currency)}</td>
        <td class="numeric">${fmt(item.net_income, item.currency)}</td>
        <td class="numeric">${fmt(item.eps, item.currency)}</td>
        <td class="numeric">${fmt(item.operating_cash_flow, item.currency)}</td>
        <td class="numeric">${fmt(item.free_cash_flow, item.currency)}</td>
        <td class="numeric">${fmt(item.equity, item.currency)}</td>
        <td>${item.source || "—"}</td>
        <td><button class="button button-small button-secondary" type="button" data-fs-import-one data-market="${item.market}" data-ticker="${item.ticker}">Importuj</button></td>
      </tr>
    `).join("");
  }

  setMessage(text, error = false) {
    const node = this.el("financial-statements-message");
    if (!node) return;
    node.hidden = !text;
    node.textContent = text || "";
    node.className = error ? "operation-message negative" : "operation-message";
  }
}
