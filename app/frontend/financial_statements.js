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
    this.el("comparable-form")?.addEventListener("submit", (event) => { event.preventDefault(); this.runComparables(); });
    this.el("dcf-form")?.addEventListener("submit", (event) => { event.preventDefault(); this.runDCF(); });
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
    this.el("financial-ratios-period-filter")?.addEventListener("change", () => this.loadRatios());
    this.el("financial-growth-period-filter")?.addEventListener("change", () => this.loadGrowth());
    this.el("financial-statements-period-filter")?.addEventListener("change", (event) => {
      this.periodType = String(event.target.value || "");
      this.load();
    });
  }



async runComparables() {
  const market = String(this.el("comparable-market")?.value || "").trim().toUpperCase();
  const ticker = String(this.el("comparable-ticker")?.value || "").trim().toUpperCase();
  if (!market || !ticker) return;
  const button = this.el("comparable-form")?.querySelector('button[type="submit"]');
  if (button) button.disabled = true;
  this.setComparableMessage(`Wyliczanie porównawcze ${market}:${ticker}…`);
  try {
    const result = await this.api.calculateComparableValuation(market, ticker);
    this.renderComparables(result);
    this.setComparableMessage("Wycena porównawcza wyliczona.");
  } catch (error) {
    this.el("comparable-result")?.setAttribute("hidden", "");
    this.setComparableMessage(error?.message || "Nie udało się wyliczyć wyceny porównawczej.", true);
  } finally {
    if (button) button.disabled = false;
  }
}

setComparableMessage(text, error = false) {
  const node = this.el("comparable-message");
  if (!node) return;
  node.textContent = text || "";
  node.hidden = !text;
  node.className = error ? "operation-message negative" : "operation-message";
}

renderComparables(result) {
  const currency = result.currency || "";
  const money = (value) => value === null || value === undefined
    ? "—"
    : `${new Intl.NumberFormat("pl-PL", { maximumFractionDigits: 2 }).format(Number(value))}${currency ? ` ${currency}` : ""}`;
  const number = (value) => value === null || value === undefined
    ? "—"
    : new Intl.NumberFormat("pl-PL", { maximumFractionDigits: 2 }).format(Number(value));
  const percent = (value) => value === null || value === undefined
    ? "—"
    : `${new Intl.NumberFormat("pl-PL", { maximumFractionDigits: 1 }).format(Number(value))}%`;

  const values = {
    "comparable-bear": money(result.bear_value),
    "comparable-base": money(result.base_value),
    "comparable-bull": money(result.bull_value),
    "comparable-price": money(result.current_price),
    "comparable-upside": percent(result.upside_pct),
    "comparable-confidence": `${result.confidence_score ?? 0}%`,
  };
  Object.entries(values).forEach(([id, value]) => {
    const node = this.el(id);
    if (node) node.textContent = value;
  });

  const source = this.el("comparable-source");
  if (source) {
    const basis = result.peer_source === "SECTOR" ? `sektor ${result.sector || "—"}` : `rynek ${result.market}`;
    source.textContent = `Baza porównawcza: ${basis} · ${result.peer_universe_count} potencjalnych peerów.`;
  }

  const warnings = this.el("comparable-warnings");
  if (warnings) {
    const items = [
      ...(result.warnings || []),
      ...(result.skipped || []).map((item) => `${item.model}: ${item.reason}`),
    ];
    warnings.innerHTML = items.map((item) => `<li>${item}</li>`).join("");
    warnings.hidden = !items.length;
  }

  const body = this.el("comparable-models-body");
  if (body) {
    body.innerHTML = (result.models || []).map((item) => `
      <tr>
        <td><strong>${item.label}</strong></td>
        <td>${item.peer_count} · ${item.peer_source}</td>
        <td class="numeric">${number(item.current_multiple)}</td>
        <td class="numeric">${number(item.target_p25)}</td>
        <td class="numeric">${number(item.target_median)}</td>
        <td class="numeric">${number(item.target_p75)}</td>
        <td class="numeric">${money(item.bear_value)}</td>
        <td class="numeric">${money(item.base_value)}</td>
        <td class="numeric">${money(item.bull_value)}</td>
      </tr>
    `).join("");
  }
  this.el("comparable-result")?.removeAttribute("hidden");
}

dcfNumber(id, fallback = null) {
  const raw = this.el(id)?.value;
  if (raw === "" || raw === null || raw === undefined) return fallback;
  const value = Number(raw);
  return Number.isFinite(value) ? value : fallback;
}

async runDCF() {
  const market = String(this.el("dcf-market")?.value || "").trim().toUpperCase();
  const ticker = String(this.el("dcf-ticker")?.value || "").trim().toUpperCase();
  if (!market || !ticker) return;
  const button = this.el("dcf-form")?.querySelector('button[type="submit"]');
  if (button) button.disabled = true;
  this.setDCFMessage(`Wyliczanie DCF dla ${market}:${ticker}…`);
  try {
    const result = await this.api.calculateDCF(market, ticker, {
      forecast_years: this.dcfNumber("dcf-years", 10),
      forecast_growth_pct: this.dcfNumber("dcf-growth", null),
      wacc_pct: this.dcfNumber("dcf-wacc", 10),
      terminal_growth_pct: this.dcfNumber("dcf-terminal-growth", 2.5),
      margin_of_safety_pct: this.dcfNumber("dcf-mos", 20),
    });
    this.renderDCF(result);
    this.setDCFMessage("DCF wyliczone.", false);
  } catch (error) {
    this.el("dcf-result")?.setAttribute("hidden", "");
    this.setDCFMessage(error?.message || "Nie udało się wyliczyć DCF.", true);
  } finally {
    if (button) button.disabled = false;
  }
}

