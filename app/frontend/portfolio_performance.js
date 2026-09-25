function perfEscape(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function perfMoney(value) {
  return new Intl.NumberFormat("pl-PL", {
    style: "currency", currency: "PLN", maximumFractionDigits: 2,
  }).format(Number(value || 0));
}

function perfMetric(value, suffix = "", digits = 2) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "za mało danych";
  const number = Number(value);
  return `${number > 0 ? "+" : ""}${number.toLocaleString("pl-PL", {
    minimumFractionDigits: digits, maximumFractionDigits: digits,
  })}${suffix}`;
}

class PortfolioPerformanceView {
  constructor(root = document) {
    this.root = root;
    this.loaded = false;
    this.report = null;
    this.activeSection = "overview";
    this.simulatorView = null;
    this.capitalPlanView = null;
    this.dividendCenterView = null;
    this.reportCenterView = null;
    this.capitalPlanLoading = false;
    this.simulatorLoading = false;
    this.dividendCenterLoading = false;
    this.reportCenterLoading = false;
    this.bind();
  }
  element(id) { return this.root.querySelector(`#${id}`); }
  bind() {
    this.root.querySelectorAll("[data-portfolio-subview]").forEach((button) => {
      button.addEventListener("click", () => this.switchRoot(button.dataset.portfolioSubview));
    });
    this.root.querySelectorAll("[data-performance-section]").forEach((button) => {
      button.addEventListener("click", () => this.switchSection(button.dataset.performanceSection));
    });
    this.element("portfolio-performance-refresh")?.addEventListener("click", () => this.load(true));
  }
  switchRoot(target) {
    const view = this.element("portfolio-view"); if (!view) return;
    const performance = target === "performance";
    const simulator = target === "simulator";
    const capitalPlan = target === "capital-plan";
    const dividends = target === "dividends";
    const reports = target === "reports";
    view.classList.toggle("show-performance", performance);
    const specialPanels = new Set(["portfolio-simulator-panel", "portfolio-capital-plan-panel", "portfolio-dividend-center-panel", "portfolio-report-center-panel"]);
    const simulatorPanel = this.element("portfolio-simulator-panel");
    const capitalPlanPanel = this.element("portfolio-capital-plan-panel");
    const dividendCenterPanel = this.element("portfolio-dividend-center-panel");
    const reportCenterPanel = this.element("portfolio-report-center-panel");
    const special = simulator || capitalPlan || dividends || reports;
    if (special) {
      Array.from(view.children).forEach((child) => {
        if (child.classList.contains("portfolio-main-heading") || child.classList.contains("portfolio-subview-switch") || specialPanels.has(child.id)) return;
        child.dataset.specialPreviousHidden = child.hidden ? "1" : "0";
        child.hidden = true;
      });
      if (simulatorPanel) simulatorPanel.hidden = !simulator;
      if (capitalPlanPanel) capitalPlanPanel.hidden = !capitalPlan;
      if (dividendCenterPanel) dividendCenterPanel.hidden = !dividends;
      if (reportCenterPanel) reportCenterPanel.hidden = !reports;
      if (simulator) this.loadSimulator();
      if (capitalPlan) this.loadCapitalPlan();
      if (dividends) this.loadDividendCenter();
      if (reports) this.loadReportCenter();
    } else {
      Array.from(view.children).forEach((child) => {
        if (!("specialPreviousHidden" in child.dataset)) return;
        child.hidden = child.dataset.specialPreviousHidden === "1";
        delete child.dataset.specialPreviousHidden;
      });
      if (simulatorPanel) simulatorPanel.hidden = true;
      if (capitalPlanPanel) capitalPlanPanel.hidden = true;
      if (dividendCenterPanel) dividendCenterPanel.hidden = true;
      if (reportCenterPanel) reportCenterPanel.hidden = true;
    }
    this.root.querySelectorAll("[data-portfolio-subview]").forEach((button) => {
      button.classList.toggle("is-active", button.dataset.portfolioSubview === target);
    });
    if (performance && !this.loaded) this.load();
  }

