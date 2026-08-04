function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function number(value, digits = 0) {
  const parsed = Number(value);
  if (!Number.isFinite(parsed)) return "—";
  return new Intl.NumberFormat("pl-PL", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(parsed);
}

function impactLabel(value) {
  const numeric = Number(value || 0);
  if (numeric > 0) return `+${number(numeric)} pkt`;
  if (numeric < 0) return `${number(numeric)} pkt`;
  return "0 pkt";
}

export class AIAdvisorView {
  constructor(documentRef = document) {
    this.document = documentRef;
    this.report = null;
  }

  el(id) {
    return this.document.querySelector(`#${id}`);
  }

  setData(report) {
    this.report = report || null;
    this.render();
  }

  renderRecommendationCard(item, kind) {
    if (!item) {
      return `
        <article class="card ai-advisor-focus-card ai-advisor-${kind}" data-advisor-kind="${kind}">
          <p class="section-label">${escapeHtml(this.kindLabel(kind))}</p>
          <p class="muted">Brak rekomendacji.</p>
        </article>
      `;
    }

    const ticker = item.affected_ticker
      ? `<span class="ai-advisor-ticker">${escapeHtml(item.affected_ticker)}</span>`
      : "";
    const blocker = item.blocking_issue
      ? `
        <div class="ai-advisor-blocker">
          <strong>Co odblokuje decyzję?</strong>
          <span>${escapeHtml(item.blocking_issue)}</span>
        </div>
      `
      : "";

    return `
      <article class="card ai-advisor-focus-card ai-advisor-${kind}" data-advisor-kind="${kind}">
        <div class="ai-advisor-card-heading">
          <div>
            <p class="section-label">${escapeHtml(this.kindLabel(kind))}</p>
            <h3>${escapeHtml(item.title || "—")}</h3>
          </div>
          ${ticker}
        </div>

        <p class="ai-advisor-card-summary">
          ${escapeHtml(item.summary || item.reason || "")}
        </p>

        <div class="ai-advisor-card-meta">
          <span>Priorytet <strong>${number(item.priority)}</strong></span>
          <span>Pewność <strong>${number(item.confidence)}%</strong></span>
          <span>Wpływ <strong>${impactLabel(item.expected_impact)}</strong></span>
        </div>

        ${blocker}

        ${item.reason ? `
          <div class="ai-advisor-explanation">
            <span>Dlaczego teraz?</span>
            <p>${escapeHtml(item.reason)}</p>
          </div>
        ` : ""}

        <div class="ai-advisor-action">
          <span>${kind === "strategy" ? "Pierwszy krok" : "Co dalej?"}</span>
          <strong>${escapeHtml(item.action || "Brak działania.")}</strong>
        </div>
      </article>
    `;
  }

  kindLabel(kind) {
    return {
      strategy: "Strategia dnia",
      opportunity: "Najlepsza okazja",
      risk: "Największe ryzyko",
    }[kind] || "AI Advisor";
  }

  recommendationClass(category) {
    return {
      RISK: "ai-advisor-row-risk",
      OPPORTUNITY: "ai-advisor-row-opportunity",
      PORTFOLIO: "ai-advisor-row-portfolio",
      MARKET: "ai-advisor-row-market",
    }[String(category || "").toUpperCase()] || "ai-advisor-row-portfolio";
  }

  renderRecommendations(items) {
    const container = this.el("ai-advisor-recommendations");
    if (!container) return;

    const recommendations = Array.isArray(items) ? items : [];
    if (recommendations.length === 0) {
      container.innerHTML = '<p class="muted">Brak rekomendowanych działań.</p>';
      return;
    }

    container.innerHTML = recommendations.map((item) => `
      <article class="ai-advisor-recommendation-row ${this.recommendationClass(item.category)}">
        <div class="ai-advisor-priority">${number(item.priority)}</div>
        <div class="ai-advisor-recommendation-content">
          <div class="ai-advisor-recommendation-heading">
            <strong>${escapeHtml(item.title || item.source_code || "Rekomendacja")}</strong>
            ${item.affected_ticker
              ? `<span>${escapeHtml(item.affected_ticker)}</span>`
              : ""}
          </div>
          <p>${escapeHtml(item.action || item.summary || "")}</p>
          ${item.reason
            ? `<small>${escapeHtml(item.reason)}</small>`
            : ""}
        </div>
        <div class="ai-advisor-impact">
          <span>Wpływ</span>
          <strong>${impactLabel(item.expected_impact)}</strong>
        </div>
      </article>
    `).join("");
  }

  renderBreadth(breadth) {
    if (!breadth) return "";

    return `
      <div class="ai-advisor-market-breadth">
        <div>
          <span>Szerokość rynku</span>
          <strong>${escapeHtml(breadth.state || "UNKNOWN")}</strong>
        </div>
        <div>
          <span>Spółki rosnące</span>
          <strong>${number(breadth.advancing_pct, 1)}%</strong>
        </div>
        <div>
          <span>Powyżej średniej</span>
          <strong>${number(breadth.above_ma_pct, 1)}%</strong>
        </div>
        <p>${escapeHtml(breadth.summary || "")}</p>
      </div>
    `;
  }

  renderMarketRegime(regime) {
    if (!regime) return "";

    return `
      <div class="ai-advisor-market-regime">
        <div>
          <span>Reżim rynku</span>
          <strong>${escapeHtml(regime.regime || "UNKNOWN")}</strong>
        </div>
        <div>
          <span>Zalecana ekspozycja</span>
          <strong>${number(regime.recommended_exposure_pct)}%</strong>
        </div>
        <div>
          <span>Wielkość nowej pozycji</span>
          <strong>${number(regime.position_size_pct)}%</strong>
        </div>
        <div>
          <span>Docelowa gotówka</span>
          <strong>${number(regime.cash_target_min_pct)}–${number(regime.cash_target_max_pct)}%</strong>
        </div>
        <p>${escapeHtml(regime.summary || "")}</p>
        <small>${escapeHtml(regime.buy_policy || "")}</small>
      </div>
    `;
  }

  renderTransactionSizing(sizing) {
    if (!sizing) return "";

    const status = String(sizing.status || "").toUpperCase();
    const blocked = ["WATCH", "BLOCKED", "INSUFFICIENT_DATA"].includes(status);
    const blocker = sizing.blocking_reason
      ? `<p class="ai-advisor-blocker">${escapeHtml(sizing.blocking_reason)}</p>`
      : "";

    const facts = blocked
      ? `
        <div>
          <span>Dostępna gotówka</span>
          <strong>${number(sizing.available_cash, 2)} PLN</strong>
        </div>
        <div>
          <span>Wymagany bufor gotówki</span>
          <strong>${number(sizing.required_cash_buffer_amount ?? 0, 2)} PLN</strong>
        </div>
        <div>
          <span>Maksymalna bezpieczna kwota</span>
          <strong>${number(sizing.max_affordable_amount ?? 0, 2)} PLN</strong>
        </div>
        <div>
          <span>Brak do pełnej standardowej transzy</span>
          <strong>${number(sizing.missing_cash_for_standard_amount ?? 0, 2)} PLN</strong>
        </div>
        <div>
          <span>Brakująca gotówka do rozpoczęcia zakupu</span>
          <strong>${number(sizing.missing_cash_to_start_purchase ?? 0, 2)} PLN</strong>
        </div>
      `
      : `
        <div>
          <span>Liczba akcji</span>
          <strong>${number(sizing.suggested_quantity)}</strong>
        </div>
        <div>
          <span>Kwota zakupu</span>
          <strong>${number(sizing.suggested_amount, 2)} PLN</strong>
        </div>
        <div>
          <span>Gotówka po zakupie</span>
          <strong>${number(sizing.cash_pct_after_purchase, 2)}%</strong>
        </div>
        <div>
          <span>Udział pozycji po zakupie</span>
          <strong>${number(sizing.position_weight_after_pct, 2)}%</strong>
        </div>
      `;

    return `
      <div class="ai-advisor-transaction-sizing">
        <div>
          <span>Proponowana transakcja</span>
          <strong>${escapeHtml(sizing.status || "—")}</strong>
        </div>
        ${facts}
        <p>${escapeHtml(sizing.summary || "")}</p>
        ${blocker}
      </div>
    `;
  }

  renderHealth(health) {
    const container = this.el("ai-advisor-health");
    if (!container) return;

    if (!health) {
      container.innerHTML = '<p class="muted">Brak danych Portfolio Health.</p>';
      return;
    }

    container.innerHTML = `
      <div class="ai-advisor-health-score">
        <span>Kondycja</span>
        <strong>${number(health.overall_score)}</strong>
        <small>/100</small>
      </div>
      <div class="ai-advisor-health-facts">
        <div><span>Ryzyko</span><strong>${escapeHtml(health.risk_level || "UNKNOWN")} · ${number(health.risk_score)}/100</strong></div>
        <div><span>Gotówka</span><strong>${number(health.cash_pct, 2)}%</strong></div>
        <div><span>Największa pozycja</span><strong>${escapeHtml(health.largest_position_ticker || "—")} · ${number(health.largest_position_pct, 1)}%</strong></div>
        <div><span>Dominujący rynek</span><strong>${escapeHtml(health.largest_market || "—")} · ${number(health.largest_market_pct, 1)}%</strong></div>
      </div>
      ${this.renderBreadth(this.report?.market_breadth)}
      ${this.renderMarketRegime(this.report?.market_regime)}
      ${this.renderTransactionSizing(this.report?.transaction_sizing)}
    `;
  }

  render() {
    const headline = this.el("ai-advisor-headline");
    const summary = this.el("ai-advisor-summary");
    const generatedAt = this.el("ai-advisor-generated-at");
    const focus = this.el("ai-advisor-focus-grid");

    if (!this.report) {
      if (headline) headline.textContent = "Oczekiwanie na raport AI Advisor";
      if (summary) summary.textContent = "Dane zostaną pobrane z dedykowanego API.";
      if (generatedAt) generatedAt.textContent = "—";
      if (focus) {
        focus.innerHTML = `
          <article class="card ai-advisor-loading">
            <p class="muted">Ładowanie strategii dnia…</p>
          </article>
        `;
      }
      this.renderRecommendations([]);
      this.renderHealth(null);
      return;
    }

    if (headline) {
      headline.textContent = this.report.headline || "Brak pilnych działań";
    }
    if (summary) {
      summary.textContent = this.report.summary || "Brak dodatkowego podsumowania.";
    }
    if (generatedAt) {
      const date = this.report.generated_at
        ? new Date(this.report.generated_at)
        : null;
      generatedAt.textContent = date && !Number.isNaN(date.getTime())
        ? date.toLocaleString("pl-PL")
        : "—";
    }

    if (focus) {
      focus.innerHTML = [
        this.renderRecommendationCard(
          this.report.primary_decision,
          "strategy",
        ),
        this.renderRecommendationCard(
          this.report.best_opportunity,
          "opportunity",
        ),
        this.renderRecommendationCard(
          this.report.largest_risk,
          "risk",
        ),
      ].join("");
    }

    this.renderRecommendations(this.report.recommendations);
    this.renderHealth(this.report.portfolio_health);
  }
}