setDCFMessage(text, error = false) {
  const node = this.el("dcf-message");
  if (!node) return;
  node.textContent = text || "";
  node.hidden = !text;
  node.className = error ? "operation-message negative" : "operation-message";
}

renderDCF(result) {
  const currency = result.currency || "";
  const money = (value) => value === null || value === undefined
    ? "—"
    : `${new Intl.NumberFormat("pl-PL", { maximumFractionDigits: 2 }).format(Number(value))}${currency ? ` ${currency}` : ""}`;
  const percent = (value) => value === null || value === undefined
    ? "—"
    : `${new Intl.NumberFormat("pl-PL", { maximumFractionDigits: 2 }).format(Number(value))}%`;

  const values = {
    "dcf-intrinsic": money(result.intrinsic_value_per_share),
    "dcf-price": money(result.current_price),
    "dcf-upside": percent(result.upside_pct),
    "dcf-mos-value": money(result.margin_of_safety_value_per_share),
    "dcf-ev": money(result.enterprise_value),
    "dcf-equity": money(result.equity_value),
  };
  Object.entries(values).forEach(([id, value]) => {
    const node = this.el(id);
    if (node) node.textContent = value;
  });

  const assumptions = result.assumptions || {};
  const assumptionsNode = this.el("dcf-assumptions");
  if (assumptionsNode) {
    assumptionsNode.textContent =
      `FCF bazowy ${money(result.base_free_cash_flow)} · wzrost ${percent(assumptions.forecast_growth_pct)} (${result.growth_source}) · ` +
      `WACC ${percent(assumptions.wacc_pct)} · terminal ${percent(assumptions.terminal_growth_pct)} · ` +
      `${assumptions.forecast_years} lat · liczba akcji: ${result.shares_source || "brak"}`;
  }

  const warnings = this.el("dcf-warnings");
  if (warnings) {
    const items = result.warnings || [];
    warnings.innerHTML = items.map((item) => `<li>${item}</li>`).join("");
    warnings.hidden = !items.length;
  }

  const body = this.el("dcf-forecast-body");
  if (body) {
    body.innerHTML = (result.forecast || []).map((row) => `
      <tr>
        <td>${row.year}</td>
        <td class="numeric">${money(row.free_cash_flow)}</td>
        <td class="numeric">${money(row.present_value)}</td>
      </tr>
    `).join("");
  }
  this.el("dcf-result")?.removeAttribute("hidden");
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
      await this.loadRatios();
      await this.loadGrowth();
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
  if (!button || button.disabled) return;

  if (typeof this.api.importCoverage !== "function") {
    this.setMessage(
      "Brak API importu partiami Financial Statements.",
      "error",
    );
    return;
  }

  const originalLabel = button.textContent;
  button.disabled = true;

  const batchSize = 5;
  let batchNumber = 0;
  let totalProcessed = 0;
  let totalSuccessful = 0;
  let totalFailed = 0;
  let totalSaved = 0;
  let lastResult = null;

  try {
    this.setMessage(
      "Import Financial Statements uruchomiony partiami. Operację można bezpiecznie wznowić.",
    );

    while (true) {
      batchNumber += 1;
      button.textContent = `Import - partia ${batchNumber}...`;

      const result = await this.api.importCoverage({
        market: "",
        limit: batchSize,
        minAnnualReports: 2,
        skipRecentHours: 24,
      });
      lastResult = result;

      const processed = Number(result?.processed || 0);
      const successful = Number(result?.successful || 0);
      const failed = Number(result?.failed || 0);
      const saved = Number(result?.saved_count || 0);
      const remaining = Number(
        result?.remaining ?? result?.pending_targets ?? 0,
      );

      totalProcessed += processed;
      totalSuccessful += successful;
      totalFailed += failed;
      totalSaved += saved;

      this.setMessage(
        `Financial Statements - partia ${batchNumber}: ` +
        `${successful} OK / ${failed} błędów - zapisano ${saved} raportów - ` +
        `pozostało ${remaining}.`,
      );

      try {
        const status = await this.api.getStatus();
        this.renderStatus(status);
      } catch (_error) {
        // Import ma być kontynuowany nawet, gdy odświeżenie statusu chwilowo zawiedzie.
      }

      if (remaining <= 0 || processed <= 0) break;

      await new Promise((resolve) => setTimeout(resolve, 150));
    }

    const deferred = Number(lastResult?.retry_deferred || 0);
    this.setMessage(
      `Import zakończony partiami: przetworzono ${totalProcessed}, ` +
      `${totalSuccessful} OK, ${totalFailed} błędów, ` +
      `zapisano ${totalSaved} raportów` +
      (deferred
        ? `, odroczono ${deferred} ponownych prób.`
        : "."),
      totalFailed || deferred ? "warning" : "success",
    );

    await this.load();
  } catch (error) {
    this.setMessage(
      `Import zatrzymany po ${totalProcessed} spółkach: ` +
      `${error?.message || "błąd połączenia z backendem"}. ` +
      "Uruchom import ponownie - zapisany postęp zostanie zachowany.",
      "error",
    );
  } finally {
    button.disabled = false;
    button.textContent = originalLabel || "Importuj całe universum";
  }
}
growthMetric(item, metricName) {
  return (item.metrics || []).find((metric) => metric.metric === metricName) || {};
}