  async loadReportCenter() {
    if (this.reportCenterView) {
      await this.reportCenterView.activate();
      return;
    }
    if (this.reportCenterLoading) return;
    this.reportCenterLoading = true;
    const message = this.element("report-center-message");
    try {
      const module = await import("./report_center.js?v=opmeahfix5");
      this.reportCenterView = new module.ReportCenterView(this.root);
      await this.reportCenterView.activate();
    } catch (error) {
      if (message) {
        message.hidden = false;
        message.textContent = `Nie udało się uruchomić Centrum Raportów: ${error?.message || error}`;
        message.className = "operation-message report-center-message-error";
      }
    } finally {
      this.reportCenterLoading = false;
    }
  }

  async loadDividendCenter() {
    if (this.dividendCenterView) { await this.dividendCenterView.activate(); return; }
    if (this.dividendCenterLoading) return;
    this.dividendCenterLoading = true;
    const message = this.element("dividend-center-message");
    try {
      const module = await import("./dividend_center.js");
      this.dividendCenterView = new module.DividendCenterView(this.root);
      await this.dividendCenterView.activate();
    } catch (error) {
      if (message) { message.hidden = false; message.textContent = `Nie udało się uruchomić Centrum Dywidend: ${error?.message || error}`; message.className = "operation-message dividend-center-message-error"; }
    } finally { this.dividendCenterLoading = false; }
  }

  async loadCapitalPlan() {
    if (this.capitalPlanView) { await this.capitalPlanView.activate(); return; }
    if (this.capitalPlanLoading) return;
    this.capitalPlanLoading = true;
    const message = this.element("capital-plan-message");
    try {
      const module = await import("./capital_plan.js");
      this.capitalPlanView = new module.CapitalPlanView(this.root);
      await this.capitalPlanView.activate();
    } catch (error) {
      if (message) { message.hidden = false; message.textContent = `Nie udało się uruchomić Planu kapitału: ${error?.message || error}`; message.className = "operation-message capital-plan-message-error"; }
    } finally { this.capitalPlanLoading = false; }
  }

