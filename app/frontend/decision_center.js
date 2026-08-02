const TEXT_SORT_FIELDS = new Set([
  "ticker",
  "name",
  "market",
  "recommendation",
  "risk",
]);

const text = (value) => String(value ?? "");

const numberValue = (value) => {
  if (value === null || value === "" || Number.isNaN(Number(value))) {
    return null;
  }
  return Number(value);
};

const escapeHtml = (value) => text(value).replace(
  /[&<>"']/g,
  (character) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[character],
);

const number = (value, digits = 0) => {
  const numeric = numberValue(value);
  if (numeric === null) return "—";
  return numeric.toLocaleString("pl-PL", {
    minimumFractionDigits: 0,
    maximumFractionDigits: digits,
  });
};

const percent = (value, digits = 1) => {
  const numeric = numberValue(value);
  if (numeric === null) return "—";
  return `${numeric > 0 ? "+" : ""}${number(numeric, digits)}%`;
};

const money = (value, currency = "PLN") => {
  const numeric = numberValue(value);
  if (numeric === null) return "—";
  return new Intl.NumberFormat("pl-PL", {
    style: "currency",
    currency: currency || "PLN",
    maximumFractionDigits: 2,
  }).format(numeric);
};

const dateTime = (value) => {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return escapeHtml(value);
  return new Intl.DateTimeFormat("pl-PL", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
};

class DecisionCenterView {
  constructor(documentRef = document) {
    this.document = documentRef;
    this.report = null;
    this.items = [];
    this.query = "";
    this.recommendation = "";
    this.risk = "";
    this.market = "";
    this.sortKey = "priority";
    this.sortDirection = "asc";
    this.bind();
  }

  el(id) {
    return this.document.querySelector(`#${id}`);
  }

  bind() {
    this.el("decision-center-search")?.addEventListener("input", (event) => {
      this.query = event.target.value.trim().toLocaleLowerCase("pl");
      this.renderTable();
    });

    this.el("decision-center-recommendation-filter")?.addEventListener(
      "change",
      (event) => {
        this.recommendation = event.target.value;
        this.renderTable();
      },
    );

    this.el("decision-center-risk-filter")?.addEventListener(
      "change",
      (event) => {
        this.risk = event.target.value;
        this.renderTable();
      },
    );

    this.el("decision-center-market-filter")?.addEventListener(
      "change",
      (event) => {
        this.market = event.target.value;
        this.renderTable();
      },
    );

    this.el("decision-center-clear-filters")?.addEventListener(
      "click",
      () => this.clearFilters(),
    );

    this.document
      .querySelectorAll("[data-decision-center-sort]")
      .forEach((button) => {
        button.addEventListener(
          "click",
          () => this.changeSort(button.dataset.decisionCenterSort),
        );
      });
  }

  setData(report) {
    this.report = report || null;
    this.items = Array.isArray(report?.items) ? report.items : [];
    this.renderSummary();
    this.renderPortfolioHealth();
    this.renderRecommendation();
    this.renderPriority();
    this.renderFilterOptions();
    this.renderTable();
  }

  clearFilters() {
    this.query = "";
    this.recommendation = "";
    this.risk = "";
    this.market = "";

    for (const id of [
      "decision-center-search",
      "decision-center-recommendation-filter",
      "decision-center-risk-filter",
      "decision-center-market-filter",
    ]) {
      const control = this.el(id);
      if (control) control.value = "";
    }

    this.renderTable();
  }

  changeSort(key) {
    if (!key) return;

    if (this.sortKey === key) {
      this.sortDirection = this.sortDirection === "asc" ? "desc" : "asc";
    } else {
      this.sortKey = key;
      this.sortDirection = TEXT_SORT_FIELDS.has(key) ? "asc" : "desc";
      if (key === "priority") this.sortDirection = "asc";
    }

    this.renderTable();
  }

  filteredItems() {
    const result = this.items.filter((item) => {
      if (
        this.recommendation
        && item.recommendation !== this.recommendation
      ) {
        return false;
      }

      if (this.risk && item.risk !== this.risk) {
        return false;
      }

      if (this.market && item.market !== this.market) {
        return false;
      }

      if (this.query) {
        const haystack = [
          item.ticker,
          item.name,
          item.market,
          item.recommendation,
          item.risk,
          item.explanation,
          item.next_action,
          ...(item.positive_factors || []),
          ...(item.negative_factors || []),
        ].join(" ").toLocaleLowerCase("pl");

        if (!haystack.includes(this.query)) {
          return false;
        }
      }

      return true;
    });

    const factor = this.sortDirection === "asc" ? 1 : -1;

    return result.sort((left, right) => {
      const leftValue = left[this.sortKey];
      const rightValue = right[this.sortKey];

      if (TEXT_SORT_FIELDS.has(this.sortKey)) {
        return text(leftValue).localeCompare(
          text(rightValue),
          "pl",
          { numeric: true, sensitivity: "base" },
        ) * factor;
      }

      return (
        (numberValue(leftValue) ?? 0)
        - (numberValue(rightValue) ?? 0)
      ) * factor;
    });
  }

  recommendationLabel(value) {
    return {
      BUY: "KUP",
      HOLD: "TRZYMAJ",
      SELL: "SPRZEDAJ",
    }[value] || value || "—";
  }

  riskLabel(value) {
    return {
      LOW: "Niskie",
      MEDIUM: "Średnie",
      HIGH: "Wysokie",
      UNKNOWN: "Nieznane",
    }[value] || value || "Nieznane";
  }

  recommendationClass(value) {
    return {
      BUY: "decision-buy",
      HOLD: "decision-hold",
      SELL: "decision-sell",
    }[value] || "decision-hold";
  }

  riskClass(value) {
    return {
      LOW: "risk-low",
      MEDIUM: "risk-medium",
      HIGH: "risk-high",
      UNKNOWN: "risk-unknown",
    }[value] || "risk-unknown";
  }

  setSelectOptions(id, values, labels = {}) {
    const select = this.el(id);
    if (!select) return;

    const selected = select.value;
    const normalized = [...new Set(values.filter(Boolean))]
      .sort((left, right) => text(left).localeCompare(text(right), "pl"));

    select.innerHTML = '<option value="">Wszystkie</option>'
      + normalized.map((value) => (
        `<option value="${escapeHtml(value)}">`
        + `${escapeHtml(labels[value] || value)}</option>`
      )).join("");

    select.value = normalized.includes(selected) ? selected : "";
  }

  renderFilterOptions() {
    this.setSelectOptions(
      "decision-center-recommendation-filter",
      this.items.map((item) => item.recommendation),
      {
        BUY: "KUP",
        HOLD: "TRZYMAJ",
        SELL: "SPRZEDAJ",
      },
    );

    this.setSelectOptions(
      "decision-center-risk-filter",
      this.items.map((item) => item.risk),
      {
        LOW: "Niskie",
        MEDIUM: "Średnie",
        HIGH: "Wysokie",
        UNKNOWN: "Nieznane",
      },
    );

    this.setSelectOptions(
      "decision-center-market-filter",
      this.items.map((item) => item.market),
    );
  }

  renderSummary() {
    if (!this.report) return;

    const summary = this.report.summary || {};

    if (this.el("decision-center-portfolio-score")) {
      this.el("decision-center-portfolio-score").textContent = number(
        this.report.portfolio_score,
        0,
      );
    }

    if (this.el("decision-center-total")) {
      this.el("decision-center-total").textContent = summary.total ?? 0;
    }

    if (this.el("decision-center-buy")) {
      this.el("decision-center-buy").textContent = summary.buy ?? 0;
    }

    if (this.el("decision-center-hold")) {
      this.el("decision-center-hold").textContent = summary.hold ?? 0;
    }

    if (this.el("decision-center-sell")) {
      this.el("decision-center-sell").textContent = summary.sell ?? 0;
    }

    if (this.el("decision-center-high-risk")) {
      this.el("decision-center-high-risk").textContent = summary.high_risk ?? 0;
    }

    if (this.el("decision-center-generated-at")) {
      this.el("decision-center-generated-at").textContent = dateTime(
        this.report.generated_at,
      );
    }

    if (this.el("decision-center-count")) {
      this.el("decision-center-count").textContent = (
        `${summary.total ?? this.items.length} decyzji`
      );
    }
  }

  portfolioHealthRiskClass(value) {
    return {
      LOW: "portfolio-health-low",
      MEDIUM: "portfolio-health-medium",
      HIGH: "portfolio-health-high",
      UNKNOWN: "portfolio-health-unknown",
    }[value] || "portfolio-health-unknown";
  }

  portfolioHealthSeverityClass(value) {
    return {
      LOW: "health-severity-low",
      MEDIUM: "health-severity-medium",
      HIGH: "health-severity-high",
    }[value] || "health-severity-medium";
  }

  renderHealthMetric(label, value, kind = "neutral") {
    const numeric = Math.max(
      0,
      Math.min(100, numberValue(value) ?? 0),
    );

    return `
      <div class="portfolio-health-metric">
        <div class="portfolio-health-metric-head">
          <span>${escapeHtml(label)}</span>
          <strong>${number(numeric, 0)}/100</strong>
        </div>
        <div
          class="portfolio-health-track ${escapeHtml(kind)}"
          role="progressbar"
          aria-label="${escapeHtml(label)}"
          aria-valuemin="0"
          aria-valuemax="100"
          aria-valuenow="${number(numeric, 0)}"
        >
          <span style="width: ${numeric}%"></span>
        </div>
      </div>
    `;
  }

  renderPortfolioHealth() {
    const health = this.report?.portfolio_health;
    const container = this.el("decision-center-portfolio-health");

    if (!container) return;

    if (!health) {
      container.innerHTML = `
        <div class="decision-center-health-empty">
          <p class="section-label">Portfolio Health</p>
          <p class="muted">Brak analizy kondycji portfela.</p>
        </div>
      `;
      return;
    }

    const alerts = Array.isArray(health.alerts)
      ? health.alerts.slice(0, 4)
      : [];
    const recommendations = Array.isArray(health.recommendations)
      ? health.recommendations.slice(0, 3)
      : [];

    const riskClass = this.portfolioHealthRiskClass(
      health.risk_level,
    );

    container.innerHTML = `
      <div class="portfolio-health-head">
        <div>
          <p class="section-label">Portfolio Intelligence</p>
          <h3>Portfolio Health</h3>
          <p class="muted">
            Kondycja, ryzyko i najważniejsze działania dla całego portfela.
          </p>
        </div>
        <div class="portfolio-health-overall">
          <span>Kondycja</span>
          <strong>${number(health.overall_score, 0)}</strong>
          <small>/100</small>
        </div>
        <div class="portfolio-health-risk ${riskClass}">
          <span>Ryzyko</span>
          <strong>${escapeHtml(this.riskLabel(health.risk_level))}</strong>
          <small>${number(health.risk_score, 0)}/100</small>
        </div>
      </div>

      <div class="portfolio-health-body">
        <div class="portfolio-health-metrics">
          ${this.renderHealthMetric(
            "Dywersyfikacja",
            health.diversification_score,
            "diversification",
          )}
          ${this.renderHealthMetric(
            "Gotówka",
            health.cash_score,
            "cash",
          )}
          ${this.renderHealthMetric(
            "Koncentracja",
            health.concentration_score,
            "concentration",
          )}
          <div class="portfolio-health-facts">
            <div>
              <span>Wolna gotówka</span>
              <strong>${number(health.cash_pct, 2)}%</strong>
            </div>
            <div>
              <span>Największa pozycja</span>
              <strong>
                ${escapeHtml(health.largest_position_ticker || "—")}
                ${health.largest_position_ticker
                  ? `· ${number(health.largest_position_pct, 1)}%`
                  : ""}
              </strong>
            </div>
            <div>
              <span>Dominujący rynek</span>
              <strong>
                ${escapeHtml(health.largest_market || "—")}
                ${health.largest_market
                  ? `· ${number(health.largest_market_pct, 1)}%`
                  : ""}
              </strong>
            </div>
            <div>
              <span>Dane sektorowe</span>
              <strong>
                ${number(health.sector_data_coverage_pct, 1)}%
              </strong>
            </div>
          </div>
        </div>

        <div class="portfolio-health-insights">
          <section>
            <div class="portfolio-health-section-title">
              <strong>Najważniejsze alerty</strong>
              <span>${alerts.length}</span>
            </div>
            <div class="portfolio-health-alerts">
              ${alerts.length
                ? alerts.map((alert) => `
                    <article class="portfolio-health-alert ${
                      this.portfolioHealthSeverityClass(alert.severity)
                    }">
                      <div>
                        <strong>${escapeHtml(alert.title || alert.code)}</strong>
                        <p>${escapeHtml(alert.message || "")}</p>
                      </div>
                      ${alert.ticker
                        ? `<span>${escapeHtml(alert.ticker)}</span>`
                        : ""}
                    </article>
                  `).join("")
                : '<p class="muted">Brak aktywnych alertów.</p>'}
            </div>
          </section>

          <section>
            <div class="portfolio-health-section-title">
              <strong>Rekomendowane działania</strong>
              <span>${recommendations.length}</span>
            </div>
            <div class="portfolio-health-recommendations">
              ${recommendations.length
                ? recommendations.map((item) => `
                    <article class="portfolio-health-recommendation">
                      <span>${number(item.priority, 0)}</span>
                      <div>
                        <strong>${escapeHtml(item.title || item.code)}</strong>
                        <p>${escapeHtml(item.action || "")}</p>
                      </div>
                    </article>
                  `).join("")
                : '<p class="muted">Brak rekomendowanych działań.</p>'}
            </div>
          </section>
        </div>
      </div>
    `;
  }

  renderRecommendation() {
    const recommendation = this.report?.recommendation;
    const container = this.el("decision-center-recommendation");

    if (!container) return;

    if (!recommendation) {
      container.innerHTML = '<p class="muted">Brak rekomendacji dnia.</p>';
      return;
    }

    const reasons = Array.isArray(recommendation.reasons)
      ? recommendation.reasons
      : [];
    const warnings = Array.isArray(recommendation.warnings)
      ? recommendation.warnings
      : [];

    container.innerHTML = `
      <div class="decision-center-recommendation-head">
        <span class="decision-badge ${this.recommendationClass(recommendation.level)}">
          ${escapeHtml(this.recommendationLabel(recommendation.level))}
        </span>
        <span class="risk-badge ${this.riskClass(recommendation.risk)}">
          Ryzyko: ${escapeHtml(this.riskLabel(recommendation.risk))}
        </span>
      </div>
      <div class="decision-center-score-row">
        <div>
          <span>Gotowość do działania</span>
          <strong>${number(recommendation.readiness_score, 0)}/100</strong>
        </div>
        <div>
          <span>Pewność</span>
          <strong>${number(recommendation.confidence, 0)}%</strong>
        </div>
      </div>
      ${this.renderRuleImpacts(recommendation.rule_impacts)}
      ${this.renderActionPlan(this.report?.action_plan)}
      <p class="decision-center-summary">
        ${escapeHtml(recommendation.summary || "Brak podsumowania.")}
      </p>
      ${recommendation.next_action ? `
        <p class="decision-center-next-action">
          <strong>Następny krok:</strong>
          ${escapeHtml(recommendation.next_action)}
        </p>
      ` : ""}
      ${this.renderFactorList("Powody", reasons, "positive")}
      ${this.renderFactorList("Ostrzeżenia", warnings, "negative")}
    `;
  }

  ruleLabel(value) {
    return {
      Cash: "Gotówka",
      Risk: "Ryzyko",
      Events: "Wydarzenia",
      Orders: "Zlecenia",
      Decisions: "Decyzje AI",
    }[value] || value || "Reguła";
  }

  signedNumber(value) {
    const numeric = numberValue(value);
    if (numeric === null) return "—";
    return `${numeric > 0 ? "+" : ""}${number(numeric, 0)}`;
  }

  renderRuleImpacts(impacts) {
    if (!Array.isArray(impacts) || !impacts.length) {
      return "";
    }

    const weightedTotal = impacts.reduce(
      (sum, impact) => (
        sum + (numberValue(impact.weighted_score) ?? 0)
      ),
      0,
    );

    return `
      <section
        class="decision-center-rule-impacts"
        aria-label="Wpływ reguł na gotowość do działania"
      >
        <div class="decision-center-rule-impacts-head">
          <strong>Wpływ reguł</strong>
          <span class="muted">Punkt bazowy: 50</span>
        </div>

        <div class="decision-center-rule-impact-list">
          ${impacts.map((impact) => {
            const weighted = numberValue(
              impact.weighted_score,
            ) ?? 0;
            const impactClass = weighted > 0
              ? "positive"
              : (weighted < 0 ? "negative" : "muted");

            return `
              <div class="decision-center-rule-impact">
                <div>
                  <strong>
                    ${escapeHtml(this.ruleLabel(impact.rule_name))}
                  </strong>
                  <small>
                    surowo ${this.signedNumber(impact.raw_score)}
                    · waga ${number(impact.weight, 2)}
                  </small>
                </div>
                <span class="${impactClass}">
                  ${this.signedNumber(weighted)}
                </span>
              </div>
            `;
          }).join("")}
        </div>

        <div class="decision-center-rule-impact-total">
          <span>Łączna korekta</span>
          <strong class="${weightedTotal >= 0 ? "positive" : "negative"}">
            ${this.signedNumber(weightedTotal)}
          </strong>
        </div>
      </section>
    `;
  }

  actionPlanStatusLabel(value) {
    return {
      READY: "GOTOWY",
      WATCH: "OBSERWUJ",
      INCOMPLETE: "NIEPEŁNY",
      BLOCKED: "ZABLOKOWANY",
    }[value] || value || "NIEPEŁNY";
  }

  actionPlanStatusClass(value) {
    return {
      READY: "action-plan-ready",
      WATCH: "action-plan-watch",
      INCOMPLETE: "action-plan-incomplete",
      BLOCKED: "action-plan-blocked",
    }[value] || "action-plan-incomplete";
  }

  renderScoreBar(label, value, kind = "neutral") {
    const numeric = Math.max(
      0,
      Math.min(100, numberValue(value) ?? 0),
    );

    return `
      <div class="decision-score-meter ${escapeHtml(kind)}">
        <div class="decision-score-meter-head">
          <span>${escapeHtml(label)}</span>
          <strong>${number(numeric, 0)}/100</strong>
        </div>
        <div
          class="decision-score-meter-track"
          role="progressbar"
          aria-label="${escapeHtml(label)}"
          aria-valuemin="0"
          aria-valuemax="100"
          aria-valuenow="${number(numeric, 0)}"
        >
          <span style="width: ${numeric}%"></span>
        </div>
      </div>
    `;
  }

  renderActionPlan(plan) {
    if (!plan) {
      return "";
    }

    const reasons = Array.isArray(plan.reasons)
      ? plan.reasons
      : [];
    const warnings = Array.isArray(plan.warnings)
      ? plan.warnings
      : [];

    const entryFrom = money(plan.entry_from);
    const entryTo = money(plan.entry_to);
    const entryRange = (
      plan.entry_from != null && plan.entry_to != null
        ? `${entryFrom}–${entryTo}`
        : (entryFrom !== "—" ? entryFrom : entryTo)
    );

    return `
      <section
        class="decision-center-action-plan decision-card-pro"
        aria-label="Plan działania"
      >
        <header class="decision-card-pro-head">
          <div class="decision-card-pro-title">
            <span class="section-label">Plan działania</span>
            <div class="decision-card-pro-instrument">
              <strong>${escapeHtml(plan.ticker || "—")}</strong>
              <span>${escapeHtml(plan.action || "OBSERWUJ")}</span>
            </div>
          </div>

          <span
            class="action-plan-status ${this.actionPlanStatusClass(plan.status)}"
          >
            ${escapeHtml(this.actionPlanStatusLabel(plan.status))}
          </span>
        </header>

        <div class="decision-card-pro-main">
          <div class="decision-card-pro-order">
            <span>Proponowana transza</span>
            <strong>
              ${number(plan.suggested_quantity, 0)} szt.
            </strong>
            <small>${money(plan.estimated_cost)}</small>
          </div>

          <div class="decision-card-pro-entry">
            <span>Strefa wejścia</span>
            <div class="decision-entry-range">
              <strong>${entryFrom}</strong>
              <span aria-hidden="true">→</span>
              <strong>${entryTo}</strong>
            </div>
            <small>
              Maksymalnie ${money(plan.max_entry)}
            </small>
          </div>
        </div>

        <div class="decision-card-pro-levels">
          <div class="decision-card-level decision-card-stop">
            <div>
              <span>Stop loss</span>
              <small>Ochrona kapitału</small>
            </div>
            <strong>${money(plan.stop_loss)}</strong>
          </div>
          <div class="decision-card-level decision-card-target">
            <div>
              <span>Take profit</span>
              <small>Cel realizacji</small>
            </div>
            <strong>${money(plan.take_profit)}</strong>
          </div>
        </div>

        <div class="decision-card-pro-quality">
          <div class="decision-card-pro-meters">
            ${this.renderScoreBar(
              "Priorytet",
              plan.priority,
              "priority",
            )}
            ${this.renderScoreBar(
              "Siła kupna",
              plan.buy_strength,
              "buy",
            )}
            ${this.renderScoreBar(
              "Pewność",
              plan.confidence,
              "confidence",
            )}
          </div>

          <div class="decision-card-pro-risk">
            <span>Ryzyko planu</span>
            <strong>${escapeHtml(this.riskLabel(plan.risk))}</strong>
            <small>
              Status:
              ${escapeHtml(this.actionPlanStatusLabel(plan.status))}
            </small>
          </div>
        </div>

        <div class="decision-card-pro-explanation">
          ${this.renderFactorList(
            "Dlaczego ten plan?",
            reasons,
            "positive",
          )}
          ${this.renderFactorList(
            "Na co uważać?",
            warnings,
            "negative",
          )}
        </div>
      </section>
    `;
  }

  renderPriority() {
    const priority = this.report?.priority;
    const container = this.el("decision-center-priority");

    if (!container) return;

    if (!priority) {
      container.innerHTML = '<p class="muted">Brak priorytetu portfela.</p>';
      return;
    }

    container.innerHTML = `
      <div class="decision-center-priority-head">
        <span class="tag">${escapeHtml(priority.type || "GENERAL")}</span>
        ${priority.ticker ? `<strong>${escapeHtml(priority.ticker)}</strong>` : ""}
        <span>${number(priority.confidence, 0)}% pewności</span>
      </div>
      ${priority.reason ? `
        <p><strong>Powód:</strong> ${escapeHtml(priority.reason)}</p>
      ` : ""}
      ${priority.action ? `
        <p><strong>Działanie:</strong> ${escapeHtml(priority.action)}</p>
      ` : ""}
      ${priority.warning ? `
        <p class="decision-center-warning">
          <strong>Uwaga:</strong> ${escapeHtml(priority.warning)}
        </p>
      ` : ""}
    `;
  }

  renderFactorList(title, values, kind) {
    if (!values.length) return "";

    return `
      <div class="decision-center-factor-group ${kind}">
        <strong>${escapeHtml(title)}</strong>
        <ul>
          ${values.map((value) => `<li>${escapeHtml(value)}</li>`).join("")}
        </ul>
      </div>
    `;
  }

  renderDetails(item) {
    const positive = Array.isArray(item.positive_factors)
      ? item.positive_factors
      : [];
    const negative = Array.isArray(item.negative_factors)
      ? item.negative_factors
      : [];

    const details = [];

    if (item.explanation) {
      details.push(`<p>${escapeHtml(item.explanation)}</p>`);
    }

    if (item.next_action) {
      details.push(
        `<p><strong>Następny krok:</strong> `
        + `${escapeHtml(item.next_action)}</p>`,
      );
    }

    if (item.has_valuation) {
      const sourceLabel = {
        MANUAL: "Ręczna",
        VALUATION_ENGINE: "Silnik wyceny",
      }[item.fair_value_source] || "Nieznane źródło";

      const valuationMeta = [
        sourceLabel,
        item.valuation_rating || "",
        item.valuation_confidence == null
          ? ""
          : `${number(item.valuation_confidence, 0)}% pewności`,
        item.valuation_created_at
          ? dateTime(item.valuation_created_at)
          : "",
      ].filter(Boolean).join(" · ");

      details.push(
        `<p><strong>Wycena:</strong> `
        + `${money(item.fair_value)}`
        + `${valuationMeta ? ` · ${escapeHtml(valuationMeta)}` : ""}</p>`,
      );
    } else {
      details.push(
        '<p class="muted"><strong>Wycena:</strong> Brak wyceny.</p>',
      );
    }

    if (positive.length) {
      details.push(
        `<p class="positive"><strong>Plusy:</strong> `
        + `${positive.map(escapeHtml).join(" · ")}</p>`,
      );
    }

    if (negative.length) {
      details.push(
        `<p class="negative"><strong>Ryzyka:</strong> `
        + `${negative.map(escapeHtml).join(" · ")}</p>`,
      );
    }

    return details.length
      ? `<div class="decision-center-item-details">${details.join("")}</div>`
      : '<span class="muted">Brak dodatkowego wyjaśnienia.</span>';
  }

  renderTable() {
    const body = this.el("decision-center-items-body");
    if (!body) return;

    const items = this.filteredItems();

    this.document
      .querySelectorAll("[data-decision-center-sort]")
      .forEach((button) => {
        const active = button.dataset.decisionCenterSort === this.sortKey;
        button.dataset.direction = active ? this.sortDirection : "";
        button.setAttribute(
          "aria-sort",
          active
            ? (this.sortDirection === "asc" ? "ascending" : "descending")
            : "none",
        );
      });

    if (!items.length) {
      body.innerHTML = `
        <tr>
          <td colspan="13" class="empty-state">
            Brak decyzji spełniających kryteria.
          </td>
        </tr>
      `;
    } else {
      body.innerHTML = items.map((item) => `
        <tr>
          <td class="numeric"><strong>${number(item.priority, 0)}</strong></td>
          <td>
            <strong>${escapeHtml(item.ticker)}</strong>
            <small>${escapeHtml(item.name || item.ticker)}</small>
          </td>
          <td><span class="tag">${escapeHtml(item.market || "—")}</span></td>
          <td>
            <span class="decision-badge ${this.recommendationClass(item.recommendation)}">
              ${escapeHtml(this.recommendationLabel(item.recommendation))}
            </span>
          </td>
          <td class="numeric">${number(item.score, 0)}</td>
          <td class="numeric">${number(item.confidence, 0)}%</td>
          <td>
            <span class="risk-badge ${this.riskClass(item.risk)}">
              ${escapeHtml(this.riskLabel(item.risk))}
            </span>
          </td>
          <td class="numeric">${money(item.current_price)}</td>
          <td class="numeric">
            ${item.has_valuation
              ? money(item.fair_value)
              : '<span class="muted">Brak wyceny</span>'}
          </td>
          <td class="numeric ${
            item.margin_of_safety_pct == null
              ? ""
              : ((numberValue(item.margin_of_safety_pct) ?? 0) >= 0
                ? "positive"
                : "negative")
          }">
            ${item.margin_of_safety_pct == null
              ? '<span class="muted">—</span>'
              : percent(item.margin_of_safety_pct, 1)}
          </td>
          <td class="numeric">${number(item.buy_strength, 0)}</td>
          <td class="numeric">${number(item.sell_strength, 0)}</td>
          <td>${this.renderDetails(item)}</td>
        </tr>
      `).join("");
    }

    if (this.el("decision-center-visible")) {
      this.el("decision-center-visible").textContent = (
        `${items.length} widocznych po filtrach`
      );
    }

    if (this.el("decision-center-table-summary")) {
      this.el("decision-center-table-summary").textContent = (
        `${items.length} z ${this.items.length} decyzji`
      );
    }
  }
}

export {
  DecisionCenterView,
  dateTime,
  escapeHtml,
  money,
  number,
  percent,
};