trendLabel(value) {
  if (value === "UP") return "↑ wzrostowy";
  if (value === "DOWN") return "↓ spadkowy";
  return "→ boczny";
}

async loadGrowth() {
  const periodType = this.el("financial-growth-period-filter")?.value || "ANNUAL";
  const body = this.el("financial-growth-body");
  if (body) body.innerHTML = '<tr><td colspan="9" class="empty-state">Ładowanie analizy wzrostu…</td></tr>';
  try {
    const data = await this.api.getGrowthUniverse(periodType);
    this.renderGrowth(data.items || []);
  } catch (error) {
    if (body) body.innerHTML = `<tr><td colspan="9" class="empty-state negative">${error?.message || "Nie udało się pobrać analizy wzrostu."}</td></tr>`;
  }
}

renderGrowth(items) {
  const body = this.el("financial-growth-body");
  if (!body) return;
  if (!items.length) {
    body.innerHTML = '<tr><td colspan="9" class="empty-state">Brak wystarczającej historii do analizy wzrostu.</td></tr>';
    return;
  }
  body.innerHTML = items.map((item) => {
    const revenue = this.growthMetric(item, "revenue");
    const eps = this.growthMetric(item, "eps");
    const netIncome = this.growthMetric(item, "net_income");
    const fcf = this.growthMetric(item, "free_cash_flow");
    return `
      <tr>
        <td><strong>${item.ticker}</strong><small>${item.market}</small></td>
        <td>${item.latest_period_end || "—"}</td>
        <td class="numeric">${this.ratio(revenue.yoy_pct, "%")}</td>
        <td class="numeric">${this.ratio(revenue.cagr_3y_pct, "%")}</td>
        <td class="numeric">${this.ratio(eps.yoy_pct, "%")}</td>
        <td class="numeric">${this.ratio(netIncome.yoy_pct, "%")}</td>
        <td class="numeric">${this.ratio(fcf.yoy_pct, "%")}</td>
        <td>${this.trendLabel(revenue.trend)}</td>
        <td>${revenue.consecutive_growth_periods ?? 0}</td>
      </tr>
    `;
  }).join("");
}

async loadRatios() {
  const periodType = this.el("financial-ratios-period-filter")?.value || "ANNUAL";
  const body = this.el("financial-ratios-body");
  if (body) body.innerHTML = '<tr><td colspan="12" class="empty-state">Ładowanie wskaźników…</td></tr>';
  try {
    const data = await this.api.getRatiosUniverse(periodType);
    this.renderRatios(data.items || []);
  } catch (error) {
    if (body) body.innerHTML = `<tr><td colspan="12" class="empty-state negative">${error?.message || "Nie udało się pobrać wskaźników."}</td></tr>`;
  }
}

ratio(value, suffix = "") {
  if (value === null || value === undefined || value === "") return "—";
  const number = Number(value);
  if (!Number.isFinite(number)) return "—";
  return `${new Intl.NumberFormat("pl-PL", { maximumFractionDigits: 2 }).format(number)}${suffix}`;
}

renderRatios(items) {
  const body = this.el("financial-ratios-body");
  if (!body) return;
  if (!items.length) {
    body.innerHTML = '<tr><td colspan="12" class="empty-state">Brak danych wystarczających do wyliczenia wskaźników.</td></tr>';
    return;
  }
  body.innerHTML = items.map((item) => `
    <tr>
      <td><strong>${item.ticker}</strong><small>${item.market}</small></td>
      <td>${item.period_end}</td>
      <td class="numeric">${this.ratio(item.roe_pct, "%")}</td>
      <td class="numeric">${this.ratio(item.roa_pct, "%")}</td>
      <td class="numeric">${this.ratio(item.roic_pct, "%")}</td>
      <td class="numeric">${this.ratio(item.ebitda_margin_pct, "%")}</td>
      <td class="numeric">${this.ratio(item.ebit_margin_pct, "%")}</td>
      <td class="numeric">${this.ratio(item.net_margin_pct, "%")}</td>
      <td class="numeric">${this.ratio(item.fcf_margin_pct, "%")}</td>
      <td class="numeric">${this.ratio(item.debt_to_equity)}</td>
      <td class="numeric">${this.ratio(item.current_ratio)}</td>
      <td class="numeric">${this.ratio(item.asset_turnover)}</td>
    </tr>
  `).join("");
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