  async loadSimulator() {
    if (this.simulatorView) {
      await this.simulatorView.activate();
      return;
    }
    if (this.simulatorLoading) return;

    this.simulatorLoading = true;
    const message = this.element("portfolio-simulator-message");
    try {
      const module = await import("./portfolio_simulator.js");
      this.simulatorView = new module.PortfolioSimulatorView(this.root);
      await this.simulatorView.activate();
    } catch (error) {
      if (message) {
        message.hidden = false;
        message.textContent = `Nie udało się uruchomić Symulatora: ${error?.message || error}`;
        message.className = "operation-message simulator-message-error";
      }
    } finally {
      this.simulatorLoading = false;
    }
  }
  switchSection(section) {
    this.activeSection = section;
    this.root.querySelectorAll("[data-performance-section]").forEach((button) => {
      button.classList.toggle("is-active", button.dataset.performanceSection === section);
    });
    this.root.querySelectorAll("[data-performance-panel]").forEach((panel) => {
      panel.hidden = panel.dataset.performancePanel !== section;
    });
  }
  setMessage(text, kind = "neutral") {
    const node = this.element("portfolio-performance-message"); if (!node) return;
    node.hidden = !text; node.textContent = text || ""; node.className = `operation-message performance-message-${kind}`;
  }
  async load(force = false) {
    if (this.loaded && !force) return;
    this.setMessage("Pobieranie wyników portfela…", "pending");
    try {
      const response = await fetch("/api/v1/portfolio/performance", {
        credentials: "same-origin", headers: { "Accept": "application/json" },
      });
      if (!response.ok) {
        const body = await response.json().catch(() => ({})); throw new Error(body.detail || `HTTP ${response.status}`);
      }
      this.report = await response.json(); this.loaded = true; this.render(); this.setMessage("", "success");
    } catch (error) {
      this.setMessage(error?.message || "Nie udało się pobrać wyników portfela.", "error");
    }
  }
  render() {
    const metrics = this.report?.metrics || {};
    const values = {
      "portfolio-performance-value": perfMoney(metrics.current_value),
      "portfolio-performance-xirr": perfMetric(metrics.xirr_pct, "%"),
      "portfolio-performance-cagr": perfMetric(metrics.cagr_pct, "%"),
      "portfolio-performance-drawdown": perfMetric(metrics.max_drawdown_pct, "%"),
      "portfolio-performance-volatility": perfMetric(metrics.volatility_pct, "%"),
      "portfolio-performance-sharpe": perfMetric(metrics.sharpe, "", 2),
      "portfolio-performance-sortino": perfMetric(metrics.sortino, "", 2),
      "portfolio-performance-best-month": perfMetric(metrics.best_month_pct, "%"),
      "portfolio-performance-worst-month": perfMetric(metrics.worst_month_pct, "%"),
      "portfolio-performance-days": String(metrics.snapshot_count || 0),
    };
    Object.entries(values).forEach(([id, value]) => { const node = this.element(id); if (node) node.textContent = value; });
    this.renderMonthly(); this.renderBenchmarks(); this.renderDecisions(); this.renderHistory();
  }
  renderMonthly() {
    const body = this.element("portfolio-performance-monthly-body"); if (!body) return;
    const rows = this.report?.monthly_returns || [];
    const summary = this.report?.monthly_summary || {};

    const values = {
      "portfolio-monthly-count": String(summary.count ?? rows.length ?? 0),
      "portfolio-monthly-positive": summary.positive_rate_pct == null
        ? "—"
        : `${Number(summary.positive_count || 0)} · ${perfMetric(summary.positive_rate_pct, "%", 1)}`,
      "portfolio-monthly-average": perfMetric(summary.average_return_pct, "%"),
      "portfolio-monthly-latest": summary.latest_month
        ? `${perfEscape(summary.latest_month)} · ${perfMetric(summary.latest_return_pct, "%")}`
        : "—",
    };
    Object.entries(values).forEach(([id, value]) => {
      const node = this.element(id); if (node) node.innerHTML = value;
    });

    if (!rows.length) {
      body.innerHTML = '<tr><td colspan="2" class="empty-state">Za mało prywatnej historii do wyniku miesięcznego.</td></tr>'; return;
    }
    body.innerHTML = rows.slice().reverse().map((row) => `<tr><td>${perfEscape(row.month)}</td><td class="numeric"><strong>${perfMetric(row.return_pct, "%")}</strong></td></tr>`).join("");
  }
  renderBenchmarks() {
    const body = this.element("portfolio-performance-benchmarks-body"); if (!body) return;
    const rows = this.report?.benchmark_returns || [];
    const summary = this.report?.benchmark_summary || {};

    const bestLabel = summary.best_benchmark
      ? `${perfEscape(summary.best_benchmark)} · ${perfMetric(summary.best_benchmark_return_pct, "%")}`
      : "—";
    const values = {
      "portfolio-benchmark-count": String(summary.available_count ?? rows.length ?? 0),
      "portfolio-benchmark-portfolio-return": perfMetric(summary.portfolio_return_pct, "%"),
      "portfolio-benchmark-best": bestLabel,
      "portfolio-benchmark-advantage": perfMetric(summary.best_portfolio_advantage_pp, " pp"),
    };
    Object.entries(values).forEach(([id, value]) => {
      const node = this.element(id); if (node) node.innerHTML = value;
    });

    if (!rows.length) {
      const catalog = (this.report?.benchmarks || []).map((item) => perfEscape(item.name)).join(", ");
      body.innerHTML = `<tr><td colspan="8" class="empty-state">Porównanie wymaga co najmniej dwóch prywatnych migawek i historii benchmarków. Benchmarki uzupełnia „Aktualizuj wszystko”. Dostępne: ${catalog || "brak"}.</td></tr>`; return;
    }
    body.innerHTML = rows.map((row) => {
      const diff = row.difference_pp == null ? "—" : perfMetric(row.difference_pp, " pp");
      const verdict = row.outperformed === true ? " · portfel lepszy" : row.outperformed === false ? " · benchmark lepszy" : "";
      const tracking = perfMetric(row.tracking_error_pct, "%");
      const information = perfMetric(row.information_ratio, "", 2);
      const beta = perfMetric(row.beta, "", 2);
      const correlation = perfMetric(row.correlation, "", 2);
      return `<tr><td>${perfEscape(row.name)}</td><td class="numeric">${perfMetric(row.portfolio_return_pct, "%")}</td><td class="numeric">${perfMetric(row.return_pct, "%")}</td><td class="numeric">${diff}${perfEscape(verdict)}</td><td class="numeric">${tracking}</td><td class="numeric">${information}</td><td class="numeric">${beta}</td><td class="numeric">${correlation}</td></tr>`;
    }).join("");
  }
  renderDecisions() {
    const stats = this.report?.decision_statistics || {};
    const rows = Array.isArray(stats.rows) ? stats.rows : [];

    const pct = (value, digits = 2) => {
      if (value === null || value === undefined || Number.isNaN(Number(value))) return "—";
      const number = Number(value);
      return `${number >= 0 ? "+" : ""}${number.toFixed(digits)}%`;
    };

    const values = {
      "portfolio-decision-count": String(stats.count ?? 0),
      "portfolio-decision-average": pct(stats.average_return, 2),
      "portfolio-decision-seven": pct(stats.after_7?.success_rate, 1),
      "portfolio-decision-thirty": pct(stats.after_30?.success_rate, 1),
      "portfolio-decision-ninety": pct(stats.after_90?.success_rate, 1),
    };
    Object.entries(values).forEach(([id, value]) => {
      const node = this.element(id);
      if (node) node.textContent = value;
    });

    const body = this.element("portfolio-performance-decisions-body");
    if (!body) return;

    if (!rows.length) {
      body.innerHTML = '<tr><td colspan="6" class="empty-state">Brak ocenionych prywatnych decyzji dla tego użytkownika.</td></tr>';
      return;
    }

    body.innerHTML = rows
      .slice()
      .sort((a, b) => Number(b.return_pct || 0) - Number(a.return_pct || 0))
      .map((row) => `
        <tr>
          <td><strong>${perfEscape(row.ticker || "—")}</strong></td>
          <td>${perfEscape(row.action || "—")}</td>
          <td class="numeric">${Number(row.age_days || 0)}</td>
          <td class="numeric"><strong>${pct(row.return_pct, 2)}</strong></td>
          <td class="numeric">${Number(row.score || 0)}</td>
          <td class="numeric">${Number(row.confidence || 0)}%</td>
        </tr>
      `).join("");
  }

