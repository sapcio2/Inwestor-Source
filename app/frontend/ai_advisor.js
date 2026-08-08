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

function ensureDecisionCardStyles(documentRef) {
  if (!documentRef || documentRef.querySelector("#ai-advisor-decision-css")) {
    return;
  }

  const link = documentRef.createElement("link");
  link.id = "ai-advisor-decision-css";
  link.rel = "stylesheet";
  link.href = "/static/ai_advisor_decision.css";
  documentRef.head?.appendChild(link);
}

export class AIAdvisorView {
  constructor(documentRef = document) {
    this.document = documentRef;
    this.report = null;
    ensureDecisionCardStyles(documentRef);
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
          <strong>${breadth.advancing_pct == null ? "—" : `${number(breadth.advancing_pct, 1)}%`}</strong>
        </div>
        <div>
          <span>Powyżej średniej</span>
          <strong>${breadth.above_ma_pct == null ? "—" : `${number(breadth.above_ma_pct, 1)}%`}</strong>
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

  transactionDecisionModel(sizing) {
    if (!sizing) return null;

    const status = String(sizing.status || "INSUFFICIENT_DATA").toUpperCase();
    const missing = Number(sizing.missing_cash_to_start_purchase || 0);
    const available = Number(sizing.available_cash || 0);
    const buffer = Number(sizing.required_cash_buffer_amount || 0);
    const safeAmount = Number(sizing.max_affordable_amount || 0);

    const modelByStatus = {
      READY: {
        tone: "buy",
        icon: "●",
        label: "KUP TERAZ",
        headline: "Warunki pozwalają rozpocząć realizację planu.",
        reason: sizing.summary || "Transakcja mieści się w limitach ryzyka.",
        action: "Zrealizuj zakup zgodnie z ustaloną transzą i limitem pozycji.",
      },
      REDUCED: {
        tone: "buy",
        icon: "●",
        label: "KUP TERAZ",
        headline: "Zakup jest możliwy, ale w zmniejszonej transzy.",
        reason: sizing.summary || "Silnik ograniczył wielkość transakcji.",
        action: "Zrealizuj wyłącznie sugerowaną, zmniejszoną transzę.",
      },
      WATCH: {
        tone: "wait",
        icon: "●",
        label: "POCZEKAJ",
        headline: "Zakup obecnie nie jest zalecany.",
        reason: missing > 0
          ? `Brakuje ${number(missing, 2)} PLN, aby rozpocząć zakup z zachowaniem bufora gotówki.`
          : (sizing.blocking_reason || "Warunki zakupu nie są jeszcze spełnione."),
        action: "Poczekaj na zwiększenie wolnej gotówki lub zmianę warunków rynkowych.",
      },
      BLOCKED: {
        tone: "stop",
        icon: "●",
        label: "NIE KUPUJ",
        headline: "Zakup jest obecnie zablokowany.",
        reason: sizing.blocking_reason || "Aktywny warunek bezpieczeństwa blokuje transakcję.",
        action: "Nie otwieraj pozycji, dopóki blokada nie zostanie usunięta.",
      },
      INSUFFICIENT_DATA: {
        tone: "wait",
        icon: "●",
        label: "POCZEKAJ",
        headline: "Brakuje danych do wiarygodnej decyzji.",
        reason: sizing.blocking_reason || "Uzupełnij dane ceny i portfela.",
        action: "Odśwież dane i ponownie sprawdź rekomendację.",
      },
    };

    return {
      ...(modelByStatus[status] || modelByStatus.INSUFFICIENT_DATA),
      status,
      available,
      buffer,
      safeAmount,
      missing,
      quantity: Number(sizing.suggested_quantity || 0),
      amount: Number(sizing.suggested_amount || 0),
      cashAfterPct: Number(sizing.cash_pct_after_purchase || 0),
      positionAfterPct: Number(sizing.position_weight_after_pct || 0),
    };
  }

  renderActionPlan(plan) {
    if (!plan || !Array.isArray(plan.steps) || plan.steps.length === 0) {
      return "";
    }

    const steps = [...plan.steps]
      .sort((left, right) => Number(left.order || 0) - Number(right.order || 0))
      .map((step) => `
        <li>
          <span>${number(step.order)}</span>
          <div>
            <strong>${escapeHtml(step.title || "Krok")}</strong>
            <p>${escapeHtml(step.detail || "")}</p>
          </div>
        </li>
      `)
      .join("");

    return `
      <section class="ai-advisor-action-plan">
        <h3>${escapeHtml(plan.headline || "Plan działania")}</h3>
        <ol>${steps}</ol>
      </section>
    `;
  }

  renderAdvisorExplainability(explanation) {
    if (!explanation) return "";

    const renderReasons = (items, tone) => {
      const reasons = Array.isArray(items) ? items : [];
      if (reasons.length === 0) {
        return '<p class="muted">Brak dodatkowych argumentów.</p>';
      }

      return `
        <ol>
          ${reasons.slice(0, 4).map((item) => `
            <li class="ai-advisor-explainability-${tone}">
              <span>${number(item.order)}</span>
              <div>
                <strong>${escapeHtml(item.title || "Argument")}</strong>
                <p>${escapeHtml(item.detail || "")}</p>
              </div>
            </li>
          `).join("")}
        </ol>
      `;
    };

    return `
      <section class="card ai-advisor-explainability-card">
        <div class="ai-advisor-explainability-heading">
          <div>
            <span>UZASADNIENIE AI</span>
            <h3>${escapeHtml(explanation.headline || "Dlaczego AI podjęła taką decyzję?")}</h3>
          </div>
          ${explanation.primary_reason
            ? `<strong>${escapeHtml(explanation.primary_reason)}</strong>`
            : ""}
        </div>

        <div class="ai-advisor-explainability-columns">
          <div>
            <h4>Dlaczego decyzja ma podstawy?</h4>
            ${renderReasons(explanation.positive_reasons, "positive")}
          </div>
          <div>
            <h4>Co przemawia za ostrożnością?</h4>
            ${renderReasons(explanation.caution_reasons, "caution")}
          </div>
        </div>
      </section>
    `;
  }

  renderAdvisorConfidence(confidence) {
    if (!confidence) {
      return `
        <section class="card ai-advisor-confidence-card ai-advisor-confidence-missing">
          <div class="ai-advisor-confidence-heading">
            <div>
              <span>Pewność decyzji</span>
              <strong>—</strong>
            </div>
            <em>BRAK DANYCH</em>
          </div>
          <p>Raport nie zawiera jeszcze oceny pewności decyzji.</p>
        </section>
      `;
    }

    const score = Math.max(0, Math.min(100, Number(confidence.score || 0)));
    const positives = Array.isArray(confidence.positive_factors)
      ? confidence.positive_factors
      : [];
    const negatives = Array.isArray(confidence.negative_factors)
      ? confidence.negative_factors
      : [];

    const factorList = (items, kind) => items.slice(0, 3).map((item) => `
      <li class="ai-advisor-confidence-${kind}">
        <span aria-hidden="true">${kind === "positive" ? "✓" : "!"}</span>
        <div>
          <strong>${escapeHtml(item.label || item.code || "Czynnik")}</strong>
          <small>${escapeHtml(item.detail || "")}</small>
        </div>
      </li>
    `).join("");

    return `
      <section class="ai-advisor-confidence-card">
        <div class="ai-advisor-confidence-heading">
          <div>
            <span>Pewność decyzji</span>
            <strong>${number(score)}%</strong>
          </div>
          <em>${escapeHtml(confidence.level || "VERY_LOW")}</em>
        </div>

        <div
          class="ai-advisor-confidence-track"
          role="progressbar"
          aria-valuemin="0"
          aria-valuemax="100"
          aria-valuenow="${number(score)}"
        >
          <span style="width: ${number(score)}%"></span>
        </div>

        <p>${escapeHtml(confidence.summary || "")}</p>

        <div class="ai-advisor-confidence-factors">
          ${positives.length ? `
            <div>
              <h4>Co wzmacnia decyzję?</h4>
              <ul>${factorList(positives, "positive")}</ul>
            </div>
          ` : ""}
          ${negatives.length ? `
            <div>
              <h4>Co obniża pewność?</h4>
              <ul>${factorList(negatives, "negative")}</ul>
            </div>
          ` : ""}
        </div>
      </section>
    `;
  }

  renderTransactionDecision(sizing) {
    const model = this.transactionDecisionModel(sizing);
    if (!model) return "";

    const details = model.status === "READY" || model.status === "REDUCED"
      ? `
        <div><span>Liczba akcji</span><strong>${number(model.quantity)}</strong></div>
        <div><span>Kwota zakupu</span><strong>${number(model.amount, 2)} PLN</strong></div>
        <div><span>Gotówka po zakupie</span><strong>${number(model.cashAfterPct, 2)}%</strong></div>
        <div><span>Udział pozycji po zakupie</span><strong>${number(model.positionAfterPct, 2)}%</strong></div>
      `
      : `
        <div><span>Dostępna gotówka</span><strong>${number(model.available, 2)} PLN</strong></div>
        <div><span>Wymagany bufor</span><strong>${number(model.buffer, 2)} PLN</strong></div>
        <div><span>Brakuje</span><strong>${number(model.missing, 2)} PLN</strong></div>
        <div><span>Bezpieczna transza</span><strong>${number(model.safeAmount, 2)} PLN</strong></div>
      `;

    return `
      <article class="card ai-advisor-decision-card ai-advisor-decision-${model.tone}">
        <div class="ai-advisor-decision-topline">
          <span class="ai-advisor-decision-dot" aria-hidden="true">${model.icon}</span>
          <strong>${escapeHtml(model.label)}</strong>
        </div>

        <h2>${escapeHtml(model.headline)}</h2>
        <p class="ai-advisor-decision-reason">${escapeHtml(model.reason)}</p>

        <div class="ai-advisor-decision-action">
          <span>Co zrobić teraz?</span>
          <strong>${escapeHtml(model.action)}</strong>
        </div>

        ${this.renderActionPlan(this.report?.action_plan_steps)}

        <details class="ai-advisor-decision-details">
          <summary>Pokaż szczegóły</summary>
          <div class="ai-advisor-decision-metrics">
            ${details}
          </div>
        </details>
      </article>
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
        this.renderTransactionDecision(
          this.report.transaction_sizing,
        ),
        this.renderAdvisorConfidence(
          this.report.advisor_confidence,
        ),
        this.renderAdvisorExplainability(
          this.report.advisor_explainability,
        ),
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
