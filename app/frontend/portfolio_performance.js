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
    style: "currency",
    currency: "PLN",
    maximumFractionDigits: 2,
  }).format(Number(value || 0));
}

function perfMetric(value, suffix = "", digits = 2) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return "za mało danych";
  }
  const number = Number(value);
  return `${number > 0 ? "+" : ""}${number.toLocaleString("pl-PL", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  })}${suffix}`;
}

class PortfolioPerformanceView {
  constructor(root = document) {
    this.root = root;
    this.loaded = false;
    this.report = null;
    this.activeSection = "overview";
    this.bind();
  }

  element(id) {
    return this.root.querySelector(`#${id}`);
  }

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
    const view = this.element("portfolio-view");
    if (!view) return;

    const performance = target === "performance";
    view.classList.toggle("show-performance", performance);

    this.root.querySelectorAll("[data-portfolio-subview]").forEach((button) => {
      button.classList.toggle("is-active", button.dataset.portfolioSubview === target);
    });

    if (performance && !this.loaded) this.load();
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
    const node = this.element("portfolio-performance-message");
    if (!node) return;
    node.hidden = !text;
    node.textContent = text || "";
    node.className = `operation-message performance-message-${kind}`;
  }

  async load(force = false) {
    if (this.loaded && !force) return;
    this.setMessage("Pobieranie wyników portfela…", "pending");

    try {
      const response = await fetch("/api/v1/portfolio/performance", {
        credentials: "same-origin",
        headers: { "Accept": "application/json" },
      });
      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(body.detail || `HTTP ${response.status}`);
      }
      this.report = await response.json();
      this.loaded = true;
      this.render();
      this.setMessage("", "success");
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
      "portfolio-performance-sharpe": perfMetric(metrics.sharpe, "", 2),
      "portfolio-performance-sortino": perfMetric(metrics.sortino, "", 2),
      "portfolio-performance-days": String(metrics.snapshot_count || 0),
    };
    Object.entries(values).forEach(([id, value]) => {
      const node = this.element(id);
      if (node) node.textContent = value;
    });

    this.renderMonthly();
    this.renderBenchmarks();
    this.renderHistory();
  }

  renderMonthly() {
    const body = this.element("portfolio-performance-monthly-body");
    if (!body) return;
    const rows = this.report?.monthly_returns || [];
    if (!rows.length) {
      body.innerHTML = '<tr><td colspan="2" class="empty-state">Za mało prywatnej historii do wyniku miesięcznego.</td></tr>';
      return;
    }
    body.innerHTML = rows.slice().reverse().map((row) => `
      <tr>
        <td>${perfEscape(row.month)}</td>
        <td class="numeric"><strong>${perfMetric(row.return_pct, "%")}</strong></td>
      </tr>
    `).join("");
  }

  renderBenchmarks() {
    const body = this.element("portfolio-performance-benchmarks-body");
    if (!body) return;
    const rows = this.report?.benchmark_returns || [];
    if (!rows.length) {
      const catalog = (this.report?.benchmarks || []).map((item) => perfEscape(item.name)).join(", ");
      body.innerHTML = `<tr><td colspan="3" class="empty-state">Porównanie wymaga co najmniej dwóch prywatnych migawek portfela. Dostępne benchmarki: ${catalog || "brak"}.</td></tr>`;
      return;
    }
    body.innerHTML = rows.map((row) => `
      <tr>
        <td>${perfEscape(row.name)}</td>
        <td class="numeric">${perfMetric(row.return_pct, "%")}</td>
        <td class="numeric">${row.difference_pp == null ? "—" : perfMetric(row.difference_pp, " pp")}</td>
      </tr>
    `).join("");
  }

  renderHistory() {
    const node = this.element("portfolio-performance-history");
    if (!node) return;
    const rows = this.report?.history || [];

    if (!rows.length) {
      node.innerHTML = `
        <div class="performance-history-empty">
          <strong>Brak prywatnej historii użytkownika.</strong>
          <p>Pierwsza migawka zostanie zapisana automatycznie po odświeżeniu tego widoku.</p>
        </div>`;
      return;
    }

    if (rows.length === 1) {
      const row = rows[0];
      node.innerHTML = `
        <div class="performance-history-empty">
          <strong>Pierwsza prywatna migawka została zapisana.</strong>
          <p>${perfEscape(row.date)} · ${perfMoney(row.value)}. Wykres i metryki zmian zaczną być miarodajne po zapisaniu kolejnych dni.</p>
        </div>`;
      return;
    }

    const width = 960;
    const height = 300;
    const padX = 46;
    const padY = 26;
    const values = rows.map((row) => Number(row.value || 0));
    const minValue = Math.min(...values);
    const maxValue = Math.max(...values);
    const span = Math.max(1, maxValue - minValue);
    const x = (index) => padX + index * ((width - padX * 2) / Math.max(1, rows.length - 1));
    const y = (value) => height - padY - ((value - minValue) / span) * (height - padY * 2);
    const points = rows.map((row, index) => `${x(index).toFixed(1)},${y(Number(row.value || 0)).toFixed(1)}`).join(" ");

    node.innerHTML = `
      <div class="performance-history-chart">
        <svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Historia wartości portfela">
          <polyline points="${points}" fill="none" stroke="currentColor" stroke-width="3" vector-effect="non-scaling-stroke"></polyline>
          <text x="${padX}" y="${height - 6}" text-anchor="start">${perfEscape(rows[0].date)}</text>
          <text x="${width - padX}" y="${height - 6}" text-anchor="end">${perfEscape(rows[rows.length - 1].date)}</text>
          <text x="${padX}" y="18" text-anchor="start">${perfEscape(perfMoney(maxValue))}</text>
          <text x="${padX}" y="${height - padY - 4}" text-anchor="start">${perfEscape(perfMoney(minValue))}</text>
        </svg>
      </div>
      <div class="performance-history-summary">
        <span>Początek: <strong>${perfMoney(values[0])}</strong></span>
        <span>Ostatnia wartość: <strong>${perfMoney(values[values.length - 1])}</strong></span>
        <span>Migawki: <strong>${rows.length}</strong></span>
      </div>`;
  }
}

const portfolioPerformanceView = new PortfolioPerformanceView(document);

export { PortfolioPerformanceView };