  renderHistory() {
    const node = this.element("portfolio-performance-history"); if (!node) return;
    const history = this.report?.history || []; const comparison = this.report?.comparison || [];
    if (!history.length) {
      node.innerHTML = `<div class="performance-history-empty"><strong>Brak prywatnej historii użytkownika.</strong><p>Pierwsza migawka zostanie zapisana automatycznie po odświeżeniu tego widoku.</p></div>`; return;
    }
    if (history.length === 1) {
      const row = history[0];
      node.innerHTML = `<div class="performance-history-empty"><strong>Pierwsza prywatna migawka została zapisana.</strong><p>${perfEscape(row.date)} · ${perfMoney(row.value)}. Wykres porównawczy zacznie być miarodajny po kolejnych dniach.</p></div>`; return;
    }
    if (comparison.length >= 2 && comparison.some((row) => Object.keys(row).some((key) => key !== "date" && key !== "Portfel"))) {
      this.renderComparisonChart(node, comparison); return;
    }
    this.renderValueChart(node, history);
  }
  renderComparisonChart(node, rows) {
    const width = 960, height = 320, padX = 48, padY = 30;
    const names = [];
    rows.forEach((row) => Object.keys(row).forEach((key) => { if (key !== "date" && !names.includes(key)) names.push(key); }));
    const allValues = rows.flatMap((row) => names.map((name) => Number(row[name])).filter(Number.isFinite));
    const minValue = Math.min(...allValues), maxValue = Math.max(...allValues), span = Math.max(1, maxValue - minValue);
    const x = (i) => padX + i * ((width - padX * 2) / Math.max(1, rows.length - 1));
    const y = (v) => height - padY - ((v - minValue) / span) * (height - padY * 2);
    const lines = names.map((name, idx) => {
      const points = rows.map((row, i) => { const v = Number(row[name]); return Number.isFinite(v) ? `${x(i).toFixed(1)},${y(v).toFixed(1)}` : null; }).filter(Boolean).join(" ");
      return `<polyline class="performance-comparison-line line-${idx}" data-series="${perfEscape(name)}" points="${points}" fill="none" stroke="currentColor" stroke-width="${name === "Portfel" ? 3.5 : 2}" vector-effect="non-scaling-stroke"></polyline>`;
    }).join("");
    const legend = names.map((name, idx) => `<span class="performance-comparison-legend-item line-${idx}" data-series="${perfEscape(name)}">${perfEscape(name)}</span>`).join("");
    node.innerHTML = `<div class="performance-chart-title"><strong>Portfel vs benchmarki</strong><span class="muted">Wspólny start = 100</span></div><div class="performance-history-chart performance-comparison-chart"><svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Porównanie portfela z benchmarkami"><line x1="${padX}" y1="${y(100).toFixed(1)}" x2="${width - padX}" y2="${y(100).toFixed(1)}" class="performance-baseline"></line>${lines}<text x="${padX}" y="${height - 7}" text-anchor="start">${perfEscape(rows[0].date)}</text><text x="${width - padX}" y="${height - 7}" text-anchor="end">${perfEscape(rows[rows.length - 1].date)}</text><text x="${padX}" y="18" text-anchor="start">${maxValue.toFixed(1)}</text><text x="${padX}" y="${height - padY - 5}" text-anchor="start">${minValue.toFixed(1)}</text></svg></div><div class="performance-comparison-legend">${legend}</div>`;
  }
  renderValueChart(node, rows) {
    const width = 960, height = 300, padX = 46, padY = 26;
    const values = rows.map((row) => Number(row.value || 0));
    const minValue = Math.min(...values), maxValue = Math.max(...values), span = Math.max(1, maxValue - minValue);
    const x = (i) => padX + i * ((width - padX * 2) / Math.max(1, rows.length - 1));
    const y = (v) => height - padY - ((v - minValue) / span) * (height - padY * 2);
    const points = rows.map((row, i) => `${x(i).toFixed(1)},${y(Number(row.value || 0)).toFixed(1)}`).join(" ");
    node.innerHTML = `<div class="performance-history-chart"><svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Historia wartości portfela"><polyline points="${points}" fill="none" stroke="currentColor" stroke-width="3" vector-effect="non-scaling-stroke"></polyline><text x="${padX}" y="${height - 6}" text-anchor="start">${perfEscape(rows[0].date)}</text><text x="${width - padX}" y="${height - 6}" text-anchor="end">${perfEscape(rows[rows.length - 1].date)}</text><text x="${padX}" y="18" text-anchor="start">${perfEscape(perfMoney(maxValue))}</text><text x="${padX}" y="${height - padY - 4}" text-anchor="start">${perfEscape(perfMoney(minValue))}</text></svg></div><div class="performance-history-summary"><span>Początek: <strong>${perfMoney(values[0])}</strong></span><span>Ostatnia wartość: <strong>${perfMoney(values[values.length - 1])}</strong></span><span>Migawki: <strong>${rows.length}</strong></span></div>`;
  }
}

const portfolioPerformanceView = new PortfolioPerformanceView(document);
export { PortfolioPerformanceView };
