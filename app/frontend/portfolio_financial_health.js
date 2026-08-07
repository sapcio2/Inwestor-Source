function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function number(value, digits = 1) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "—";
  return new Intl.NumberFormat("pl-PL", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(Number(value));
}

export class PortfolioFinancialHealthView {
  constructor(documentRef, api) {
    this.document = documentRef;
    this.api = api;
    this.loading = false;
  }

  el(id) {
    return this.document.querySelector(`#${id}`);
  }

  async load() {
    if (this.loading) return;
    this.loading = true;
    try {
      const data = await this.api.getPortfolioFinancialHealth();
      this.render(data);
    } catch (error) {
      const node = this.el("portfolio-health-status");
      if (node) node.textContent = error?.message || "Financial Health niedostępny.";
    } finally {
      this.loading = false;
    }
  }

  render(data) {
    const avg = data.weighted_average_score;
    this.el("portfolio-health-average").textContent =
      avg === null || avg === undefined ? "—" : `${number(avg, 1)} / 100`;
    this.el("portfolio-health-coverage").textContent =
      `${number(data.coverage_pct, 1)}%`;
    this.el("portfolio-health-scored").textContent =
      `${data.scored_position_count || 0}/${data.position_count || 0}`;
    this.el("portfolio-health-risk-count").textContent =
      String(data.risk_flag_count || 0);
    this.el("portfolio-health-status").textContent =
      data.unavailable_position_count
        ? `${data.unavailable_position_count} pozycji bez pełnej analizy`
        : "Wszystkie pozycje przeanalizowane";

    const distribution = data.distribution || {};
    const dist = this.el("portfolio-health-distribution");
    if (dist) {
      dist.innerHTML = ["EXCELLENT", "GOOD", "WATCH", "RISK", "DISTRESS", "INCOMPLETE"]
        .map((rating) => `
          <div data-rating="${rating}">
            <strong>${Number(distribution[rating] || 0)}</strong>
            <span>${rating}</span>
          </div>
        `).join("");
    }

    const ranking = this.el("portfolio-health-ranking-body");
    if (ranking) {
      ranking.innerHTML = (data.ranking || []).length
        ? data.ranking.map((item, index) => `
          <tr data-rating="${escapeHtml(item.rating)}">
            <td>${index + 1}</td>
            <td><strong>${escapeHtml(item.ticker)}</strong><small>${escapeHtml(item.name)}</small></td>
            <td>${escapeHtml(item.market)}</td>
            <td class="numeric">${item.score === null ? "—" : number(item.score, 1)}</td>
            <td>${escapeHtml(item.rating)}</td>
            <td class="numeric">${number(item.confidence_pct, 1)}%</td>
            <td class="numeric">${number(item.portfolio_weight_pct, 1)}%</td>
            <td>${escapeHtml(item.highest_severity)}</td>
          </tr>
        `).join("")
        : '<tr><td colspan="8" class="empty-state">Brak pozycji do analizy.</td></tr>';
    }

    const flags = this.el("portfolio-health-risk-flags");
    if (flags) {
      flags.innerHTML = (data.top_risk_flags || []).length
        ? data.top_risk_flags.map((item) => `
          <li data-severity="${escapeHtml(item.severity)}">
            <strong>${escapeHtml(item.ticker)} · ${escapeHtml(item.title)}</strong>
            <span>${escapeHtml(item.explanation)}</span>
            <small>${escapeHtml(item.severity)} · ${number(item.portfolio_weight_pct, 1)}% portfela</small>
          </li>
        `).join("")
        : '<li class="portfolio-health-empty">Brak aktywnych flag ryzyka.</li>';
    }
  }
}
